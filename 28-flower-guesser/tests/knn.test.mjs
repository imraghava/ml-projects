import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import {
  accuracy, fitCentroid, fitKnn, fitMajority, fitScaler, folds, predictCentroid, predictKnn, rng, scale,
  stratifiedSplit, toX, wilson,
} from "../src/knn.js";

const { rows } = JSON.parse(readFileSync(new URL("../data/iris.json", import.meta.url)));
const res = JSON.parse(readFileSync(new URL("../reports/results.json", import.meta.url)));

test("the data is Fisher's 150 flowers, 50 of each species", () => {
  assert.equal(rows.length, 150);
  for (const sp of ["setosa", "versicolor", "virginica"]) assert.equal(rows.filter((r) => r.species === sp).length, 50);
  // Rows 35 and 38 match Fisher's paper (the old UCI file had them wrong).
  assert.deepEqual(toX([rows[34], rows[37]]), [[4.9, 3.1, 1.5, 0.2], [4.9, 3.6, 1.4, 0.1]]);
});

test("the split is stratified, reproducible and has no overlap", () => {
  const a = stratifiedSplit(rows, 15, 1), b = stratifiedSplit(rows, 15, 1);
  assert.deepEqual(a, b);
  assert.equal(a.test.length, 45);
  assert.equal(a.train.length, 105);
  assert.equal(a.test.filter((r) => a.train.includes(r)).length, 0);
  assert.equal(a.test.filter((r) => r.species === "virginica").length, 15);
});

test("folds cover every training row exactly once", () => {
  const f = folds(rows, 5, 3);
  assert.equal(f.length, 5);
  assert.equal(f.reduce((t, [, v]) => t + v.length, 0), 150);
  assert.equal(new Set(f.flatMap(([, v]) => v)).size, 150);
});

test("the scaler gives mean 0 and sd 1", () => {
  const X = toX(rows), s = fitScaler(X);
  const z = X.map((x) => scale(s, x));
  for (let j = 0; j < 4; j++) {
    const m = z.reduce((t, x) => t + x[j], 0) / z.length;
    const v = z.reduce((t, x) => t + (x[j] - m) ** 2, 0) / z.length;
    assert.ok(Math.abs(m) < 1e-9 && Math.abs(v - 1) < 1e-9);
  }
});

test("1-NN finds a training flower itself", () => {
  const m = fitKnn(rows, 1);
  const p = predictKnn(m, toX([rows[120]])[0]);
  assert.equal(p.neighbours[0].distance, 0);
  assert.equal(p.species, rows[120].species);
});

test("k-NN votes, shares and tie-break", () => {
  const tiny = [
    { sepal_length: 0, sepal_width: 0, petal_length: 0, petal_width: 0, species: "a" },
    { sepal_length: 0, sepal_width: 0, petal_length: 10, petal_width: 0, species: "b" },
    { sepal_length: 0, sepal_width: 0, petal_length: 2, petal_width: 0, species: "b" },
    { sepal_length: 0, sepal_width: 0, petal_length: 8, petal_width: 0, species: "a" },
  ];
  const m = fitKnn(tiny, 2);
  const p = predictKnn(m, [0, 0, 0.5, 0]); // nearest: a (0), then b (2): a tie goes to the closer one
  assert.equal(p.species, "a");
  assert.equal(p.share, 0.5);
  assert.equal(fitKnn(tiny, 3).k, 3);
});

test("baselines", () => {
  const c = fitCentroid(rows);
  assert.equal(predictCentroid(c, [5.0, 3.4, 1.5, 0.2]), "setosa");
  assert.equal(fitMajority(rows.slice(0, 60)), "setosa");
  assert.equal(accuracy(["a", "b"], ["a", "c"]), 0.5);
});

test("the Wilson interval", () => {
  const [lo, hi] = wilson(0.5, 100);
  assert.ok(Math.abs(lo - 0.4038) < 1e-3 && Math.abs(hi - 0.5962) < 1e-3);
  assert.equal(wilson(1, 10)[1], 1);
});

test("the random generator is seeded", () => {
  const a = rng(7), b = rng(7);
  assert.equal(a(), b());
});

test("the committed results are what the model gives now", () => {
  const { train, test: held } = stratifiedSplit(rows, 15, res.data.seed);
  const m = fitKnn(train, res.cv.k_chosen);
  const acc = accuracy(toX(held).map((x) => predictKnn(m, x).species), held.map((r) => r.species));
  assert.equal(Math.round(acc * 1e4) / 1e4, res.test.knn.accuracy);
  assert.ok(res.test.knn.accuracy > res.test.nearest_centre.accuracy);
  assert.ok(res.test.nearest_centre.accuracy > res.test.majority.accuracy);
});
