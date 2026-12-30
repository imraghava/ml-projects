// City Route Planner core: the Chicago street graph, Dijkstra, A* with three heuristics (straight line, learned,
// landmarks), and the learned heuristic's features and least-squares fit. Plain C++17, no libraries.
//
// Everything here gives the same numbers natively (g++) and in the browser (Emscripten): the heap breaks ties by
// node id, there is no std::sort on ties, and the maths is only + - * / and sqrt, which IEEE 754 rounds the same
// way everywhere.
#pragma once

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <limits>
#include <string>
#include <vector>

namespace route {

// ---------------------------------------------------------------- random numbers (Mulberry32, 32-bit integer maths)
struct Rng {
    uint32_t s;
    explicit Rng(uint32_t seed) : s(seed) {}
    uint32_t next() {
        uint32_t z = (s += 0x6D2B79F5u);
        z = (z ^ (z >> 15)) * (z | 1u);
        z ^= z + (z ^ (z >> 7)) * (z | 61u);
        return z ^ (z >> 14);
    }
    int below(int n) { return (int)(next() % (uint32_t)n); }
};

// ---------------------------------------------------------------- the street graph
// Street classes in the file, in this order: 1 expressway, 2 arterial, 3 collector, 4 local, 5 court/place,
// 7 lower level, 9 ramp, E other. Assumed free-flow speeds (km/h); no traffic.
static const char* const CLASS_NAMES[8] = {"expressway", "arterial", "collector", "local street",
                                           "court or place", "lower-level street", "ramp", "other street"};
static const double SPEED_KMH[8] = {88.5, 48.0, 40.0, 32.0, 24.0, 40.0, 48.0, 32.0};
inline double max_speed_ms() { return 88.5 / 3.6; }

struct Graph {
    int n = 0, m = 0;
    double lat0 = 0, lon0 = 0;
    std::vector<double> x, y;            // metres east / north of (lat0, lon0)
    std::vector<uint32_t> off, to;       // out-edges, compressed sparse rows
    std::vector<double> len, w;          // metres, seconds
    std::vector<uint8_t> cls;
    std::vector<uint16_t> name;
    std::vector<std::string> names;
    std::vector<uint32_t> roff, rfrom;   // in-edges (for searches towards a goal)
    std::vector<double> rw;
    std::vector<double> hwy;             // straight-line metres to the nearest expressway or ramp intersection

    bool load(const uint8_t* p, size_t size);
};

template <class T>
static void read_into(const uint8_t*& p, std::vector<T>& v, size_t count) {
    v.resize(count);
    std::memcpy(v.data(), p, count * sizeof(T));
    p += count * sizeof(T);
}

inline bool Graph::load(const uint8_t* p, size_t size) {
    if (size < 32 || std::memcmp(p, "CHI1", 4) != 0) return false;
    const uint8_t* end = p + size;
    uint32_t hn, hm, nb;
    std::memcpy(&hn, p + 4, 4);
    std::memcpy(&hm, p + 8, 4);
    std::memcpy(&nb, p + 12, 4);
    std::memcpy(&lat0, p + 16, 8);
    std::memcpy(&lon0, p + 24, 8);
    p += 32;
    n = (int)hn;
    m = (int)hm;
    size_t need = (size_t)n * 8 + (size_t)(n + 1) * 4 + (size_t)m * (4 + 4 + 1 + 2) + nb;
    if ((size_t)(end - p) < need) return false;
    std::vector<float> fx, fy, fl;
    read_into(p, fx, n);
    read_into(p, fy, n);
    read_into(p, off, n + 1);
    read_into(p, to, m);
    read_into(p, fl, m);
    read_into(p, cls, m);
    read_into(p, name, m);
    std::string blob((const char*)p, nb);
    names.clear();
    size_t a = 0;
    for (size_t i = 0; i <= blob.size(); i++)
        if (i == blob.size() || blob[i] == '\n') { names.push_back(blob.substr(a, i - a)); a = i + 1; }
    x.assign(fx.begin(), fx.end());
    y.assign(fy.begin(), fy.end());
    len.assign(fl.begin(), fl.end());
    w.resize(m);
    for (int e = 0; e < m; e++) w[e] = len[e] / (SPEED_KMH[cls[e]] / 3.6);
    // reverse graph, stable by source node so it is the same everywhere
    roff.assign(n + 1, 0);
    for (int e = 0; e < m; e++) roff[to[e] + 1]++;
    for (int v = 0; v < n; v++) roff[v + 1] += roff[v];
    rfrom.resize(m);
    rw.resize(m);
    std::vector<uint32_t> fill(roff.begin(), roff.end() - 1);
    for (int u = 0; u < n; u++)
        for (uint32_t e = off[u]; e < off[u + 1]; e++) {
            uint32_t k = fill[to[e]]++;
            rfrom[k] = (uint32_t)u;
            rw[k] = w[e];
        }
    // distance to the nearest expressway/ramp intersection, through a 1 km bucket grid
    std::vector<int> hnodes;
    std::vector<char> is_h(n, 0);
    for (int u = 0; u < n; u++)
        for (uint32_t e = off[u]; e < off[u + 1]; e++)
            if (cls[e] == 0 || cls[e] == 6) { is_h[u] = 1; is_h[to[e]] = 1; }
    double minx = 1e18, miny = 1e18, maxx = -1e18, maxy = -1e18;
    for (int u = 0; u < n; u++) {
        if (is_h[u]) hnodes.push_back(u);
        minx = std::fmin(minx, x[u]); miny = std::fmin(miny, y[u]);
        maxx = std::fmax(maxx, x[u]); maxy = std::fmax(maxy, y[u]);
    }
    const double B = 1000;
    int gw = (int)((maxx - minx) / B) + 1, gh = (int)((maxy - miny) / B) + 1;
    std::vector<std::vector<int>> grid((size_t)gw * gh);
    for (int u : hnodes) grid[(int)((y[u] - miny) / B) * gw + (int)((x[u] - minx) / B)].push_back(u);
    hwy.assign(n, 0);
    for (int u = 0; u < n; u++) {
        int cx = (int)((x[u] - minx) / B), cy = (int)((y[u] - miny) / B);
        double best = 1e18;
        for (int r = 0; r < std::max(gw, gh); r++) {
            for (int gy = cy - r; gy <= cy + r; gy++)
                for (int gx = cx - r; gx <= cx + r; gx++) {
                    if (gx < 0 || gy < 0 || gx >= gw || gy >= gh) continue;
                    if (std::abs(gx - cx) != r && std::abs(gy - cy) != r) continue;
                    for (int v : grid[(size_t)gy * gw + gx]) {
                        double dx = x[u] - x[v], dy = y[u] - y[v];
                        double d = std::sqrt(dx * dx + dy * dy);
                        if (d < best) best = d;
                    }
                }
            if (best <= r * B) break;  // anything in a farther ring is at least r*B away
        }
        hwy[u] = best;
    }
    return true;
}

inline double euclid(const Graph& g, int a, int b) {
    double dx = g.x[a] - g.x[b], dy = g.y[a] - g.y[b];
    return std::sqrt(dx * dx + dy * dy);
}

// ---------------------------------------------------------------- the learned heuristic
// Features of a (node, goal) pair, in km, for a linear model of the fastest travel time in seconds. No intercept, so
// the estimate is 0 at the goal (the goal has every distance 0 except the expressway terms, which are multiplied in).
static const int NFEAT = 4;
static const char* const FEATURE_SETS[3] = {"straight line", "straight line + grid (Manhattan) distance",
                                            "straight line + grid distance + expressway access"};
inline int feature_count(int set) { return set == 0 ? 1 : set == 1 ? 2 : 4; }

inline void features(const Graph& g, int set, int u, int t, double* f) {
    double dx = std::fabs(g.x[u] - g.x[t]) / 1000, dy = std::fabs(g.y[u] - g.y[t]) / 1000;
    double e = std::sqrt(dx * dx + dy * dy);
    f[0] = e;
    if (set >= 1) f[1] = dx + dy;
    if (set >= 2) {
        // how far both ends are from an expressway, but only as much as the trip is long: a short hop never
        // uses the expressway, so its access distance should not count
        double a = (g.hwy[u] + g.hwy[t]) / 1000;
        f[2] = a < e ? a : e;
        f[3] = e * e / (e + 5.0);  // grows like the distance for long trips, like distance^2 for short ones
    }
}

struct Model {
    int set = 2;
    double lambda = 1.0;              // safety factor chosen on validation trips
    double wt[NFEAT] = {0, 0, 0, 0};
    double estimate(const Graph& g, int u, int t) const {
        if (u == t) return 0;
        double f[NFEAT];
        features(g, set, u, t, f);
        double s = 0;
        for (int i = 0; i < feature_count(set); i++) s += wt[i] * f[i];
        return s > 0 ? s : 0;
    }
};

// Ridge least squares by the normal equations and Gaussian elimination with partial pivoting.
inline void fit_least_squares(const std::vector<double>& X, const std::vector<double>& yv, int k, double ridge,
                              double* out) {
    std::vector<double> A((size_t)k * (k + 1), 0.0);
    size_t rows = yv.size();
    for (size_t r = 0; r < rows; r++) {
        const double* f = &X[r * k];
        for (int i = 0; i < k; i++) {
            for (int j = 0; j < k; j++) A[i * (k + 1) + j] += f[i] * f[j];
            A[i * (k + 1) + k] += f[i] * yv[r];
        }
    }
    for (int i = 0; i < k; i++) A[i * (k + 1) + i] += ridge * (double)rows;
    for (int c = 0; c < k; c++) {
        int piv = c;
        for (int r = c + 1; r < k; r++)
            if (std::fabs(A[r * (k + 1) + c]) > std::fabs(A[piv * (k + 1) + c])) piv = r;
        for (int j = 0; j <= k; j++) std::swap(A[c * (k + 1) + j], A[piv * (k + 1) + j]);
        for (int r = 0; r < k; r++) {
            if (r == c) continue;
            double q = A[r * (k + 1) + c] / A[c * (k + 1) + c];
            for (int j = c; j <= k; j++) A[r * (k + 1) + j] -= q * A[c * (k + 1) + j];
        }
    }
    for (int i = 0; i < k; i++) out[i] = A[i * (k + 1) + k] / A[i * (k + 1) + i];
}

// ---------------------------------------------------------------- landmarks (ALT), the exact textbook upgrade
struct Landmarks {
    std::vector<int> ids;
    std::vector<std::vector<double>> from, to;  // from[L][v] = time L->v, to[L][v] = time v->L
    double estimate(int u, int t) const {
        double best = 0;
        for (size_t i = 0; i < ids.size(); i++) {
            double a = from[i][t] - from[i][u], b = to[i][u] - to[i][t];
            if (a > best) best = a;
            if (b > best) best = b;
        }
        return best;
    }
};

// ---------------------------------------------------------------- search
enum Method { DIJKSTRA = 0, ASTAR_LINE = 1, ASTAR_LEARNED = 2, ASTAR_LANDMARKS = 3 };
static const char* const METHOD_NAMES[4] = {"Dijkstra", "A* straight line", "A* learned", "A* landmarks (ALT)"};

struct Result {
    double cost = 0, metres = 0;
    int expanded = 0, pushed = 0;
    std::vector<int> path, visited;
};

// Binary min-heap of (key, node); ties go to the smaller node id, so the order is the same on every platform.
struct Heap {
    std::vector<std::pair<double, int>> a;
    static bool less(const std::pair<double, int>& p, const std::pair<double, int>& q) {
        return p.first < q.first || (p.first == q.first && p.second < q.second);
    }
    void push(double k, int v) {
        a.push_back({k, v});
        size_t i = a.size() - 1;
        while (i > 0) {
            size_t p = (i - 1) / 2;
            if (!less(a[i], a[p])) break;
            std::swap(a[i], a[p]);
            i = p;
        }
    }
    std::pair<double, int> pop() {
        auto top = a[0];
        a[0] = a.back();
        a.pop_back();
        size_t i = 0;
        for (;;) {
            size_t l = 2 * i + 1, r = l + 1, s = i;
            if (l < a.size() && less(a[l], a[s])) s = l;
            if (r < a.size() && less(a[r], a[s])) s = r;
            if (s == i) break;
            std::swap(a[i], a[s]);
            i = s;
        }
        return top;
    }
    bool empty() const { return a.empty(); }
    void clear() { a.clear(); }
};

struct Searcher {
    const Graph* g;
    std::vector<double> dist;
    std::vector<int> parent;
    std::vector<uint32_t> stamp, done;
    std::vector<double> hcache;
    std::vector<uint32_t> hstamp;
    uint32_t cur = 0;
    Heap heap;
    explicit Searcher(const Graph& graph)
        : g(&graph), dist(graph.n), parent(graph.n), stamp(graph.n, 0), done(graph.n, 0), hcache(graph.n),
          hstamp(graph.n, 0) {}

    // Graph-search A* (Dijkstra when h is 0): a node is settled the first time it is popped and never reopened.
    // With an admissible, consistent h (straight line at top speed, landmarks) the route is the fastest one;
    // with the learned h it may not be, and that is measured.
    template <class H>
    Result run(int s, int t, H h, bool record) {
        const Graph& G = *g;
        Result r;
        cur++;
        heap.clear();
        auto hv = [&](int v) {
            if (hstamp[v] != cur) { hstamp[v] = cur; hcache[v] = h(v); }
            return hcache[v];
        };
        stamp[s] = cur;
        dist[s] = 0;
        parent[s] = -1;
        heap.push(hv(s), s);
        r.pushed = 1;
        while (!heap.empty()) {
            auto top = heap.pop();
            int u = top.second;
            if (done[u] == cur) continue;
            done[u] = cur;
            r.expanded++;
            if (record) r.visited.push_back(u);
            if (u == t) break;
            double du = dist[u];
            for (uint32_t e = G.off[u]; e < G.off[u + 1]; e++) {
                int v = (int)G.to[e];
                if (done[v] == cur) continue;
                double nd = du + G.w[e];
                if (stamp[v] != cur || nd < dist[v]) {
                    stamp[v] = cur;
                    dist[v] = nd;
                    parent[v] = u;
                    heap.push(nd + hv(v), v);
                    r.pushed++;
                }
            }
        }
        if (done[t] != cur) { r.cost = -1; return r; }
        r.cost = dist[t];
        for (int v = t; v != -1; v = parent[v]) r.path.push_back(v);
        for (size_t i = 0, j = r.path.size() - 1; i < j; i++, j--) std::swap(r.path[i], r.path[j]);
        for (size_t i = 1; i < r.path.size(); i++) r.metres += edge_len(r.path[i - 1], r.path[i]);
        return r;
    }

    int edge_of(int u, int v) const {
        int best = -1;
        for (uint32_t e = g->off[u]; e < g->off[u + 1]; e++)
            if ((int)g->to[e] == v && (best < 0 || g->w[e] < g->w[best])) best = (int)e;
        return best;
    }
    double edge_len(int u, int v) const { int e = edge_of(u, v); return e < 0 ? 0 : g->len[e]; }
};

// Full Dijkstra from one node over out-edges (forward) or in-edges (backward: time from every node to `src`).
inline std::vector<double> all_times(const Graph& G, int src, bool backward) {
    std::vector<double> d(G.n, std::numeric_limits<double>::infinity());
    std::vector<char> done(G.n, 0);
    Heap h;
    d[src] = 0;
    h.push(0, src);
    while (!h.empty()) {
        auto top = h.pop();
        int u = top.second;
        if (done[u]) continue;
        done[u] = 1;
        const auto& o = backward ? G.roff : G.off;
        for (uint32_t e = o[u]; e < o[u + 1]; e++) {
            int v = backward ? (int)G.rfrom[e] : (int)G.to[e];
            double nd = d[u] + (backward ? G.rw[e] : G.w[e]);
            if (nd < d[v]) { d[v] = nd; h.push(nd, v); }
        }
    }
    return d;
}

// Farthest-point landmarks: start from the node farthest (straight line) from node 0, then repeatedly add the node
// whose nearest landmark is farthest away by travel time.
inline Landmarks make_landmarks(const Graph& G, int k) {
    Landmarks L;
    int first = 0;
    double fd = -1;
    for (int v = 0; v < G.n; v++) { double d = euclid(G, 0, v); if (d > fd) { fd = d; first = v; } }
    std::vector<double> nearest(G.n, std::numeric_limits<double>::infinity());
    int next = first;
    for (int i = 0; i < k; i++) {
        L.ids.push_back(next);
        L.from.push_back(all_times(G, next, false));
        L.to.push_back(all_times(G, next, true));
        double far = -1;
        for (int v = 0; v < G.n; v++) {
            double d = L.from.back()[v] + L.to.back()[v];
            if (d < nearest[v]) nearest[v] = d;
            if (nearest[v] > far) { far = nearest[v]; next = v; }
        }
    }
    return L;
}

struct Planner {
    Graph g;
    Model model;
    Landmarks lm;
    Searcher* s = nullptr;
    ~Planner() { delete s; }
    bool load(const uint8_t* p, size_t size) {
        if (!g.load(p, size)) return false;
        delete s;
        s = new Searcher(g);
        return true;
    }
    Result route(int method, int src, int dst, bool record) {
        const Graph& G = g;
        double inv = 1.0 / max_speed_ms();
        switch (method) {
            case ASTAR_LINE: return s->run(src, dst, [&](int v) { return euclid(G, v, dst) * inv; }, record);
            case ASTAR_LEARNED: {
                double lam = model.lambda;
                return s->run(src, dst, [&](int v) { return lam * model.estimate(G, v, dst); }, record);
            }
            case ASTAR_LANDMARKS: return s->run(src, dst, [&](int v) { return lm.estimate(v, dst); }, record);
            default: return s->run(src, dst, [](int) { return 0.0; }, record);
        }
    }
    int nearest(double px, double py) const {
        int best = 0;
        double bd = 1e300;
        for (int v = 0; v < g.n; v++) {
            double dx = g.x[v] - px, dy = g.y[v] - py, d = dx * dx + dy * dy;
            if (d < bd) { bd = d; best = v; }
        }
        return best;
    }
};

// Fixed queries both the native build and the browser run; the counts and costs must match exactly.
inline std::string fingerprint(Planner& P, int queries = 25) {
    Rng r(2026);
    unsigned long long sum[4] = {0, 0, 0, 0};
    double cost[4] = {0, 0, 0, 0};
    for (int q = 0; q < queries; q++) {
        int a = r.below(P.g.n), b = r.below(P.g.n);
        for (int m = 0; m < 4; m++) {
            Result res = P.route(m, a, b, false);
            sum[m] += (unsigned long long)res.expanded;
            cost[m] += res.cost;
        }
    }
    char buf[256];
    std::snprintf(buf, sizeof buf, "%llu-%llu-%llu-%llu/%.3f-%.3f-%.3f-%.3f", sum[0], sum[1], sum[2], sum[3], cost[0],
                  cost[1], cost[2], cost[3]);
    return buf;
}

}  // namespace route
