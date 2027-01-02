// The whole experiment: hold out 45 flowers, pick k by 5-fold cross-validation on the other 105 only, then score
// k-NN and two baselines once on the held-out 45. Writes reports/results.json and reports/RESULTS.md.
//     node scripts/experiment.mjs
import { readFileSync, writeFileSync } from "node:fs";
import {
  accuracy, fitCentroid, fitKnn, fitMajority, folds, predictCentroid, predictKnn, stratifiedSplit, toX, toY, wilson,
} from "../src/knn.js";

const ROOT = new URL("..", import.meta.url);
const { rows } = JSON.parse(readFileSync(new URL("data/iris.json", ROOT)));
const SEED = 2027, TEST_PER_CLASS = 15, FOLDS = 5, KS = [1, 3, 5, 7, 9, 11, 13, 15, 21];

const { train, test } = stratifiedSplit(rows, TEST_PER_CLASS, SEED);

// Choose k on training data only.
const cv = KS.map((k) => {
  const accs = folds(train, FOLDS, SEED).map(([tr, va]) => {
    const m = fitKnn(tr, k);
    return accuracy(toX(va).map((x) => predictKnn(m, x).species), toY(va));
  });
  return { k, cv_accuracy: accs.reduce((a, b) => a + b, 0) / accs.length };
});
const bestCv = Math.max(...cv.map((c) => c.cv_accuracy));
const kChosen = cv.find((c) => c.cv_accuracy === bestCv).k; // smallest k among the best

// Score once on the held-out flowers.
const X = toX(test), y = toY(test);
const knn = fitKnn(train, kChosen);
const knnPred = X.map((x) => predictKnn(knn, x).species);
const cen = fitCentroid(train);
const cenPred = X.map((x) => predictCentroid(cen, x));
const maj = fitMajority(train);
const majPred = X.map(() => maj);

const species = [...new Set(y)];
const confusion = Object.fromEntries(species.map((t) => [t, Object.fromEntries(species.map((p) =>
  [p, y.filter((v, i) => v === t && knnPred[i] === p).length]))]));
const mistakes = test.map((r, i) => ({ ...r, guess: knnPred[i] })).filter((r) => r.guess !== r.species);

const score = (pred) => {
  const a = accuracy(pred, y);
  return { accuracy: a, correct: Math.round(a * y.length), ci95: wilson(a, y.length) };
};
const res = {
  data: { flowers: rows.length, train: train.length, test: test.length, seed: SEED },
  cv: { folds: FOLDS, results: cv, k_chosen: kChosen },
  test: { knn: score(knnPred), nearest_centre: score(cenPred), majority: { ...score(majPred), guess: maj } },
  confusion,
  mistakes,
};
const round = (o) => JSON.parse(JSON.stringify(o, (_, v) => (typeof v === "number" ? Math.round(v * 1e4) / 1e4 : v)));
writeFileSync(new URL("reports/results.json", ROOT), JSON.stringify(round(res), null, 2) + "\n");

const pct = (v) => (100 * v).toFixed(1) + "%";
const ci = (s) => `${pct(s.ci95[0])} to ${pct(s.ci95[1])}`;
const md = `# Results

Written by \`node scripts/experiment.mjs\` (seed ${SEED}). ${rows.length} flowers: ${train.length} for training,
${test.length} held out (${TEST_PER_CLASS} of each species) and scored once.

## Choosing k (5-fold cross-validation on the ${train.length} training flowers only)

| k | CV accuracy |
|---|---|
${cv.map((c) => `| ${c.k}${c.k === kChosen ? " (chosen)" : ""} | ${pct(c.cv_accuracy)} |`).join("\n")}

## Held-out test (${test.length} flowers)

| Method | Right | Accuracy | 95% interval |
|---|---|---|---|
| k-NN, k = ${kChosen} (this app) | ${res.test.knn.correct} / ${test.length} | ${pct(res.test.knn.accuracy)} | ${ci(res.test.knn)} |
| Nearest species average | ${res.test.nearest_centre.correct} / ${test.length} | ${pct(res.test.nearest_centre.accuracy)} | ${ci(res.test.nearest_centre)} |
| Always "${maj}" (most common) | ${res.test.majority.correct} / ${test.length} | ${pct(res.test.majority.accuracy)} | ${ci(res.test.majority)} |

Confusion (rows = true species, columns = k-NN guess):

| | ${species.join(" | ")} |
|---|${species.map(() => "---").join("|")}|
${species.map((t) => `| ${t} | ${species.map((p) => confusion[t][p]).join(" | ")} |`).join("\n")}

Mistakes: ${mistakes.length ? mistakes.map((m) => `${m.species} guessed as ${m.guess} (petals ${m.petal_length} x ${m.petal_width} cm)`).join("; ") : "none"}.
`;
writeFileSync(new URL("reports/RESULTS.md", ROOT), md);
console.log(md);
