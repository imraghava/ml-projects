# 26 · City Route Planner (C++ + WebAssembly + a learned A* heuristic)

**Race four route searches across Chicago's real street map (35,172 intersections from the City of Chicago's street centerlines): Dijkstra, A* with the textbook straight-line guess, A* with a guess learned from 40,000 exact travel times, and A* with landmarks. On 1,000 held-out trips the learned guess explores 17.5% of what Dijkstra explores (straight-line A*: 47.9%), but 21.2% of its routes are a little slower than the fastest. Landmarks explore 9.2% and are always exact. Everything is C++, compiled to WebAssembly with Emscripten, running in your browser.**

![City Route Planner demo](demo/demo.gif)

**🗺️ [Try it live on Hugging Face](https://huggingface.co/spaces/imraghava/route-planner)** · [Watch the demo video](demo/demo.mp4) · [Android app (APK)](https://github.com/imraghava/ml-projects/releases/tag/route-planner-v1)

## The idea in plain English

A map app has to find the fastest drive between two places in a city of tens of thousands of intersections, in a few milliseconds. **Dijkstra's algorithm** does it by growing a circle of "places I know the fastest way to" outward from the start, in every direction, until the circle reaches the destination. It is always right, but it explores a lot of the city that is behind you.

**A\*** explores in order of "time so far + a guess of the time left". If the guess is never too high, A\* still finds the fastest route, and the better the guess, the less it explores. The textbook guess is the straight-line distance driven at the top speed (here 88.5 km/h on expressways). It is safe, but on city streets it is far too low: real trips average much slower.

So **can we learn the guess?** I computed the exact time to 400 random destinations from 100 random places each (40,000 examples), fitted the guess by least squares, and then made it a little smaller with a safety factor chosen on validation trips. A learned guess is closer, so A\* explores less, but it is sometimes too high, and then A\* can return a route that is slightly slower. The trade-off is measured on 1,000 trips the model never saw.

For an honest benchmark there is also **A\* with landmarks (ALT)**, a known exact method: store the exact travel times to and from 8 far-apart places, and use the triangle inequality as the guess. It is never too high.

## Try it yourself

**No install:** open [huggingface.co/spaces/imraghava/route-planner](https://huggingface.co/spaces/imraghava/route-planner). The app is about 1.7 MB (most of it the street graph) and runs offline after the first visit.

- **Race:** pick a start and a destination from the list (Wrigley Field, Midway, O'Hare, Navy Pier, Hyde Park and more) or tap any map twice. All four searches run on the same trip and each map fills in the intersections its search explored, at the same speed, so you see who finishes first. The table shows nodes explored, milliseconds in your browser, drive time, distance and whether the route is the fastest. You also get the four guesses of the time left, and turn-by-turn streets.
- **Results:** the measured tables below and everything tried on validation trips.

A fingerprint check in the header runs 25 fixed trips with all four methods and confirms the browser's WebAssembly gives exactly the same node counts and travel times as the native build.

**On your phone:** open the same link and choose **Add to Home Screen** (iPhone: Share → Add to Home Screen; Android: ⋮ → Install app). On Android you can also install the [APK from the release](https://github.com/imraghava/ml-projects/releases/tag/route-planner-v1).

**On your computer** (any C++17 compiler; the browser build needs [Emscripten](https://emscripten.org)):

```bash
git clone https://github.com/imraghava/ml-projects.git
cd ml-projects/26-route-planner
scripts/test.sh --train        # train and measure everything (about 20 seconds), then 27 tests
scripts/build_wasm.sh          # C++ -> WebAssembly with em++
python3 scripts/build_site.py && python3 -m http.server -d dist 8026   # then open http://localhost:8026
```

To rebuild the street graph from the City's data: `git clone https://github.com/Chicago/osd-street-center-line /tmp/osd && python3 scripts/prepare_graph.py /tmp/osd/data/Transportation.geojson` (CI does this and checks the file matches byte for byte).

## How it works

1. **The map** ([`scripts/prepare_graph.py`](scripts/prepare_graph.py)): the City of Chicago's street centerline file (56,321 segments, MIT License, 2013 release) has a from-intersection and a to-intersection for every segment, a one-way flag and a street class. I keep the drivable classes in use, turn one-way streets into one-way edges, and keep the largest part where every intersection can reach every other: **35,172 intersections, 88,566 directed edges, 2,361 street names**, 1.4 MB.
2. **Travel times**: length along the street's shape divided by an assumed free-flow speed by class: expressways 88.5 km/h (55 mph), arterials and ramps 48 (30 mph), collectors and lower-level streets 40, local streets 32, courts 24. No traffic, no turn costs.
3. **The searches** ([`core/route.hpp`](core/route.hpp)): one graph-search A\* (Dijkstra is A\* with a guess of 0) with a binary heap that breaks ties by node id. A node counts as explored when it is taken off the heap for the first time, and it is never reopened.
4. **The learned guess**: features of (place, destination) in km, a linear model with no intercept (so the guess is 0 at the destination), fitted by ridge least squares on 40,000 exact times from backward Dijkstra. Three feature sets were tried (straight line; + grid distance; + expressway access), each with 11 safety factors from 0.5 to 1.2, on 300 validation trips with their own destinations. The rule, fixed before testing: **fewest nodes explored with a mean extra drive time of at most 1%**. It picked the simplest model, **the straight-line distance × 69.0 s per km**, times a safety factor of **0.95**: in effect a learned average speed of 55 km/h instead of the 88.5 km/h top speed.
5. **Landmarks**: 8 landmarks picked farthest-first by travel time, with exact times to and from each (16 Dijkstra runs, 4.5 MB). The guess is the largest triangle-inequality bound.
6. **The test**: 1,000 trips between random intersections whose destinations were never used for training or validation, run once.

**C++ in the browser.** Emscripten compiles [`wasm/api.cpp`](wasm/api.cpp) and the core to `route.wasm` with a small ES module; the page writes the graph file into WebAssembly memory once, then calls `rp_route` for each search and gets JSON back. [`web/app.js`](web/app.js) only draws. The tests run twice in CI: natively with g++, and compiled to WebAssembly under Node, against the same results file.

## Results

From [`reports/RESULTS.md`](reports/RESULTS.md), written by [`train/train.cpp`](train/train.cpp). CI re-trains from scratch and checks that every count, cost and weight matches. Milliseconds are from one native run on my machine and are only a rough guide.

**1,000 held-out trips.**

| Method | Nodes explored (mean) | vs Dijkstra | Fastest route found | Mean extra drive time | Worst extra time | ms per trip (native) |
|---|---|---|---|---|---|---|
| Dijkstra | 17,594 | 100% | 100% | 0% | 0% | 2.07 |
| A\* straight line (textbook guess) | 8,430 | 47.9% | 100% | 0% | 0% | 1.09 |
| **A\* learned guess** | **3,083** | **17.5%** | 78.8% | 0.86% | 22.0% | 0.39 |
| A\* landmarks (ALT, 8 landmarks) | 1,614 | 9.2% | 100% | 0% | 0% | 0.30 |

- **The learned guess cuts the work of textbook A\* by 63%** (3,083 vs 8,430 nodes), and its routes are 0.86% slower on average; 84.1% of them are within 1% of the fastest. The worst one is 22.0% slower.
- **Landmarks beat it on both counts**: about half the nodes, and always exact. The learned guess needs no stored tables (one number), landmarks need 4.5 MB of travel times. On this map, the precomputed exact method is the better engineering choice; the learned guess is the better *lesson*.
- **A better fit is not a better guess.** The richest feature set (with expressway access) fits the time left much better on held-out pairs (mean error 109 s vs 194 s) but is too high more often, and at every safety factor that kept the extra time at 1% or less it explored more than the simple model. For A\*, being too high costs more than being vague.
- **By trip length** (mean nodes explored; learned extra time in brackets): under 3 km (55 trips) Dijkstra 1,042, straight line 407, learned 252 (+0.00%), landmarks 123; 3 to 10 km (317) 7,994 / 2,973 / 1,480 (+0.42%) / 744; over 10 km (628) 23,889 / 11,888 / 4,140 (+1.15%) / 2,183.

**How good is each guess** on 10,000 held-out (place, destination) pairs (true time left: 1,084 s on average):

| Guess of the time left | Mean error | Too high |
|---|---|---|
| Straight line at expressway speed (textbook A\*) | 484 s | 0.0% |
| Learned (least squares) | 194 s | 31.8% |
| Learned × 0.95 (what A\* uses) | 200 s | 25.6% |

## Honest limitations

- **The model is tiny.** The validation rule picked one weight: a learned average speed. The more interesting feature sets lost. This is a project about *what* to learn for search, not a deep model.
- **Speeds are assumptions**, set by street class with no traffic, signals or turn costs, so the drive times are free-flow estimates, not what a map app would tell you at 5 PM.
- **The street data is the City's 2013 open-source release**; streets changed since then. Segments marked proposed, under construction, vacated or closed are left out; one-way flags are taken as given. The map draws each segment as a straight line between its two intersections.
- **The learned A\* can return a slower route** (on 21.2% of test trips, 0.86% slower on average, 22% in the worst case). Landmarks and straight-line A\* never do.
- **Random trips are not real trips**: destinations are uniform over intersections, so most trips are long (628 of 1,000 are over 10 km in a straight line). The safety factor was chosen on validation trips drawn the same way.
- **Milliseconds depend on the machine and the browser**; node counts do not, and they are the main measure.
- **The browser build needs Emscripten**, which my workspace couldn't download, so the WebAssembly build and its tests run in GitHub Actions; the native build and all the training ran locally with g++.

## How it's built

```
core/route.hpp         the graph, Dijkstra / A* (one search, four guesses), the learned guess and its least-squares fit,
                       landmarks, the cross-platform fingerprint; plain C++17, no libraries
wasm/api.cpp           what the page calls (rp_load, rp_route, rp_estimates, ...); JSON out
train/train.cpp        the whole experiment; writes reports/results.json and RESULTS.md
tests/tests.cpp        27 checks (random stream, heap order, least squares, a tiny graph with a one-way street, the Chicago
                       graph is strongly connected, straight line and landmarks never too high, exact methods agree with
                       Dijkstra, learned routes are real paths, the browser API and the fingerprint)
scripts/               prepare_graph.py (City data -> graph.bin), build_wasm.sh, test.sh, build_site.py, smoke_site.py,
                       check_results.py, make_icons.py
web/                   page, styles, PWA manifest, service worker, icons
data/graph.bin         the Chicago street graph
```

**CI.** GitHub Actions ([`route-planner.yml`](../.github/workflows/route-planner.yml)) rebuilds the street graph from the City's repository and checks it matches, runs the tests natively, re-trains and checks the results match, compiles to WebAssembly with Emscripten and runs the same tests under Node, opens the site in Chromium (waits for the first race, races a preset trip and a tapped trip, checks the results and the native/browser fingerprint), deploys to Hugging Face, checks the live Space, and builds the Android APK with Capacitor.

**Data:** street centerlines © City of Chicago, released under the MIT License ([Chicago/osd-street-center-line](https://github.com/Chicago/osd-street-center-line)).

## Tech

**C++17 (no libraries) · Emscripten / WebAssembly · Dijkstra · A\* search · learned heuristic (least squares) · ALT landmarks · graph algorithms (Tarjan's strongly connected components) · held-out evaluation · PWA · Capacitor (Android) · Playwright · GitHub Actions · Hugging Face Spaces**

**In one sentence, for interviews:** I built a route planner in C++ on Chicago's real street graph, compiled to the browser with WebAssembly, and learned an A\* heuristic from 40,000 exact travel times: on 1,000 held-out trips it explores 17.5% of what Dijkstra explores (textbook A\*: 47.9%) at a cost of 0.86% extra drive time, while an exact landmark method explores 9.2%, which taught me that for search heuristics an estimate that is too high hurts more than one that is vague.
