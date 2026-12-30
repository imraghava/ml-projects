// Trains and measures the learned A* heuristic on the Chicago street graph, and compares it with Dijkstra, A* with
// the straight-line heuristic and A* with landmarks (ALT). Writes reports/results.json and reports/RESULTS.md.
//
//   g++ -O2 -std=c++17 -o build/train train/train.cpp && build/train data/graph.bin reports
//
// The split: goals are drawn without repeats from one shuffled list of intersections, so training, validation and
// test trips never share a destination. Training uses exact travel times to 400 goals (backward Dijkstra); the
// feature set and the safety factor are chosen on 300 validation trips; the 1,000 test trips are run once at the end.
#include <chrono>
#include <cstdio>
#include <fstream>
#include <iterator>
#include <sstream>

#include "../core/route.hpp"

using namespace route;

static const int TRAIN_GOALS = 400, SOURCES_PER_GOAL = 100, VAL_TRIPS = 300, TEST_TRIPS = 1000, LABEL_GOALS = 200,
                 LANDMARKS = 8;
static const double LAMBDAS[] = {0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 1.0, 1.05, 1.1, 1.2};
static const double MAX_MEAN_EXTRA_PCT = 1.0;  // the rule: fewest nodes explored with mean extra time <= 1%

struct Trip { int s, t; };
struct Stats {
    double expanded = 0, extra_pct = 0, max_extra_pct = 0, optimal = 0, ms = 0, within1 = 0;
    std::vector<int> exp_list;
    int n = 0;
};

static std::string fmt(const char* f, double v) { char b[64]; std::snprintf(b, sizeof b, f, v); return b; }

static Stats measure(Planner& P, int method, const std::vector<Trip>& trips, const std::vector<double>& best) {
    Stats st;
    for (size_t i = 0; i < trips.size(); i++) {
        auto t0 = std::chrono::steady_clock::now();
        Result r = P.route(method, trips[i].s, trips[i].t, false);
        auto t1 = std::chrono::steady_clock::now();
        st.ms += std::chrono::duration<double, std::milli>(t1 - t0).count();
        double extra = best.empty() ? 0 : (r.cost - best[i]) / best[i] * 100;
        if (extra < 1e-9) extra = 0;
        st.expanded += r.expanded;
        st.exp_list.push_back(r.expanded);
        st.extra_pct += extra;
        if (extra > st.max_extra_pct) st.max_extra_pct = extra;
        if (extra == 0) st.optimal++;
        if (extra <= 1.0) st.within1++;
        st.n++;
    }
    st.expanded /= st.n; st.extra_pct /= st.n; st.ms /= st.n;
    st.optimal = st.optimal / st.n * 100; st.within1 = st.within1 / st.n * 100;
    return st;
}

static double median(std::vector<int> v) {
    std::sort(v.begin(), v.end());  // plain ints: the same order everywhere
    size_t k = v.size();
    return k % 2 ? v[k / 2] : (v[k / 2 - 1] + v[k / 2]) / 2.0;
}

static std::string stats_json(const Stats& s) {
    std::ostringstream o;
    o << "{\"trips\": " << s.n << ", \"mean_expanded\": " << fmt("%.1f", s.expanded)
      << ", \"median_expanded\": " << fmt("%.1f", median(s.exp_list)) << ", \"optimal_pct\": " << fmt("%.1f", s.optimal)
      << ", \"within_1pct\": " << fmt("%.1f", s.within1) << ", \"mean_extra_pct\": " << fmt("%.3f", s.extra_pct)
      << ", \"max_extra_pct\": " << fmt("%.2f", s.max_extra_pct) << ", \"mean_ms_native\": " << fmt("%.3f", s.ms) << "}";
    return o.str();
}

int main(int argc, char** argv) {
    const char* graph_path = argc > 1 ? argv[1] : "data/graph.bin";
    std::string out_dir = argc > 2 ? argv[2] : "reports";
    std::ifstream f(graph_path, std::ios::binary);
    std::vector<uint8_t> bytes((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
    Planner P;
    if (!P.load(bytes.data(), bytes.size())) { std::fprintf(stderr, "cannot read %s\n", graph_path); return 1; }
    const Graph& G = P.g;
    std::printf("graph: %d intersections, %d edges\n", G.n, G.m);

    Rng rng(26);
    std::vector<int> perm(G.n);
    for (int i = 0; i < G.n; i++) perm[i] = i;
    for (int i = G.n - 1; i > 0; i--) std::swap(perm[i], perm[rng.below(i + 1)]);
    size_t cursor = 0;
    auto take_goal = [&]() { return perm[cursor++]; };
    auto random_source = [&](int t) { int s; do { s = rng.below(G.n); } while (s == t); return s; };

    // ---- training data: exact time to each training goal from 100 random intersections
    auto t_start = std::chrono::steady_clock::now();
    std::vector<int> train_src, train_goal;
    std::vector<double> train_y;
    for (int i = 0; i < TRAIN_GOALS; i++) {
        int t = take_goal();
        std::vector<double> d = all_times(G, t, true);
        for (int k = 0; k < SOURCES_PER_GOAL; k++) {
            int s = random_source(t);
            train_src.push_back(s); train_goal.push_back(t); train_y.push_back(d[s]);
        }
    }
    std::vector<Trip> val, test;
    for (int i = 0; i < VAL_TRIPS; i++) { int t = take_goal(); val.push_back({random_source(t), t}); }
    for (int i = 0; i < TEST_TRIPS; i++) { int t = take_goal(); test.push_back({random_source(t), t}); }
    // label samples for measuring the fit itself (separate goals from everything above)
    std::vector<int> lab_src, lab_goal;
    std::vector<double> lab_y;
    for (int i = 0; i < LABEL_GOALS; i++) {
        int t = take_goal();
        std::vector<double> d = all_times(G, t, true);
        for (int k = 0; k < 50; k++) { int s = random_source(t); lab_src.push_back(s); lab_goal.push_back(t); lab_y.push_back(d[s]); }
    }

    // ---- fit each feature set
    Model fits[3];
    double train_mae[3];
    for (int set = 0; set < 3; set++) {
        int k = feature_count(set);
        std::vector<double> X(train_y.size() * k);
        for (size_t r = 0; r < train_y.size(); r++) features(G, set, train_src[r], train_goal[r], &X[r * k]);
        fits[set].set = set;
        fit_least_squares(X, train_y, k, 1e-6, fits[set].wt);
        double mae = 0;
        for (size_t r = 0; r < train_y.size(); r++) mae += std::fabs(fits[set].estimate(G, train_src[r], train_goal[r]) - train_y[r]);
        train_mae[set] = mae / train_y.size();
    }

    // ---- landmarks
    auto t_lm = std::chrono::steady_clock::now();
    P.lm = make_landmarks(G, LANDMARKS);
    double lm_ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t_lm).count();

    // ---- validation: exact answers, then every feature set x safety factor
    std::vector<double> val_best;
    for (auto& tr : val) val_best.push_back(P.route(DIJKSTRA, tr.s, tr.t, false).cost);
    struct Cand { int set; double lambda; Stats st; };
    std::vector<Cand> cands;
    int pick = -1;
    for (int set = 0; set < 3; set++)
        for (double lam : LAMBDAS) {
            P.model = fits[set];
            P.model.lambda = lam;
            Stats st = measure(P, ASTAR_LEARNED, val, val_best);
            cands.push_back({set, lam, st});
            bool ok = st.extra_pct <= MAX_MEAN_EXTRA_PCT;
            if (ok && (pick < 0 || st.expanded < cands[pick].st.expanded)) pick = (int)cands.size() - 1;
        }
    P.model = fits[cands[pick].set];
    P.model.lambda = cands[pick].lambda;
    Stats val_line = measure(P, ASTAR_LINE, val, val_best);
    Stats val_dij = measure(P, DIJKSTRA, val, val_best);
    Stats val_alt = measure(P, ASTAR_LANDMARKS, val, val_best);
    std::printf("picked on validation: %s, safety factor %.2f\n", FEATURE_SETS[P.model.set], P.model.lambda);

    // ---- test, once
    std::vector<double> best;
    for (auto& tr : test) best.push_back(P.route(DIJKSTRA, tr.s, tr.t, false).cost);
    Stats ts[4];
    for (int m = 0; m < 4; m++) ts[m] = measure(P, m, test, best);
    // by trip length (straight line)
    const double edges_km[] = {0, 3, 10, 1e9};
    const char* bin_names[] = {"under 3 km", "3 to 10 km", "over 10 km"};
    std::vector<Trip> bins[3];
    std::vector<double> bin_best[3];
    for (size_t i = 0; i < test.size(); i++) {
        double km = euclid(G, test[i].s, test[i].t) / 1000;
        for (int b = 0; b < 3; b++)
            if (km >= edges_km[b] && km < edges_km[b + 1]) { bins[b].push_back(test[i]); bin_best[b].push_back(best[i]); }
    }
    Stats bs[3][4];
    for (int b = 0; b < 3; b++)
        for (int m = 0; m < 4; m++) bs[b][m] = measure(P, m, bins[b], bin_best[b]);

    // ---- the fit on held-out labels: error and how often each estimate is too high (inadmissible)
    double mae_line = 0, over_line = 0, mae_l = 0, over_l = 0, mae_lam = 0, over_lam = 0, mean_y = 0;
    double mae_set[3] = {0, 0, 0};
    double inv = 1.0 / max_speed_ms();
    for (size_t r = 0; r < lab_y.size(); r++) {
        double y = lab_y[r], hl = euclid(G, lab_src[r], lab_goal[r]) * inv;
        double h = P.model.estimate(G, lab_src[r], lab_goal[r]);
        mean_y += y;
        mae_line += std::fabs(hl - y); over_line += hl > y + 1e-9;
        mae_l += std::fabs(h - y); over_l += h > y + 1e-9;
        mae_lam += std::fabs(P.model.lambda * h - y); over_lam += P.model.lambda * h > y + 1e-9;
        for (int set = 0; set < 3; set++) mae_set[set] += std::fabs(fits[set].estimate(G, lab_src[r], lab_goal[r]) - y);
    }
    double L = (double)lab_y.size();
    double total_s = std::chrono::duration<double>(std::chrono::steady_clock::now() - t_start).count();
    std::string fp = fingerprint(P);
    std::printf("fingerprint %s\n", fp.c_str());

    // ---- results.json
    std::ostringstream j;
    j << "{\n  \"graph\": {\"intersections\": " << G.n << ", \"edges\": " << G.m << ", \"street_names\": " << G.names.size()
      << ", \"speeds_kmh\": {";
    for (int c = 0; c < 8; c++) j << (c ? ", " : "") << "\"" << CLASS_NAMES[c] << "\": " << fmt("%.1f", SPEED_KMH[c]);
    j << "}},\n  \"split\": {\"train_goals\": " << TRAIN_GOALS << ", \"train_samples\": " << train_y.size()
      << ", \"validation_trips\": " << VAL_TRIPS << ", \"test_trips\": " << TEST_TRIPS << ", \"label_test_samples\": "
      << lab_y.size() << ", \"seed\": 26},\n";
    j << "  \"model\": {\"set\": " << P.model.set << ", \"features\": \"" << FEATURE_SETS[P.model.set]
      << "\", \"lambda\": " << fmt("%.2f", P.model.lambda) << ", \"weights\": [";
    for (int i = 0; i < feature_count(P.model.set); i++) j << (i ? ", " : "") << fmt("%.17g", P.model.wt[i]);
    j << "]},\n  \"fits\": [";
    for (int set = 0; set < 3; set++) {
        j << (set ? ", " : "") << "{\"set\": " << set << ", \"features\": \"" << FEATURE_SETS[set] << "\", \"weights\": [";
        for (int i = 0; i < feature_count(set); i++) j << (i ? ", " : "") << fmt("%.6g", fits[set].wt[i]);
        j << "], \"train_mae_s\": " << fmt("%.1f", train_mae[set]) << ", \"heldout_mae_s\": " << fmt("%.1f", mae_set[set] / L) << "}";
    }
    j << "],\n  \"heldout_fit\": {\"mean_time_s\": " << fmt("%.1f", mean_y / L)
      << ", \"straight_line_mae_s\": " << fmt("%.1f", mae_line / L) << ", \"straight_line_too_high_pct\": " << fmt("%.1f", over_line / L * 100)
      << ", \"learned_mae_s\": " << fmt("%.1f", mae_l / L) << ", \"learned_too_high_pct\": " << fmt("%.1f", over_l / L * 100)
      << ", \"learned_scaled_mae_s\": " << fmt("%.1f", mae_lam / L) << ", \"learned_scaled_too_high_pct\": " << fmt("%.1f", over_lam / L * 100) << "},\n";
    j << "  \"validation\": [";
    for (size_t i = 0; i < cands.size(); i++)
        j << (i ? ",\n    " : "\n    ") << "{\"set\": " << cands[i].set << ", \"lambda\": " << fmt("%.2f", cands[i].lambda)
          << ", \"picked\": " << ((int)i == pick ? "true" : "false") << ", \"stats\": " << stats_json(cands[i].st) << "}";
    j << "\n  ],\n  \"validation_baselines\": {\"Dijkstra\": " << stats_json(val_dij) << ", \"A* straight line\": " << stats_json(val_line)
      << ", \"A* landmarks (ALT)\": " << stats_json(val_alt) << "},\n";
    j << "  \"test\": {";
    for (int m = 0; m < 4; m++) j << (m ? ",\n    " : "\n    ") << "\"" << METHOD_NAMES[m] << "\": " << stats_json(ts[m]);
    j << "\n  },\n  \"test_by_length\": [";
    for (int b = 0; b < 3; b++) {
        j << (b ? ",\n    " : "\n    ") << "{\"bin\": \"" << bin_names[b] << "\", \"trips\": " << bins[b].size();
        for (int m = 0; m < 4; m++) j << ", \"" << METHOD_NAMES[m] << "\": " << stats_json(bs[b][m]);
        j << "}";
    }
    j << "\n  ],\n  \"landmarks\": {\"count\": " << LANDMARKS << ", \"ids\": [";
    for (int i = 0; i < LANDMARKS; i++) j << (i ? ", " : "") << P.lm.ids[i];
    j << "], \"precompute_ms_native\": " << fmt("%.0f", lm_ms) << ", \"memory_mb\": " << fmt("%.1f", LANDMARKS * 2.0 * G.n * 8 / 1e6) << "},\n";
    j << "  \"fingerprint\": \"" << fp << "\",\n  \"run_seconds_native\": " << fmt("%.1f", total_s) << "\n}\n";
    std::ofstream(out_dir + "/results.json") << j.str();

    // ---- RESULTS.md
    std::ostringstream md;
    md << "# Results\n\nWritten by `train/train.cpp` (" << G.n << " intersections, " << G.m << " one-way street edges of Chicago). "
       << "Times in milliseconds are from one native run on my machine and change from machine to machine; everything else is exact and re-checked by CI.\n\n";
    md << "## Held-out test: " << TEST_TRIPS << " random trips (destinations never used in training or validation)\n\n"
       << "| Method | Nodes explored (mean) | Median | vs Dijkstra | Fastest route found | Mean extra time | Worst extra time | ms per trip (native) |\n|---|---|---|---|---|---|---|---|\n";
    for (int m = 0; m < 4; m++)
        md << "| " << METHOD_NAMES[m] << " | " << fmt("%.0f", ts[m].expanded) << " | " << fmt("%.0f", median(ts[m].exp_list)) << " | "
           << fmt("%.1f%%", ts[m].expanded / ts[0].expanded * 100) << " | " << fmt("%.1f%%", ts[m].optimal) << " | "
           << fmt("%.2f%%", ts[m].extra_pct) << " | " << fmt("%.1f%%", ts[m].max_extra_pct) << " | " << fmt("%.2f", ts[m].ms) << " |\n";
    md << "\nLearned heuristic: " << FEATURE_SETS[P.model.set] << ", safety factor " << fmt("%.2f", P.model.lambda)
       << " (chosen on validation: fewest nodes explored with mean extra time at most " << fmt("%.0f", MAX_MEAN_EXTRA_PCT) << "%).\n";
    md << "\n## By trip length (straight line), nodes explored (mean) and mean extra time\n\n| Trips | n | Dijkstra | A* straight line | A* learned | A* landmarks |\n|---|---|---|---|---|---|\n";
    for (int b = 0; b < 3; b++) {
        md << "| " << bin_names[b] << " | " << bins[b].size();
        for (int m = 0; m < 4; m++) md << " | " << fmt("%.0f", bs[b][m].expanded) << (m == 2 ? " (+" + fmt("%.2f", bs[b][m].extra_pct) + "%)" : "");
        md << " |\n";
    }
    md << "\n## The model's guesses on " << (int)L << " held-out (place, destination) pairs\n\n| Estimate of the time left | Mean error | Too high (could cost the fastest route) |\n|---|---|---|\n"
       << "| Straight line at expressway speed (classic A*) | " << fmt("%.0f s", mae_line / L) << " | " << fmt("%.1f%%", over_line / L * 100) << " |\n"
       << "| Learned (least squares) | " << fmt("%.0f s", mae_l / L) << " | " << fmt("%.1f%%", over_l / L * 100) << " |\n"
       << "| Learned x safety factor " << fmt("%.2f", P.model.lambda) << " (what A* uses) | " << fmt("%.0f s", mae_lam / L) << " | " << fmt("%.1f%%", over_lam / L * 100) << " |\n"
       << "\nMean true time left: " << fmt("%.0f s", mean_y / L) << ".\n";
    md << "\n## Validation: every feature set and safety factor (" << VAL_TRIPS << " trips)\n\n| Features | Safety factor | Nodes explored | Mean extra time | Fastest route found |\n|---|---|---|---|---|\n";
    for (size_t i = 0; i < cands.size(); i++)
        md << "| " << ((int)i == pick ? "**" : "") << FEATURE_SETS[cands[i].set] << ((int)i == pick ? "**" : "") << " | "
           << fmt("%.2f", cands[i].lambda) << " | " << fmt("%.0f", cands[i].st.expanded) << " | " << fmt("%.2f%%", cands[i].st.extra_pct)
           << " | " << fmt("%.1f%%", cands[i].st.optimal) << " |\n";
    md << "\nValidation baselines: Dijkstra " << fmt("%.0f", val_dij.expanded) << ", A* straight line " << fmt("%.0f", val_line.expanded)
       << ", A* landmarks " << fmt("%.0f", val_alt.expanded) << " nodes.\n";
    std::ofstream(out_dir + "/RESULTS.md") << md.str();
    std::printf("%s", md.str().c_str());
    return 0;
}
