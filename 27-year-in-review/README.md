# 27 · 2026 Year in Review (Python + SQL: Pyodide + DuckDB-WASM)

**A dashboard of every finished project in this repository: 24 projects, 12 programming languages, 43,442 lines of code and 75 commits, counted by SQL queries on the repository's own git history in DuckDB. A small text model written from scratch in Python (TF-IDF + k-means) groups the projects by their READMEs and names the family of the 31 ideas planned next: 71.0% right on those held-out ideas, vs 51.6% for "the project that shares the most words" and 38.7% for "always say the biggest family". It then ranks the ideas by how new they are. Both engines run in your browser: SQL in DuckDB-WASM, Python in Pyodide.**

![2026 Year in Review demo](demo/demo.gif)

**📊 [Try it live on Hugging Face](https://huggingface.co/spaces/imraghava/year-in-review)** · [Watch the demo video](demo/demo.mp4) · [Android app (APK)](https://github.com/imraghava/ml-projects/releases/tag/year-in-review-v1)

## The idea in plain English

At the end of a year of building, two questions are worth asking: **what did I actually build**, and **what should I build next?**

The first is a counting question, so it gets SQL. A script reads the repository's git history at one fixed commit and turns it into four small tables: the projects, the lines of code per language, the commits, and the 31 ideas planned for January. Eight SQL queries (window functions, a full outer join, a generated calendar of days) turn those tables into the dashboard, and you can type your own.

The second is a judgement, so it gets a model. Each project's README is turned into a vector of weighted words (TF-IDF: a word counts more when it is frequent in this README and rare in the others). Then:

- **Groups:** k-means puts similar READMEs together. It never sees any labels; the number of groups is picked by the silhouette score, a measure of how tight and separate the groups are.
- **Families:** I gave each project one of five families by hand (language and text; games, agents and reinforcement learning; prediction from tables; maps, time and search; images). The model learns the average vector of each family and names the family of a new idea by the closest one.
- **What next:** each planned idea gets a novelty score, 1 minus its similarity to the closest project already built. With nothing picked, the biggest gaps come first; pick projects you liked and the list re-ranks by resemblance to those.

The honest test: the 31 planned ideas are one-line descriptions the model never saw. I wrote their family labels before writing any model code, then scored the model once.

## Try it yourself

**No install:** open [huggingface.co/spaces/imraghava/year-in-review](https://huggingface.co/spaces/imraghava/year-in-review). The first visit downloads about 49 MB (DuckDB-WASM is 34 MB, Python 10 MB); after that it works offline.

- **Dashboard:** the totals, lines of code by language, commits per day, projects by language, families built vs planned, where each project runs, and every project with its headline result and live link. Every chart has its SQL underneath.
- **Clusters:** the groups the model found, with each group's top words. Move the slider to re-run k-means in Python with 3 to 8 groups. Tap a project to see its three closest neighbours.
- **What next:** type any idea and see its family, its closest built project and its novelty. Below it, the 31 planned ideas ranked by novelty, or by how much they resemble the projects you pick.
- **SQL:** write your own query against the four tables (`projects`, `loc`, `commits`, `planned`), or start from an example.
- **Results:** the measured tables below.

**On your phone:** open the same link and choose **Add to Home Screen** (iPhone: Share → Add to Home Screen; Android: ⋮ → Install app). On Android you can also install the [APK from the release](https://github.com/imraghava/ml-projects/releases/tag/year-in-review-v1).

**On your computer** (Python 3.10+, Node 20+):

```bash
git clone https://github.com/imraghava/ml-projects.git
cd ml-projects/27-year-in-review
pip install -e ".[dev]"
pytest -q                      # 14 tests, including every dashboard query in DuckDB
review experiments             # re-runs the model, writes reports/results.json and RESULTS.md
python scripts/collect.py      # rebuilds data/repo.json from the git history (needs the full history)
npm ci && python scripts/build_site.py && python -m http.server -d dist 8027   # then open http://localhost:8027
```

## How it works

1. **The snapshot** ([`scripts/collect.py`](scripts/collect.py)): `git ls-tree`, `git show` and `git log` at commit `d15d032` (Dec 30, 2026, the last commit before this project). For each of the 24 projects in the root README table: lines of code per language (every code file in the folder, plus the project's CI workflow; lock files, data and minified files left out), test files, commits, the headline from the root README, the live link, and the README text with code, links and numbers removed. Projects 22 and 23 are left out because they are not finished. CI re-runs the script and checks the file matches byte for byte.
2. **The tables and the SQL** ([`sql/dashboard.sql`](sql/dashboard.sql)): the page runs these queries in DuckDB-WASM; the tests run the same file in DuckDB for Python and check the totals agree with the snapshot.
3. **Words to vectors** ([`src/review/text.py`](src/review/text.py)): lowercase words of 3 or more signs (so `c++` counts), a short stop list, plurals folded, sublinear term frequency, smoothed IDF, words in at least 2 READMEs: 1,131 words. These settings were fixed before any result and never tuned.
4. **Groups** ([`src/review/cluster.py`](src/review/cluster.py)): spherical k-means (cosine similarity) with k-means++ seeding and 50 restarts, k from 3 to 8 chosen by the silhouette score. Adjusted Rand index and purity compare the groups to the families afterwards. The silhouette matches scikit-learn's and the Rand index matches scikit-learn's in the tests.
5. **Families and novelty** ([`src/review/model.py`](src/review/model.py)): nearest family centre for the family; 1 minus the highest cosine similarity to a built project for novelty.

Everything is pure Python with no libraries, so the same files run in CPython and in Pyodide; CI checks Pyodide gives the same groups as CPython.

## Results

From [`reports/RESULTS.md`](reports/RESULTS.md), written by `review experiments`. CI re-runs it and checks nothing changed.

**Held-out test: name the family of 31 planned ideas the model never saw.**

| Method | Right |
|---|---|
| **Nearest family centre (TF-IDF, this model)** | **71.0%** (22 of 31) |
| The built project that shares the most words (no weighting) | 51.6% |
| Always say the biggest family (language and text) | 38.7% |

| Family | Ideas | Model right |
|---|---|---|
| Language and text | 12 | 11 |
| Games, agents and RL | 10 | 8 |
| Prediction from tables | 7 | 3 |
| Images | 2 | 0 |

Two ideas (a handwriting recognizer and a photo palette compressor) are about images, a family with no built project, so the model cannot name it and they count as wrong. On the other 29 it gets 75.9%. Prediction from tables is its weak spot: ideas like "Log Anomaly Finder" and "Query Race" were called "maps, time and search".

**Groups of the built projects** (labels never used). The silhouette score was best at k = 3 (0.077; k = 4 to 8: 0.075 to 0.050). All of these are low: the groups overlap a lot.

| Grouping | Agreement with the families (adjusted Rand) | Purity |
|---|---|---|
| **Groups found from README words (k = 3)** | **0.442** | 70.8% |
| Group by programming language | 0.112 | 75.0% |
| Random groups of the same sizes (mean of 2,000) | 0.001 | |

| Group | Top words | Projects |
|---|---|---|
| 1 | word, model, text, story, page, net | 01, 09, 10, 11, 16, 19, 25 (all 7 language and text) |
| 2 | auc, loan, xgboost, version, model, non | 02 to 08 (5 tables, 1 text, 1 maps) |
| 3 | android, game, install, rule, apk, learned | 12 to 15, 17, 18, 20, 21, 24, 26 (5 agents, 3 maps, 2 tables) |

- **Group 3 is partly about *when*, not *what*.** Its top words are "android", "install" and "apk": every daily project from Dec 15 on has the same "install it on your phone" section, and the model picked that up. Group 2 is the early loan-model series (projects 03 to 07) plus the two other early projects. A README template is a real signal in the words; a reader should know the groups reflect it.
- **Language purity looks good (75.0%) only because 11 of the 24 projects are Python**; agreement with the families is low (0.112).
- **Nearest neighbours:** of each project's 3 most similar projects, 68.1% are in its family (random: 23.5%).

**Most novel planned ideas** (furthest from anything built): Elevator Dispatcher (0.919), Log Anomaly Finder (0.908), Shopping Basket Explorer (0.906), January in Review (0.899), Email Triage (0.899). The two image ideas average 0.873, a little above the other families (0.849 to 0.863): with one-line ideas against long READMEs, every idea looks quite new, so the spread is small.

**The dashboard's numbers** (SQL on the snapshot): 24 projects in 12 languages; 43,442 lines of code (Python 19,095, 44%, including the demo-video scripts every project has); 75 commits from Dec 12 to Dec 30 (27 on Dec 12, when the first ten projects went in, then 12 on Dec 29); 18 live apps; 12 run entirely in the browser.

## Honest limitations

- **The family labels are mine** (written by Claude from each project's title and AI part, before any model code), and some are judgement calls: "Viral or Not" could be games or tables, "Rate Limiter Lab" could be agents or systems. Different labels would give different scores.
- **The data is small:** 24 projects to learn from and 31 one-line ideas to test on. One idea is 3.2 points of accuracy.
- **Training and test texts are very different**: long READMEs vs one-line ideas. That is part of the test, but it is also why the novelty scores are all high.
- **Novelty is a ranking, not a recommendation that was tested.** There is no ground truth for "a good next project"; the list shows which ideas share the fewest weighted words with what exists.
- **The snapshot is frozen at Dec 30**, so this project and today's commits are not in it. The repository's history starts on Dec 12, when the first ten projects were pushed within one day, so their commit counts (1 or 2 for most of them) say nothing about how long they took.
- **Lines of code include the demo, image and video scripts** of each project and its CI workflow, and count blank lines and comments.

## How it's built

```
scripts/collect.py     git history at one commit -> data/repo.json
data/                  repo.json (the snapshot), built.csv (projects + hand-written families), planned.csv (the 31 ideas,
                       from the project schedule, + families), families.csv
sql/dashboard.sql      the dashboard's eight queries
src/review/            text.py (TF-IDF), cluster.py (k-means, silhouette, Rand index, purity), model.py (families,
                       novelty, recommendations, experiments), api.py (what the page calls), tables.py, cli.py
tests/                 14 tests: tokenizer, TF-IDF, Rand index and silhouette against scikit-learn, k-means, the
                       family model, recommendations, the Pyodide API, test ideas not in training, results reproduce,
                       every SQL query in DuckDB agrees with the snapshot, the snapshot reproduces from git
scripts/               build_site.py, pyodide_smoke.mjs, smoke_site.py, make_icons.py
web/                   page, styles, PWA manifest, service worker, icons; DuckDB-WASM bundled with esbuild
```

**CI.** GitHub Actions ([`year-in-review.yml`](../.github/workflows/year-in-review.yml)) rebuilds the snapshot from the full git history and checks it matches, lints and runs the tests, re-runs the experiments and checks the results match, builds the site, runs the Python inside Pyodide and compares it with CPython, opens the site in Chromium (dashboard totals, groups, the slider, an idea, liked projects, a SQL query of its own, the Results tab), deploys to Hugging Face, checks the live Space, and builds the Android APK with Capacitor.

## Tech

**Python (no libraries) · SQL · DuckDB-WASM · Pyodide · TF-IDF · k-means (spherical, k-means++) · silhouette score · adjusted Rand index · nearest-centroid classifier · content-based recommendations · held-out evaluation · git as a data source · esbuild · PWA · Capacitor (Android) · Playwright · GitHub Actions · Hugging Face Spaces**

**In one sentence, for interviews:** I built a year-in-review dashboard that counts a portfolio of 24 projects with SQL on its own git history in DuckDB-WASM and groups them with a from-scratch TF-IDF and k-means model in Python running in Pyodide; on 31 planned ideas it never saw, it names the right family 71.0% of the time vs 51.6% for raw word overlap, and it showed me that one of its three groups was really "projects written from the same README template".
