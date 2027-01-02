# 28 · Iris Flower Guesser (plain JavaScript)

**Move four sliders and a k-nearest-neighbours model, written from scratch in plain JavaScript with no libraries, guesses which of three iris species a flower is. On 45 flowers held out before anything was trained it gets 44 right (97.8%), vs 84.4% for "the closest species average" and 33.3% for always guessing one species. A light New Year's Day build: one small, honest model on a classic dataset.**

![Iris Flower Guesser demo](demo/demo.gif)

**🌸 [Try it live on Hugging Face](https://huggingface.co/spaces/imraghava/flower-guesser)**

## The idea in plain English

In 1935 the botanist Edgar Anderson measured 150 iris flowers from three species: the length and width of the outer leaves (sepals) and of the petals. The statistician Ronald Fisher published the numbers in 1936, and they have been the "hello world" of classification ever since.

k-nearest neighbours is the simplest model that learns from examples: to guess a new flower, find the *k* measured flowers most like it and let them vote. "Most like it" means the shortest distance over the four measurements, after putting each measurement on the same scale (otherwise sepal length, the biggest number, would drown out petal width, the most telling one).

The app keeps 105 flowers as its memory. You move the sliders; it shows the guess, how many of the 7 neighbours agree, which flowers they are, and where they sit on a petal length vs width chart.

## Try it yourself

**No install:** open [huggingface.co/spaces/imraghava/flower-guesser](https://huggingface.co/spaces/imraghava/flower-guesser).

- Move the sliders and watch the guess and the neighbour lines change. Small petals are always *setosa*; the interesting part is the border between *versicolor* and *virginica*.
- **Try a held-out test flower** loads one of the 45 flowers the model never trained on, and says whether the guess is right.
- Change **k** to see why 1 neighbour is jumpy and 21 is blurry.

**On your phone:** open the same link and choose **Add to Home Screen** (iPhone: Share → Add to Home Screen; Android: ⋮ → Install app). It works offline after the first visit.

**On your computer** (Node 20+, no packages to install):

```bash
git clone https://github.com/imraghava/ml-projects.git
cd ml-projects/28-flower-guesser
npm test                         # 10 tests
npm run experiment               # re-runs the experiment, writes reports/results.json and RESULTS.md
npm run build && npm run serve   # then open http://localhost:8028
```

## How it works

- [`src/knn.js`](src/knn.js): the model and baselines in about 120 lines: a seeded random generator, a stratified split, stratified folds, a standard scaler fitted on training rows only, k-NN with a vote (a tie goes to the tied species whose nearest member is closest), the nearest-species-average baseline, the majority baseline, and a Wilson interval. The same file runs in Node and in the browser.
- [`scripts/experiment.mjs`](scripts/experiment.mjs): holds out 15 flowers of each species (seed 2027), picks k from 1 to 21 by 5-fold cross-validation on the 105 training flowers only, then scores each method once on the 45 held-out flowers.
- [`data/iris.json`](data/iris.json): the 150 flowers, from the npm package `ml-dataset-iris` 1.2.1. Rows 35 and 38 match Fisher's paper (an old, widely copied UCI file had them wrong); a test checks this.

## Results

From [`reports/RESULTS.md`](reports/RESULTS.md). CI re-runs the experiment and checks nothing changed.

Choosing k (5-fold cross-validation on the 105 training flowers): k = 7 scored best, 97.1% (k = 1: 93.3%, k = 21: 90.5%).

| Method (45 held-out flowers) | Right | Accuracy | 95% interval |
|---|---|---|---|
| **k-NN, k = 7 (this app)** | **44 / 45** | **97.8%** | 88.4% to 99.6% |
| Nearest species average | 38 / 45 | 84.4% | 71.2% to 92.3% |
| Always "setosa" | 15 / 45 | 33.3% | 21.4% to 47.9% |

Every *setosa* and *versicolor* was right. The one miss was a *virginica* with 5.0 × 1.5 cm petals, guessed *versicolor*: it sits right in the overlap on the chart.

## Honest limitations

- **It's a tiny, easy dataset.** Iris is famous because it is clean and nearly separable; 97.8% here says little about harder problems. It is a teaching model, not a botanist.
- **45 test flowers is few.** One mistake moves the score 2.2 points, and the 95% interval runs from 88.4% to 99.6%. The gap to the nearest-average baseline (44 vs 38 right) is clear; a gap of one or two flowers would not be.
- **The majority baseline is a coin toss between three ties.** Each species has 35 training flowers, so "most common" is a tie broken alphabetically; any single species would score 33.3%.
- **It only knows three species**, measured in one region in the 1930s. A rose or a different iris gets forced into one of the three; the app has no "I don't know".
- The data is real measurements, nothing synthetic; k was chosen on training folds only, and the test flowers were scored once.

## Tech

Plain JavaScript (ES modules), HTML canvas, Node's built-in test runner, a service worker and web manifest (installable PWA), Playwright for the browser check, GitHub Actions, Hugging Face static Space.

## One-sentence interview line

"I wrote k-nearest neighbours from scratch in plain JavaScript, chose k by cross-validation on the training set only, and it got 44 of 45 held-out iris flowers right versus 38 for a nearest-average baseline, with the interval to show how little 45 flowers can prove."
