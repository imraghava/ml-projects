// What the web page calls (Emscripten exports these as _rp_*). The page writes graph.bin into memory from
// rp_alloc, then calls rp_load, rp_set_model and rp_prepare_landmarks once, and rp_route for each trip.
// Results come back as JSON text. The same file compiles natively for the tests.
#include <cstdlib>
#include <sstream>
#include <string>

#include "../core/route.hpp"

#ifdef __EMSCRIPTEN__
#include <emscripten/emscripten.h>
#define API extern "C" EMSCRIPTEN_KEEPALIVE
#else
#define API extern "C"
#endif

using namespace route;

static Planner* planner = nullptr;
static std::string out;

static std::string num(double v, const char* f = "%.3f") { char b[48]; std::snprintf(b, sizeof b, f, v); return b; }

static std::string esc(const std::string& s) {
    std::string r;
    for (char c : s) {
        if (c == '"' || c == '\\') r += '\\';
        r += c;
    }
    return r;
}

API uint8_t* rp_alloc(int bytes) { return (uint8_t*)std::malloc((size_t)bytes); }

API int rp_load(uint8_t* data, int bytes) {
    delete planner;
    planner = new Planner();
    bool ok = planner->load(data, (size_t)bytes);
    std::free(data);
    return ok ? planner->g.n : -1;
}

API void rp_set_model(int set, double lambda, double w0, double w1, double w2, double w3) {
    planner->model.set = set;
    planner->model.lambda = lambda;
    double w[4] = {w0, w1, w2, w3};
    for (int i = 0; i < NFEAT; i++) planner->model.wt[i] = w[i];
}

API int rp_prepare_landmarks(int k) {
    planner->lm = make_landmarks(planner->g, k);
    return (int)planner->lm.ids.size();
}

API int rp_nearest(double x, double y) { return planner->nearest(x, y); }

API const char* rp_fingerprint() {
    out = fingerprint(*planner);
    return out.c_str();
}

API const char* rp_route(int method, int s, int t, int record) {
    const Graph& G = planner->g;
    Result r = planner->route(method, s, t, record != 0);
    std::ostringstream o;
    o << "{\"method\":\"" << METHOD_NAMES[method] << "\",\"cost\":" << num(r.cost) << ",\"metres\":" << num(r.metres, "%.1f")
      << ",\"expanded\":" << r.expanded << ",\"pushed\":" << r.pushed << ",\"path\":[";
    for (size_t i = 0; i < r.path.size(); i++) o << (i ? "," : "") << r.path[i];
    o << "],\"visited\":[";
    for (size_t i = 0; i < r.visited.size(); i++) o << (i ? "," : "") << r.visited[i];
    o << "],\"streets\":[";
    // the route as a list of streets: consecutive edges with the same name are merged
    std::string last;
    double metres = 0, secs = 0;
    int cls = 0;
    bool first = true;
    auto flush = [&]() {
        if (metres <= 0) return;
        o << (first ? "" : ",") << "{\"name\":\"" << esc(last) << "\",\"m\":" << num(metres, "%.0f") << ",\"s\":" << num(secs, "%.0f")
          << ",\"class\":\"" << CLASS_NAMES[cls] << "\"}";
        first = false;
    };
    for (size_t i = 1; i < r.path.size(); i++) {
        int e = planner->s->edge_of(r.path[i - 1], r.path[i]);
        const std::string& nm = G.names[G.name[e]];
        if (nm != last) { flush(); last = nm; metres = 0; secs = 0; cls = G.cls[e]; }
        metres += G.len[e];
        secs += G.w[e];
    }
    flush();
    o << "]}";
    out = o.str();
    return out.c_str();
}

// The learned model's guess of the time left from a node to t, next to the straight-line one, for the page's
// "what the heuristic thinks" readout.
API const char* rp_estimates(int u, int t) {
    const Graph& G = planner->g;
    double line = euclid(G, u, t) / max_speed_ms();
    double learned = planner->model.lambda * planner->model.estimate(G, u, t);
    double lm = planner->lm.ids.empty() ? 0 : planner->lm.estimate(u, t);
    out = "{\"line\":" + num(line) + ",\"learned\":" + num(learned) + ",\"landmarks\":" + num(lm) + "}";
    return out.c_str();
}
