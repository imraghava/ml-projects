# 15 · Resolution Keeper (Kotlin/JS + a model that predicts which habits stick)

**A New Year habit tracker that tells you the chance each habit is still going in week 10, and why. The model is a logistic regression on your streaks, written and trained in Kotlin. The same Kotlin code is compiled to JavaScript, so everything runs in your browser and installs on your phone. Game theory #19: the game between today-you and future-you.**

![Resolution Keeper demo](demo/demo.gif)

**🎯 [Try it live on Hugging Face](https://huggingface.co/spaces/imraghava/resolution-keeper)** · [Watch the demo video](demo/demo.mp4) · [Android app (APK)](https://github.com/imraghava/ml-projects/releases/tag/resolution-keeper-v1)

## The idea in plain English

Most New Year resolutions fade by February. Tick off your habit each day, and after a week the app tells you the chance it's still going in week 10 (done on at least 5 of days 64-70, about the point where research says a daily habit starts to feel automatic). It also says what is pushing the chance up or down: your streak, a run of missed days, a commitment you made.

The second tab is the game behind it. **Future-you** gets the benefit of the habit; **today-you** pays the effort and only counts part of the benefit. Economists call that *present bias* (the beta-delta model, Laibson 1997), and it makes you a different player from one day to the next. Each day you do the habit it gets easier; each skip lets it fade. A **commitment device** (telling a friend, putting money on it) changes today-you's payoff, the way Ulysses had himself tied to the mast. Slide the two dials and watch one simulated person, or 300 of them, keep or drop the habit.

## Try it yourself

**No install:** open [huggingface.co/spaces/imraghava/resolution-keeper](https://huggingface.co/spaces/imraghava/resolution-keeper). It starts with three sample habits; press **Start fresh** for your own. Your habits stay in your browser.

**On your phone:** open the same link and choose **Add to Home Screen** (iPhone: Share → Add to Home Screen; Android: ⋮ → Install app). It works offline. On Android you can also install the [APK from the release](https://github.com/imraghava/ml-projects/releases/tag/resolution-keeper-v1).

**On your computer** (Java 17+, Node, Python 3; no Gradle needed):

```bash
git clone https://github.com/imraghava/ml-projects.git
cd ml-projects/15-resolution-keeper
scripts/build.sh            # downloads the Kotlin compiler, runs 11 tests, compiles Kotlin to JavaScript, builds dist/
scripts/build.sh --train    # the same, but re-trains the models first (rewrites reports/ and TrainedModel.kt)
python3 -m http.server -d dist 8015    # open http://localhost:8015
```

## The ML part

**Data.** 8,000 simulated people for training and 4,000 others for the test, each living 70 days of a resolution ([`Simulator.kt`](src/common/Simulator.kt)). Each person has a hidden present bias, effort cost, benefit, a New Year buzz that fades, habit strength that builds with each repetition and decays with each skip, harder weekends, bad patches (travel, illness) and a goal whose importance drifts. A quarter of them have a commitment device. **All of this is synthetic: I wrote the rules.**

**Features.** Only what a tracker can see: share of days done, the last 7 days, the trend since week 1, the current and longest streak, how often two days in a row were missed, whether weekends slip, and whether there's a commitment. None of the hidden traits.

**Model.** Logistic regression on standardized features, fitted by Newton's method with an L2 penalty chosen on a validation split ([`Logistic.kt`](src/common/Logistic.kt)). One model per checkpoint (day 7, 14, 21, 28): each sees only the first d days. Trained on the JVM by [`Train.kt`](src/jvm/Train.kt), which writes the weights into [`TrainedModel.kt`](src/common/TrainedModel.kt). The browser can also re-train from scratch in about a tenth of a second.

**Baselines.** Always guessing "won't stick" (the majority class), and the obvious rule "done on at least t of the days so far", with t tuned on the training set. For ranking, the baseline AUC is the share of days done.

## Results

From [`reports/RESULTS.md`](reports/RESULTS.md), on 4,000 held-out simulated people (37.0% of their habits stuck):

| Checkpoint | Model AUC | Baseline AUC (days done) | Model accuracy | Baseline rule | Always "won't stick" | Model Brier | Base-rate Brier |
|---|---|---|---|---|---|---|---|
| day 7 | **0.828** | 0.808 | **76.7%** | 74.7% (≥ 6 of 7 days) | 63.0% | 0.160 | 0.233 |
| day 14 | **0.869** | 0.853 | **79.1%** | 78.1% (≥ 12 of 14) | 63.0% | 0.141 | 0.233 |
| day 21 | **0.896** | 0.880 | **81.3%** | 80.2% (≥ 17 of 21) | 63.0% | 0.125 | 0.233 |
| day 28 | **0.917** | 0.900 | **84.3%** | 82.6% (≥ 22 of 28) | 63.0% | 0.111 | 0.233 |

**A harder world it never saw** (the buzz fades faster, more bad patches; only 24.1% stick): AUC 0.821 at day 7 up to 0.924 at day 28, still 0.015-0.022 above the baseline at every checkpoint.

**Calibration** (day-21 model): habits given 0-20% stuck 5.6% of the time (predicted 5.6%), 60-80% stuck 69.7% (predicted 70.2%), 80-100% stuck 86.3% (predicted 86.0%).

**Inside the simulator**, the same 4,000 people on the same days: 29.7% stick with no commitment device, 58.8% if everyone adds a stake. That shows the logic of the game; it is not a measured effect on real people.

## Honest limitations

- **The people are simulated.** The model learns the world I wrote, and the near-perfect calibration is only because the test people come from the same simulator. How well it predicts real people is unknown until it's tested on real check-ins.
- **The baseline is strong.** "How many days have you done so far" gets most of the way; the model adds a modest, consistent 0.015-0.02 AUC and 1-2 points of accuracy. I'd rather show that than hide it.
- **Correlated features.** Days done, the last week and the streak move together, so the smaller weights can have surprising signs (I removed one feature, "bounced back after a miss", because its weight came out negative and the explanation read as nonsense).
- **Week 10 is a cut-off I chose**, inspired by Lally et al. (2010), whose participants took a median of 66 days to reach automaticity, with a wide range.
- Predictions use the first 4 weeks only. After that the app keeps tracking but the chance doesn't change.

## How it's built

```
src/common/      shared Kotlin, compiled for the JVM and for the browser
├── Rng.kt          Mulberry32 random numbers (same results on the JVM and in JavaScript)
├── Simulator.kt    the today-you vs future-you model of a resolution (synthetic people)
├── Features.kt     what the model sees: streak features from check-ins
├── Logistic.kt     logistic regression (Newton's method + L2), AUC, Brier, log loss
├── Api.kt          JSON functions the page calls
└── TrainedModel.kt the learned weights (generated)
src/jvm/Train.kt    trains, evaluates, writes reports/ and TrainedModel.kt
src/js/Exports.kt   @JsExport entry points for the page
tests/Tests.kt      11 tests (kotlin.test)
web/                page, CSS, a little JavaScript for drawing, PWA manifest and offline cache
scripts/            build.sh (kotlinc + kotlinc-js), smoke test in Node, site builder, results check
```

**Kotlin in the browser without Gradle.** `kotlinc-js` (from the Kotlin compiler release) compiles the shared code to a 200 KB JavaScript file. A Node smoke test checks that the browser build gives the same prediction and the same simulated days as the JVM, to the last digit.

**CI.** GitHub Actions runs the tests, re-trains from scratch and checks the committed results, compiles to JavaScript, publishes to Hugging Face, and builds an Android APK with Capacitor.

## Tech

**Kotlin 2.3 · Kotlin/JS (IR compiler) · logistic regression (Newton's method, from scratch) · agent-based simulation · behavioural game theory (present bias, commitment devices) · kotlin.test · vanilla JavaScript + SVG · PWA · Capacitor (Android) · GitHub Actions · Hugging Face Spaces · Playwright**

**In one sentence, for interviews:** I built a habit tracker in Kotlin that compiles to JavaScript, with a from-scratch logistic regression that predicts from 3 weeks of check-ins whether a habit lasts to week 10 (AUC 0.896 on held-out simulated people vs 0.880 for counting days done), trained on a present-bias simulation of the game between today-you and future-you.
