# 17 · Gift Finder (Dart + Flutter Web + a learned content-based recommender)

**Answer five quick questions about the person (who they are to you, what they love, their vibe, the kind of gift, your budget) and get gift ideas with the reasons behind each one. The recommender is a logistic regression on 345 answer-by-gift features, written and trained from scratch in Dart. The same Dart code runs in your browser with Flutter Web and installs on your phone.**

![Gift Finder demo](demo/demo.gif)

**🎁 [Try it live on Hugging Face](https://huggingface.co/spaces/imraghava/gift-finder)** · [Watch the demo video](demo/demo.mp4) · [Android app (APK)](https://github.com/imraghava/ml-projects/releases/tag/gift-finder-v1)

## The idea in plain English

Gift lists online sort by "most popular", which is why everyone gets the same candle. A good gift fits the person: what they love, who they are to you, and your budget.

A **content-based recommender** does that. It doesn't need anyone else's shopping history: it compares what you tell it about the person with what each gift *is* (its tags: interests, style, vibe, who it suits, price). The trick is how much each match should count. Is a gift for a coffee lover a good pick for someone who loves reading? Is $28 fine on a $25 budget? Instead of guessing those weights by hand, the model learns them from examples of who loved which gift.

Because it only needs a gift's tags, it can also recommend a gift that nobody has rated yet. Popularity can't.

## Try it yourself

**No install:** open [huggingface.co/spaces/imraghava/gift-finder](https://huggingface.co/spaces/imraghava/gift-finder), answer the five questions, and you get six gifts with a match score and the reasons ("Loves coffee", "Reading fans often like coffee gifts", "In your budget"). Press **Show 6 more**, **Change budget** or **Start over**. The **How it works** tab shows the test results. Nothing you pick leaves your browser.

**On your phone:** open the same link and choose **Add to Home Screen** (iPhone: Share → Add to Home Screen; Android: ⋮ → Install app). It works offline after the first visit. On Android you can also install the [APK from the release](https://github.com/imraghava/ml-projects/releases/tag/gift-finder-v1).

**On your computer:**

```bash
git clone https://github.com/imraghava/ml-projects.git
cd ml-projects/17-gift-finder
scripts/test.sh                       # the Dart recommender's 11 tests (Dart SDK 3, no packages needed)
scripts/test.sh --train               # re-train first (about 10 s; rewrites reports/ and the shipped weights)
cd app && flutter test                # 3 widget tests for the Flutter app (Flutter SDK)
flutter run -d chrome                 # the app in Chrome
```

## The ML part

**Gifts.** 150 generic gifts (no brands) that I wrote and tagged by hand: 15 interests, 5 styles (practical, fun, an experience, sentimental, cozy), 5 vibes, who each gift suits (partner, parent, friend, coworker, teen, kid) and a typical price. **30 gifts are held out completely**: the model never sees them in training.

**People (simulated).** There is no public dataset of "these five answers, and the gifts this person loved", so the trainer makes people up ([`simulator.dart`](core/lib/src/simulator.dart)). Each simulated person has hidden true tastes and the gift-giver answers the quiz about them, imperfectly:

- hidden second interests that go with the main ones (people who love coffee often like reading too), which the giver never mentions;
- the giver names a wrong interest 15% of the time, the wrong vibe 25% and the wrong style 30%;
- a hidden "quality" per gift that everyone feels a bit (what makes some gifts popular);
- a budget sweet spot: well over budget is bad and far under feels cheap; plus random personal taste.

Each of the **4,000 training people** sees 30 random training gifts and "loves" the ones in their personal top 8 (6.7% of 120,000 reactions). **600 dev people** were used to choose settings and **2,000 test people** were scored once, at the end. A test person's "favourites" are their true top 10 of all 150 gifts.

**Model** ([`features.dart`](core/lib/src/features.dart), [`model.dart`](core/lib/src/model.dart)):

1. **Features:** every answer is crossed with the matching tags of the gift: interests asked × gift interests (15 × 15), who × who it suits, style × style, vibe × vibe, budget × price band, how far over or under the budget, plus the gift's own tags. 345 features in all.
2. **Logistic regression**, from scratch: AdaGrad stochastic gradient descent with an L2 penalty, 8 passes. It learns one weight per feature, such as how much "asked Wellness" × "gift is Fitness" counts.
3. **Hybrid (what the app uses):** the model's score plus a little popularity (how often each gift was loved in training). The L2 penalty (1e-5) and the popularity weight (0.5) were chosen on the dev people only.

**Baselines.** Random gifts; the most loved gifts overall (popularity); and **hand-written tag rules**, the obvious content-based recommender: +2 per matching interest, +1 for the style, +0.5 for the vibe, −3 over budget, −10 if it doesn't suit them.

## Results

From [`reports/RESULTS.md`](reports/RESULTS.md), on the 2,000 held-out simulated people. *Top pick is a favourite*: the first gift is in their true top 10 of 150. *Precision@5*: share of the top 5 that are favourites. *NDCG@10*: how well the top 10 is ordered (1 = perfect).

| Method | Top pick is a favourite | Precision@5 | NDCG@10 | Over budget in top 5 |
|---|---|---|---|---|
| Random gifts | 6.5% | 6.7% | 0.055 | 33.6% |
| Most loved overall (popularity) | 34.9% | 25.2% | 0.220 | 9.7% |
| Hand-written tag rules | 75.4% | 62.6% | 0.554 | 0.7% |
| Learned content-based model | 82.1% | 69.2% | 0.630 | 2.2% |
| **Learned model + popularity (the app)** | **86.8%** | **71.7%** | **0.656** | 2.3% |

**Gifts it never saw in training** (only the 30 held-out gifts; favourites = true top 5 of those 30):

| Method | Top pick is a favourite | Precision@5 | NDCG@10 |
|---|---|---|---|
| Random gifts | 15.5% | 16.7% | 0.222 |
| Hand-written tag rules | **82.2%** | 61.1% | 0.760 |
| **Learned content-based model** | 80.3% | **65.2%** | **0.785** |

- On all 150 gifts the learned model beats the hand-written rules on every ranking measure (precision@5 69.2% vs 62.6%), and adding popularity helps a bit more (71.7%).
- On brand-new gifts popularity has nothing to go on, while the content-based model still works from the tags alone. There it's better than the rules on precision and NDCG, but **the rules' top pick is right slightly more often** (82.2% vs 80.3%).
- **What it learned:** the strongest links between *different* interests are Fashion → Art & crafts, Wellness → Fitness, Gardening → Cooking, Music → Tech and Games → Tech. These are links I planted in the simulator, so this shows the model can find hidden patterns, not that they are true of real people.
- The model also learned that going well over budget hurts a lot (weight −10.6 per 100% over) but a little over is tolerated (a $28 cold brew maker can still make the top 5 on a $25 budget), which is why its top 5 is over budget a little more often than the rules' (2.2% vs 0.7%).

## Honest limitations

- **The people are simulated.** I wrote the rules for their hidden tastes and for how often a gift-giver gets an answer wrong, and the model learns those patterns. The numbers show the method works when the world looks like my simulator, not how real people feel about real gifts.
- **The gifts and their tags are mine.** 150 gifts is a small catalog, and tags like "cozy" or "suits a coworker" are judgement calls.
- **The model's form fits the simulator.** The features cross the same answers and tags that the simulator uses, which makes learning easier than on real data. The hand-written rules are a fair, simple baseline, but not a tuned one.
- **The "match" number** is the model's score squashed to a percentage. It's a ranking score, not a calibrated chance.
- **Prices are rough US prices** and will vary by shop and country.

## How it's built

```
core/                  the recommender in plain Dart, no packages (runs in the tests, the trainer and the app)
├── lib/src/catalog.dart      150 hand-tagged gifts, the questions
├── lib/src/features.dart     345 answer-by-gift features
├── lib/src/model.dart        logistic regression (AdaGrad + L2), from scratch
├── lib/src/simulator.dart    simulated people with hidden tastes and imperfect answers
├── lib/src/rank.dart         tag-rules baseline, top-k, hit rate, precision, NDCG
├── lib/src/recommender.dart  the hybrid recommender and the plain-English reasons
├── lib/src/trained.dart      the trained weights (written by the trainer)
├── bin/train.dart            chooses settings on dev, trains, scores the test people once, writes reports/
└── test/run_tests.dart       11 tests with a tiny runner (no test package needed)
app/                   the Flutter app: lib/main.dart, 3 widget tests, web/ (PWA manifest, offline service worker, icons)
scripts/               test script, site builder, browser smoke test, results check, icon drawing
```

**Dart in the browser.** Flutter compiles the app and the `core` package to JavaScript and draws the interface with CanvasKit (WebAssembly). CanvasKit is served from the app itself, not a CDN, so it works offline and inside the Android app. The app turns on Flutter's accessibility tree, so screen readers (and the browser test) can read and press every button.

**CI.** GitHub Actions ([`gift-finder.yml`](../.github/workflows/gift-finder.yml)) runs the Dart tests, re-trains from scratch and checks that the results and the weights come out identical, runs the Flutter widget tests, builds the web app, opens it in Chromium and answers the five questions, deploys it to Hugging Face, checks the live Space, and builds the Android APK with Capacitor.

## Tech

**Dart 3 · Flutter Web (CanvasKit) · content-based recommender · logistic regression (AdaGrad SGD, from scratch) · feature crosses · simulation · NDCG / precision@k · PWA · Capacitor (Android) · Playwright · GitHub Actions · Hugging Face Spaces**

**In one sentence, for interviews:** I built a gift recommender in Dart and Flutter Web where a from-scratch logistic regression on 345 answer-by-gift features ranks 150 gifts from five questions: 71.7% precision@5 on 2,000 held-out simulated people vs 62.6% for hand-written tag rules, and it still works on gifts it never saw in training, where popularity can't.
