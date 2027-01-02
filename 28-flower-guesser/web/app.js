import { FEATURES, fitKnn, predictKnn, stratifiedSplit } from "./knn.js";

const COLORS = { setosa: "#f472b6", versicolor: "#60a5fa", virginica: "#a78bfa" };
const LABELS = { sepal_length: "Sepal length", sepal_width: "Sepal width", petal_length: "Petal length", petal_width: "Petal width" };
const $ = (id) => document.getElementById(id);

const [{ rows }, res] = await Promise.all([
  fetch("iris.json").then((r) => r.json()),
  fetch("results.json").then((r) => r.json()),
]);
// The app uses exactly the model that was tested: the same 105 training flowers and the k chosen by cross-validation.
const { train, test } = stratifiedSplit(rows, 15, res.data.seed);
let model = fitKnn(train, res.cv.k_chosen);

const range = (f) => {
  const v = rows.map((r) => r[f]);
  return [Math.floor(Math.min(...v) * 2) / 2 - 0.5, Math.ceil(Math.max(...v) * 2) / 2 + 0.5];
};
const start = { sepal_length: 6.0, sepal_width: 3.0, petal_length: 4.2, petal_width: 1.3 };
$("sliders").innerHTML = FEATURES.map((f) => {
  const [lo, hi] = range(f);
  return `<label class="sl"><span>${LABELS[f]}</span><input type="range" id="${f}" min="${Math.max(0, lo)}" max="${hi}" step="0.1" value="${start[f]}"><output id="${f}-v"></output></label>`;
}).join("");
$("k").innerHTML = res.cv.results.map((c) => `<option ${c.k === res.cv.k_chosen ? "selected" : ""}>${c.k}</option>`).join("");

const current = () => FEATURES.map((f) => Number($(f).value));

function draw(x, p) {
  const cv = $("plot"), c = cv.getContext("2d");
  const W = cv.width, H = cv.height, pad = 36;
  const [x0, x1] = [0.5, 7.5], [y0, y1] = [0, 2.8];
  const sx = (v) => pad + ((v - x0) / (x1 - x0)) * (W - pad - 10);
  const sy = (v) => H - pad - ((v - y0) / (y1 - y0)) * (H - pad - 10);
  c.clearRect(0, 0, W, H);
  c.strokeStyle = "#3b355c"; c.fillStyle = "#a8a2c8"; c.font = "12px system-ui"; c.lineWidth = 1;
  for (let v = 1; v <= 7; v++) { c.beginPath(); c.moveTo(sx(v), sy(y0)); c.lineTo(sx(v), sy(y1)); c.stroke(); c.fillText(v, sx(v) - 3, H - pad + 16); }
  for (let v = 0.5; v <= 2.5; v += 0.5) { c.beginPath(); c.moveTo(sx(x0), sy(v)); c.lineTo(sx(x1), sy(v)); c.stroke(); c.fillText(v, 6, sy(v) + 4); }
  for (const r of train) { c.fillStyle = COLORS[r.species]; c.globalAlpha = 0.75; c.beginPath(); c.arc(sx(r.petal_length), sy(r.petal_width), 4, 0, 7); c.fill(); }
  c.globalAlpha = 1; c.strokeStyle = "#fde68a";
  for (const n of p.neighbours) { c.beginPath(); c.moveTo(sx(x[2]), sy(x[3])); c.lineTo(sx(n.petal_length), sy(n.petal_width)); c.stroke(); }
  c.lineWidth = 3; c.beginPath(); c.arc(sx(x[2]), sy(x[3]), 9, 0, 7); c.stroke(); c.lineWidth = 1;
  let lx = W - 120;
  Object.entries(COLORS).forEach(([sp, col], i) => { c.fillStyle = col; c.beginPath(); c.arc(lx, 20 + i * 18, 5, 0, 7); c.fill(); c.fillStyle = "#e9e6ff"; c.fillText(sp, lx + 10, 24 + i * 18); });
}

function update() {
  const x = current();
  FEATURES.forEach((f, i) => ($(`${f}-v`).textContent = x[i].toFixed(1)));
  const p = predictKnn(model, x);
  $("guess").innerHTML = `<span class="sp" style="color:${COLORS[p.species]}">Iris ${p.species}</span>
    <span class="muted">${Math.round(p.share * model.k)} of ${model.k} nearest flowers agree</span>`;
  $("votes").innerHTML = Object.keys(COLORS).map((sp) => {
    const v = p.votes[sp] || 0;
    return `<div class="bar"><span>${sp}</span><i style="width:${(100 * v) / model.k}%;background:${COLORS[sp]}"></i><b>${v}</b></div>`;
  }).join("");
  $("nb").innerHTML = p.neighbours.map((n, i) => `<tr><td>${i + 1}</td><td style="color:${COLORS[n.species]}">${n.species}</td>${FEATURES.map((f) => `<td>${n[f]}</td>`).join("")}<td>${n.distance.toFixed(2)}</td></tr>`).join("");
  draw(x, p);
  document.body.dataset.guess = p.species;
}

for (const f of FEATURES) $(f).addEventListener("input", () => { $("truth").textContent = ""; update(); });
$("k").addEventListener("change", () => { model = fitKnn(train, Number($("k").value)); update(); });
let next = 0;
$("held-out").addEventListener("click", () => {
  const r = test[(next++ * 7) % test.length];
  FEATURES.forEach((f) => ($(f).value = r[f]));
  update();
  const ok = document.body.dataset.guess === r.species;
  $("truth").innerHTML = `This flower was not used for training. It really is <b style="color:${COLORS[r.species]}">Iris ${r.species}</b>: the guess is ${ok ? "right ✓" : "wrong ✗"}.`;
});

const pct = (v) => (100 * v).toFixed(1) + "%";
const t = res.test;
const row = (name, s, cls) => `<tr class="${cls}"><td>${name}</td><td>${s.correct} / ${res.data.test}</td><td><b>${pct(s.accuracy)}</b></td><td>${pct(s.ci95[0])} to ${pct(s.ci95[1])}</td></tr>`;
$("res").innerHTML = `<p>${res.data.test} flowers (15 of each species) were set aside before anything was trained, and scored once.
  k = ${res.cv.k_chosen} was chosen by 5-fold cross-validation on the ${res.data.train} training flowers only.</p>
  <table><thead><tr><th>Method</th><th>Right</th><th>Accuracy</th><th>95% interval</th></tr></thead><tbody>
  ${row(`k-nearest neighbours, k = ${res.cv.k_chosen} (this app)`, t.knn, "win")}
  ${row("Nearest species average", t.nearest_centre, "")}
  ${row(`Always guess "${t.majority.guess}"`, t.majority, "")}
  </tbody></table>
  <p class="muted">Only ${res.data.test} test flowers, so the interval is wide: one more mistake would move the score by 2.2 points.
  The one miss: ${res.mistakes.map((m) => `a ${m.species} with ${m.petal_length} × ${m.petal_width} cm petals, guessed ${m.guess}`).join("; ")}.</p>`;

update();
document.body.dataset.ready = "1";

if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
