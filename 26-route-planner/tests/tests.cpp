// Tests for the route planner core and the browser API (run natively; CI also runs them compiled with Emscripten
// under Node, which is what the browser runs).
//
//   g++ -O2 -std=c++17 -o build/tests tests/tests.cpp wasm/api.cpp && build/tests data/graph.bin reports/results.json
#include <cstdio>
#include <fstream>
#include <iterator>
#include <string>

#include "../core/route.hpp"

using namespace route;

extern "C" {
uint8_t* rp_alloc(int);
int rp_load(uint8_t*, int);
void rp_set_model(int, double, double, double, double, double);
int rp_prepare_landmarks(int);
const char* rp_route(int, int, int, int);
const char* rp_fingerprint();
int rp_nearest(double, double);
}

static int failures = 0, passed = 0;
#define CHECK(cond)                                                                   \
    do {                                                                              \
        if (cond) passed++;                                                           \
        else { failures++; std::printf("FAIL %s:%d  %s\n", __FILE__, __LINE__, #cond); } \
    } while (0)

static std::vector<uint8_t> read_file(const char* p) {
    std::ifstream f(p, std::ios::binary);
    return std::vector<uint8_t>((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
}

// A tiny graph in the same file format: a square 0-1-2-3 with a one-way diagonal 0->2.
static std::vector<uint8_t> tiny() {
    std::vector<uint8_t> b = {'C', 'H', 'I', '1'};
    auto put = [&](const void* p, size_t k) { const uint8_t* c = (const uint8_t*)p; b.insert(b.end(), c, c + k); };
    uint32_t n = 4, m = 9;
    std::string names = "A St\nB Ave";
    uint32_t nb = (uint32_t)names.size();
    double lat0 = 41.84, lon0 = -87.68;
    put(&n, 4); put(&m, 4); put(&nb, 4); put(&lat0, 8); put(&lon0, 8);
    float x[4] = {0, 1000, 1000, 0}, y[4] = {0, 0, 1000, 1000};
    put(x, 16); put(y, 16);
    // edges: 0->1, 0->2 (diagonal, one way), 0->3 | 1->0, 1->2 | 2->1, 2->3 | 3->0, 3->2
    uint32_t off[5] = {0, 3, 5, 7, 9}, to[9] = {1, 2, 3, 0, 2, 1, 3, 0, 2};
    float len[9] = {1000, 1414.2136f, 1000, 1000, 1000, 1000, 1000, 1000, 1000};
    uint8_t cls[9] = {3, 1, 3, 3, 3, 3, 3, 3, 3};
    uint16_t nm[9] = {0, 1, 0, 0, 0, 0, 0, 0, 0};
    put(off, 20); put(to, 36); put(len, 36); put(cls, 9); put(nm, 18);
    put(names.data(), names.size());
    return b;
}

int main(int argc, char** argv) {
    const char* graph_path = argc > 1 ? argv[1] : "data/graph.bin";
    const char* results_path = argc > 2 ? argv[2] : "reports/results.json";

    // 1. random numbers are a fixed stream
    { Rng a(7), b(7); bool same = true; for (int i = 0; i < 100; i++) same &= a.next() == b.next(); CHECK(same); CHECK(Rng(1).next() != Rng(2).next()); }

    // 2. the heap pops in key order, ties by node id
    {
        Heap h;
        h.push(2.0, 5); h.push(1.0, 9); h.push(2.0, 3); h.push(0.5, 7); h.push(1.0, 1);
        int want[5] = {7, 1, 9, 3, 5};
        bool ok = true;
        for (int i = 0; i < 5; i++) ok &= h.pop().second == want[i];
        CHECK(ok && h.empty());
    }

    // 3. least squares recovers known weights
    {
        std::vector<double> X, y;
        Rng r(3);
        for (int i = 0; i < 500; i++) {
            double a = r.below(1000) / 100.0, b = r.below(1000) / 100.0;
            X.push_back(a); X.push_back(b); y.push_back(3 * a - 2 * b);
        }
        double w[2];
        fit_least_squares(X, y, 2, 0, w);
        CHECK(std::fabs(w[0] - 3) < 1e-9 && std::fabs(w[1] + 2) < 1e-9);
    }

    // 4. a tiny graph: shortest paths, one-way edges, speeds by class
    {
        std::vector<uint8_t> b = tiny();
        Planner P;
        CHECK(P.load(b.data(), b.size()));
        CHECK(P.g.n == 4 && P.g.m == 9 && P.g.names.size() == 2 && P.g.names[1] == "B Ave");
        Result r = P.route(DIJKSTRA, 0, 2, false);
        // the diagonal is an arterial at 48 km/h: 1414 m / 13.33 m/s = 106 s, vs 2 x 1000 m at 32 km/h = 225 s
        CHECK(r.path.size() == 2 && r.path[1] == 2 && std::fabs(r.cost - 1414.2136 / (48 / 3.6)) < 1e-3);
        Result back = P.route(DIJKSTRA, 2, 0, false);  // the diagonal is one way: 2 -> 1 -> 0 or 2 -> 3 -> 0
        CHECK(back.path.size() == 3 && std::fabs(back.cost - 2000 / (32 / 3.6)) < 1e-6);
        CHECK(P.route(ASTAR_LINE, 2, 0, false).cost == back.cost);
        CHECK(P.g.rfrom.size() == 9 && P.g.roff[4] == 9);
    }

    // 5. the real Chicago graph
    std::vector<uint8_t> bytes = read_file(graph_path);
    Planner P;
    CHECK(P.load(bytes.data(), bytes.size()));
    const Graph& G = P.g;
    CHECK(G.n > 30000 && G.m > 80000);
    {
        bool ok = true;
        for (int v = 0; v < G.n; v++) ok &= G.off[v] <= G.off[v + 1];
        for (int e = 0; e < G.m; e++) ok &= G.w[e] > 0 && (int)G.to[e] < G.n;
        CHECK(ok && (int)G.off[G.n] == G.m);
    }
    // every intersection reaches every other (the file keeps only the largest strongly connected part)
    {
        std::vector<double> f = all_times(G, 0, false), b = all_times(G, 0, true);
        bool all = true;
        for (int v = 0; v < G.n; v++) all &= std::isfinite(f[v]) && std::isfinite(b[v]);
        CHECK(all);
    }
    // the straight-line heuristic never overestimates; landmarks never overestimate
    P.lm = make_landmarks(G, 8);
    CHECK(P.lm.ids.size() == 8);
    {
        Rng r(11);
        int t = r.below(G.n);
        std::vector<double> d = all_times(G, t, true);
        bool line_ok = true, lm_ok = true;
        for (int v = 0; v < G.n; v++) {
            line_ok &= euclid(G, v, t) / max_speed_ms() <= d[v] + 1e-9;
            lm_ok &= P.lm.estimate(v, t) <= d[v] + 1e-6;
        }
        CHECK(line_ok);
        CHECK(lm_ok);
    }
    // the model gives 0 at the goal; exact methods agree with Dijkstra; learned is never better than optimal and
    // its route is a real path
    P.model.set = 0; P.model.lambda = 0.95; P.model.wt[0] = 120;
    CHECK(P.model.estimate(G, 5, 5) == 0);
    {
        Rng r(12);
        bool exact = true, learned_ok = true, fewer = true;
        for (int q = 0; q < 40; q++) {
            int a = r.below(G.n), b = r.below(G.n);
            Result d = P.route(DIJKSTRA, a, b, false), l = P.route(ASTAR_LINE, a, b, false);
            Result k = P.route(ASTAR_LANDMARKS, a, b, false), m = P.route(ASTAR_LEARNED, a, b, true);
            exact &= std::fabs(d.cost - l.cost) < 1e-6 && std::fabs(d.cost - k.cost) < 1e-6;
            learned_ok &= m.cost >= d.cost - 1e-6 && m.path.front() == a && m.path.back() == b && (int)m.visited.size() == m.expanded;
            for (size_t i = 1; i < m.path.size(); i++) learned_ok &= P.s->edge_of(m.path[i - 1], m.path[i]) >= 0;
            fewer &= l.expanded <= d.expanded;
        }
        CHECK(exact);
        CHECK(learned_ok);
        CHECK(fewer);
    }
    CHECK(P.nearest(G.x[123], G.y[123]) == 123);

    // 6. the browser API (same calls the page makes) and the fingerprint the browser must match
    std::vector<uint8_t> rb = read_file(results_path);
    std::string results(rb.begin(), rb.end());
    auto field = [&](const std::string& key) {
        size_t p = results.find("\"" + key + "\"");
        return p == std::string::npos ? std::string() : results.substr(p);
    };
    std::string mj = field("model");
    int set = std::atoi(mj.substr(mj.find("\"set\": ") + 7).c_str());
    double lam = std::atof(mj.substr(mj.find("\"lambda\": ") + 10).c_str());
    std::string ws = mj.substr(mj.find("\"weights\": [") + 12);
    double w[4] = {0, 0, 0, 0};
    for (int i = 0; i < feature_count(set); i++) {
        w[i] = std::atof(ws.c_str());
        ws = ws.substr(ws.find_first_of(",]") + 1);
    }
    uint8_t* mem = rp_alloc((int)bytes.size());
    std::memcpy(mem, bytes.data(), bytes.size());
    CHECK(rp_load(mem, (int)bytes.size()) == G.n);
    rp_set_model(set, lam, w[0], w[1], w[2], w[3]);
    CHECK(rp_prepare_landmarks(8) == 8);
    std::string fp = rp_fingerprint();
    std::string want = field("fingerprint");
    want = want.substr(want.find(": \"") + 3);
    want = want.substr(0, want.find('"'));
    std::printf("fingerprint %s (results.json: %s)\n", fp.c_str(), want.c_str());
    CHECK(fp == want);
    std::string js = rp_route(ASTAR_LEARNED, 10, 20000, 1);
    CHECK(js.find("\"path\":[10,") != std::string::npos && js.find("\"streets\":[{\"name\":") != std::string::npos);
    CHECK(rp_nearest(G.x[77], G.y[77]) == 77);

    std::printf("%d passed, %d failed\n", passed, failures);
    return failures ? 1 : 0;
}
