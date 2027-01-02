// k-nearest neighbours, written from scratch in plain JavaScript (no libraries), plus the two baselines it is
// compared against. The same file runs in Node (tests, experiment) and in the browser (the app).

export const FEATURES = ["sepal_length", "sepal_width", "petal_length", "petal_width"];

// Small seeded random number generator (mulberry32), so every split is reproducible.
export function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function shuffle(arr, rand) {
  const a = arr.slice();
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

export const toX = (rows) => rows.map((r) => FEATURES.map((f) => r[f]));
export const toY = (rows) => rows.map((r) => r.species);

// Split so each species keeps the same share in train and test.
export function stratifiedSplit(rows, testPerClass, seed) {
  const rand = rng(seed);
  const train = [], test = [];
  for (const sp of [...new Set(toY(rows))]) {
    const group = shuffle(rows.filter((r) => r.species === sp), rand);
    test.push(...group.slice(0, testPerClass));
    train.push(...group.slice(testPerClass));
  }
  return { train, test };
}

// Stratified k folds: returns an array of [trainRows, validRows].
export function folds(rows, k, seed) {
  const rand = rng(seed);
  const buckets = Array.from({ length: k }, () => []);
  for (const sp of [...new Set(toY(rows))]) {
    shuffle(rows.filter((r) => r.species === sp), rand).forEach((r, i) => buckets[i % k].push(r));
  }
  return buckets.map((valid, i) => [buckets.filter((_, j) => j !== i).flat(), valid]);
}

// Standardise each measurement (mean 0, sd 1) using the training rows only.
export function fitScaler(X) {
  const n = X.length, d = X[0].length;
  const mean = Array(d).fill(0), sd = Array(d).fill(0);
  for (const x of X) x.forEach((v, j) => (mean[j] += v / n));
  for (const x of X) x.forEach((v, j) => (sd[j] += (v - mean[j]) ** 2 / n));
  return { mean, sd: sd.map((s) => Math.sqrt(s) || 1) };
}
export const scale = (s, x) => x.map((v, j) => (v - s.mean[j]) / s.sd[j]);

export const dist = (a, b) => Math.sqrt(a.reduce((t, v, j) => t + (v - b[j]) ** 2, 0));

export function fitKnn(rows, k) {
  const X = toX(rows);
  const scaler = fitScaler(X);
  return { k, scaler, X: X.map((x) => scale(scaler, x)), y: toY(rows), rows };
}

// Returns the guess, the vote share, and the k nearest training flowers (closest first).
// A tie in the vote goes to the tied species whose nearest member is closest.
export function predictKnn(model, x) {
  const q = scale(model.scaler, x);
  const near = model.X.map((p, i) => ({ i, d: dist(p, q) }))
    .sort((a, b) => a.d - b.d || a.i - b.i)
    .slice(0, model.k);
  const votes = {};
  for (const n of near) votes[model.y[n.i]] = (votes[model.y[n.i]] || 0) + 1;
  const best = Math.max(...Object.values(votes));
  const guess = near.find((n) => votes[model.y[n.i]] === best);
  return {
    species: model.y[guess.i],
    share: best / model.k,
    votes,
    neighbours: near.map((n) => ({ ...model.rows[n.i], distance: n.d })),
  };
}

// Baseline 1: nearest class average (on the same standardised measurements).
export function fitCentroid(rows) {
  const X = toX(rows), y = toY(rows);
  const scaler = fitScaler(X);
  const centres = {};
  for (const sp of [...new Set(y)]) {
    const pts = X.filter((_, i) => y[i] === sp).map((x) => scale(scaler, x));
    centres[sp] = pts[0].map((_, j) => pts.reduce((t, p) => t + p[j], 0) / pts.length);
  }
  return { scaler, centres };
}
export function predictCentroid(m, x) {
  const q = scale(m.scaler, x);
  return Object.entries(m.centres).sort((a, b) => dist(a[1], q) - dist(b[1], q))[0][0];
}

// Baseline 2: always guess the most common species in training.
export function fitMajority(rows) {
  const c = {};
  for (const sp of toY(rows)) c[sp] = (c[sp] || 0) + 1;
  return Object.entries(c).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))[0][0];
}

export const accuracy = (pred, truth) => pred.filter((p, i) => p === truth[i]).length / truth.length;

// 95% Wilson interval for an accuracy measured on n flowers.
export function wilson(p, n, z = 1.96) {
  const d = 1 + (z * z) / n;
  const c = (p + (z * z) / (2 * n)) / d;
  const h = (z * Math.sqrt((p * (1 - p)) / n + (z * z) / (4 * n * n))) / d;
  return [Math.max(0, c - h), Math.min(1, c + h)];
}
