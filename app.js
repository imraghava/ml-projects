// The page only draws: the lake, the rules and the Q-learning fishers are Scala, compiled to JavaScript by Scala.js
// (commons.js, exported as `Commons`). Every call is JSON text in and out.
import { Commons } from "./commons.js";

const $ = (s) => document.querySelector(s);
const J = (s) => JSON.parse(s);
const COLORS = ["#f59e0b", "#3b82f6", "#22c55e", "#ec4899", "#a78bfa"];
const PARAMS = {
  open: [[0, "none"]],
  quota: [[0.1, "10% of the fish a season"], [0.15, "15%"], [0.2, "20%"], [0.25, "25%"], [0.3, "30%"], [0.4, "40%"]],
  tax: [[0.1, "0.10 per tonne"], [0.2, "0.20"], [0.3, "0.30"], [0.4, "0.40"], [0.5, "0.50"], [0.6, "0.60"]],
  fines: [[0.5, "fine 0.5 per extra boat"], [1, "fine 1"], [2, "fine 2"], [4, "fine 4"], [8, "fine 8"]],
  closure: [[20, "below 20 tonnes"], [30, "below 30"], [40, "below 40"], [50, "below 50"], [60, "below 60"]],
};
const HELP = {
  open: "Anyone fishes as much as they like. A boat pays for itself until the lake is almost empty.",
  quota: "Each season the total catch may be at most this share of the fish; each fisher gets an equal part.",
  tax: "Every tonne landed pays a tax. The tax money is shared out equally, so the fishers as a group lose nothing.",
  fines: "Each fisher may send one boat. Half the time an inspector checks; each extra boat found is fined (fines shared out).",
  closure: "Nobody may fish while the lake holds fewer tonnes than this.",
};
const EPISODES = 4000;
let RES = null;
let trained = false;
let lakeNo = 0;
let busy = false;
let owner = ""; // which tab's lake the Scala session is fishing

// ---------- drawing ----------
const FISH = (() => { // fixed pseudo-random spots for up to 100 fish
  let s = 12345;
  const r = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  return Array.from({ length: 100 }, () => {
    const a = r() * Math.PI * 2, d = Math.sqrt(r());
    return [0.5 + 0.42 * d * Math.cos(a), 0.58 + 0.3 * d * Math.sin(a), r() < 0.5 ? 1 : -1];
  });
})();

function drawLake(cv, stock, boats, opts = {}) {
  const c = cv.getContext("2d"), W = cv.width, H = cv.height;
  c.clearRect(0, 0, W, H);
  c.fillStyle = "#0e1626"; c.fillRect(0, 0, W, H);
  const dead = opts.collapsed;
  c.beginPath(); c.ellipse(W * 0.5, H * 0.58, W * 0.46, H * 0.36, 0, 0, Math.PI * 2);
  const g = c.createRadialGradient(W * 0.5, H * 0.5, 10, W * 0.5, H * 0.58, W * 0.5);
  g.addColorStop(0, dead ? "#3a3f48" : "#1e5aa8"); g.addColorStop(1, dead ? "#22262d" : "#123a70");
  c.fillStyle = g; c.fill();
  const n = Math.max(0, Math.min(100, Math.round(stock)));
  for (let i = 0; i < n; i++) {
    const [x, y, d] = FISH[i]; const X = x * W, Y = y * H;
    c.fillStyle = "#93c5fd";
    c.beginPath(); c.ellipse(X, Y, 7, 3.5, 0, 0, Math.PI * 2); c.fill();
    c.beginPath(); c.moveTo(X - 6 * d, Y); c.lineTo(X - 11 * d, Y - 4); c.lineTo(X - 11 * d, Y + 4); c.fill();
  }
  // boats along the top shore
  (boats || []).forEach((b, i) => {
    const x0 = 24 + i * (W - 48) / 5;
    c.fillStyle = COLORS[i]; c.font = "bold 13px Inter, sans-serif";
    c.fillText(opts.you && i === 0 ? "You" : `F${i + 1}`, x0, 22);
    for (let k = 0; k < b; k++) {
      const bx = x0 + k * 26, by = 34;
      c.beginPath(); c.moveTo(bx, by); c.lineTo(bx + 22, by); c.lineTo(bx + 17, by + 9); c.lineTo(bx + 5, by + 9); c.closePath(); c.fill();
      c.fillRect(bx + 10, by - 10, 2, 10);
    }
    if (opts.fined && opts.fined[i]) { c.fillStyle = "#ef4444"; c.fillText("fined", x0 + 52, 22); }
  });
  c.fillStyle = "#eef1f6"; c.font = "bold 20px Inter, sans-serif";
  const label = dead ? "Collapsed: the fish are gone" : `${stock.toFixed(1)} tonnes of fish`;
  c.fillText(label, W * 0.5 - c.measureText(label).width / 2, H - 14);
  if (opts.closed) { c.fillStyle = "#f59e0b"; c.font = "bold 16px Inter, sans-serif"; c.fillText("Closed season", W - 140, H - 14); }
  if (opts.season !== undefined) { c.fillStyle = "#9aa5b8"; c.font = "14px Inter, sans-serif"; c.fillText(`Season ${opts.season} of 50`, 14, H - 14); }
}

function axes(c, W, H, pad, ymax, ylabel, xmax, xlabel) {
  c.strokeStyle = "#2a3446"; c.fillStyle = "#9aa5b8"; c.font = "12px Inter, sans-serif"; c.lineWidth = 1;
  for (let k = 0; k <= 4; k++) {
    const y = H - pad.b - (H - pad.t - pad.b) * k / 4;
    c.beginPath(); c.moveTo(pad.l, y); c.lineTo(W - pad.r, y); c.stroke();
    c.fillText(String(Math.round(ymax * k / 4)), 6, y + 4);
  }
  c.fillText(ylabel, pad.l, 13);
  c.fillText(xlabel, W - pad.r - c.measureText(xlabel).width, H - 4);
  return (x, y) => [pad.l + (W - pad.l - pad.r) * x / xmax, H - pad.b - (H - pad.t - pad.b) * Math.min(1, y / ymax)];
}

function line(c, pts, color, width = 2.5, dash = []) {
  c.strokeStyle = color; c.lineWidth = width; c.setLineDash(dash); c.beginPath();
  pts.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y))); c.stroke(); c.setLineDash([]);
}

let curve = [];
function drawCurve() {
  const cv = $("#curve"), c = cv.getContext("2d"), W = cv.width, H = cv.height;
  c.clearRect(0, 0, W, H);
  const pad = { l: 40, r: 12, t: 22, b: 22 };
  const P = axes(c, W, H, pad, 100, "% of practice lakes collapsed (red) · profit ÷ 6 (blue)", EPISODES, "practice lakes");
  line(c, curve.map((p) => P(p.episode, p.collapse_pct)), "#ef4444");
  line(c, curve.map((p) => P(p.episode, p.profit / 6)), "#3b82f6");
}

let history = [];
function drawStock(cv, hist) {
  const c = cv.getContext("2d"), W = cv.width, H = cv.height;
  c.clearRect(0, 0, W, H);
  const pad = { l: 34, r: 12, t: 22, b: 22 };
  const P = axes(c, W, H, pad, 100, "tonnes of fish", 50, "season");
  line(c, [P(0, 10), P(50, 10)], "#ef4444", 1, [4, 4]);
  line(c, [P(0, 50), P(50, 50)], "#22c55e", 1, [4, 4]);
  line(c, hist.map((s, i) => P(i, s)), "#93c5fd", 3);
}

function drawCompare(d) {
  const cv = $("#compare");
  if (window.innerWidth < 760 && cv.width !== 560) { cv.width = 560; cv.height = 320; } // readable on a phone
  const c = cv.getContext("2d"), W = cv.width, H = cv.height;
  c.clearRect(0, 0, W, H);
  const pad = { l: 34, r: 12, t: 22, b: 22 };
  const P = axes(c, W, H, pad, 100, "tonnes of fish", 50, "season");
  line(c, [P(0, 10), P(50, 10)], "#ef4444", 1, [4, 4]);
  line(c, d.oneboat.stock.map((s, i) => P(i, s)), "#737d8f", 2.5);
  line(c, d.greedy.stock.map((s, i) => P(i, s)), "#ef4444", 3);
  line(c, d.learned.stock.map((s, i) => P(i, s)), "#22c55e", 3);
}

function fisherTable(el, d, you = false) {
  const rows = d.earned.map((e, i) => `<tr><td><span class="dot" style="background:${COLORS[i]}"></span>${you && i === 0 ? "You" : "Fisher " + (i + 1)}</td><td>${d.boats[i]}</td><td>${d.catches[i].toFixed(2)}</td><td>${e.toFixed(1)}</td></tr>`);
  el.innerHTML = `<tr><th></th><th>Boats</th><th>Catch (t)</th><th>Money so far</th></tr>${rows.join("")}`;
}

// ---------- the lake tab ----------
function fillParams() {
  const k = $("#kind").value;
  const chosen = RES ? RES.chosen.find((r) => r.kind === k) : null;
  $("#param").innerHTML = PARAMS[k].map(([v, l]) => `<option value="${v}" ${chosen && chosen.param === v ? "selected" : ""}>${l}${chosen && chosen.param === v && k !== "open" ? " (the rule finder's pick)" : ""}</option>`).join("");
  $("#param").disabled = k === "open";
  $("#rule-help").textContent = HELP[k];
}

async function train() {
  if (busy) return;
  busy = true; trained = false; document.body.dataset.trained = "";
  $("#train").disabled = true; $("#fish").disabled = true;
  const kind = $("#kind").value, param = Number($("#param").value);
  const s = J(Commons.start(kind, param, 1, EPISODES));
  $("#you-rule").textContent = s.rule;
  curve = [];
  $("#lake-status").textContent = "";
  let compute = 0;
  for (;;) {
    const t0 = performance.now();
    const r = J(Commons.train(100));
    compute += performance.now() - t0;
    curve.push(r); drawCurve();
    $("#progress").style.width = `${(100 * r.episode) / EPISODES}%`;
    $("#train-out").textContent = `${s.rule}: ${r.episode.toLocaleString()} practice lakes · last 100: ${r.collapse_pct}% collapsed, profit ${r.profit}`;
    if (r.done) break;
    await new Promise((ok) => setTimeout(ok, 30)); // a short pause per 100 lakes, so you can watch the curve grow
  }
  $("#train-out").textContent += ` · Scala.js compute time ${(compute / 1000).toFixed(2)} s`;
  showPolicy();
  trained = true; busy = false; document.body.dataset.trained = "1";
  $("#train").disabled = false; $("#fish").disabled = false;
  compare();
  newYouLake();
}

function showPolicy() {
  const p = J(Commons.policy());
  const head = Array.from({ length: 11 }, (_, s) => `<th>${s === 10 ? "100" : s * 10 + "+"}</th>`).join("");
  const rows = p.map((f, i) => `<tr><td><span class="dot" style="background:${COLORS[i]}"></span>F${i + 1}</td>${f.map((b) => (b < 0 ? `<td class="unseen">·</td>` : `<td class="b${b}">${b}</td>`)).join("")}</tr>`).join("");
  $("#policy").innerHTML = `<table><tr><th>tonnes →</th>${head}</tr>${rows}</table><p class="hint">0 boats: gray · 1: green · 2: amber · 3: red · “·”: never seen in practice.</p>`;
}

async function fishLake() {
  if (busy || !trained) return;
  busy = true; $("#fish").disabled = true; $("#train").disabled = true;
  lakeNo += 1;
  owner = "lake";
  const start = J(Commons.newLake(30000 + lakeNo));
  history = [start.stock];
  drawLake($("#water"), start.stock, [], { season: 0 });
  drawStock($("#stockchart"), history);
  let d;
  do {
    d = J(Commons.season(-1));
    history.push(d.stock);
    drawLake($("#water"), d.collapsed ? 0 : d.stock, d.boats, { season: d.season, collapsed: d.collapsed, closed: d.closed, fined: d.fined });
    drawStock($("#stockchart"), history);
    fisherTable($("#fishers"), d);
    $("#lake-status").textContent = d.collapsed ? `Collapsed in season ${d.season}.` : `Season ${d.season}: caught ${d.catch.toFixed(1)} t`;
    await new Promise((ok) => setTimeout(ok, 140));
  } while (!d.over);
  const total = d.earned.reduce((a, b) => a + b, 0);
  $("#lake-status").textContent = (d.collapsed ? `Collapsed in season ${d.season}. ` : `Still ${d.stock.toFixed(1)} tonnes after 50 seasons. `) + `The five made ${total.toFixed(1)} in all.`;
  document.body.dataset.fished = String(Number(document.body.dataset.fished || 0) + 1);
  busy = false; $("#fish").disabled = false; $("#train").disabled = false;
}

function compare() {
  const d = J(Commons.compare(39999));
  drawCompare(d);
  const say = (x) => (x.collapsed ? `collapsed in season ${x.season}, made ${x.profit}` : `healthy after 50 seasons, made ${x.profit}`);
  $("#compare-out").innerHTML = `<span style="color:#22c55e">Trained AI</span>: ${say(d.learned)} · <span style="color:#ef4444">Myopic</span>: ${say(d.greedy)} · <span style="color:#9aa5b8">One-boat promise</span>: ${say(d.oneboat)}`;
  document.body.dataset.compared = "1";
}

// ---------- you fish ----------
let youLake = 0;
function newYouLake() {
  youLake += 1;
  owner = "you";
  const s = J(Commons.newLake(31000 + youLake));
  drawLake($("#you-water"), s.stock, [], { season: 0, you: true });
  $("#you-status").textContent = `A new lake: ${s.stock.toFixed(1)} tonnes. How many boats?`;
  $("#you-table").innerHTML = ""; $("#you-log").textContent = "";
  document.body.dataset.youSeason = "0";
  document.querySelectorAll("button.boats").forEach((b) => (b.disabled = !trained));
}

function youFish(b) {
  if (!trained || busy) return;
  if (owner !== "you") newYouLake();
  const d = J(Commons.season(b));
  if (d.over && d.season === undefined) return;
  drawLake($("#you-water"), d.collapsed ? 0 : d.stock, d.boats, { season: d.season, collapsed: d.collapsed, closed: d.closed, fined: d.fined, you: true });
  fisherTable($("#you-table"), d, true);
  const others = d.earned.slice(1).reduce((a, x) => a + x, 0) / 4;
  $("#you-status").textContent = d.collapsed ? `The lake collapsed in season ${d.season}.` : `Season ${d.season}: ${d.stock.toFixed(1)} tonnes left`;
  $("#you-log").textContent = `You made ${d.profits[0].toFixed(2)} this season${d.fined[0] ? " (fined!)" : ""}${d.closed ? " (closed season)" : ""}. In all: you ${d.earned[0].toFixed(1)}, the average AI fisher ${others.toFixed(1)}.`;
  document.body.dataset.youSeason = String(d.season);
  if (d.over) {
    $("#you-status").textContent += d.collapsed ? "" : " · 50 seasons done";
    document.querySelectorAll("button.boats").forEach((x) => (x.disabled = true));
  }
}

// ---------- results ----------
function showResults() {
  const cfg = RES.config;
  $("#res-intro").textContent = `Held-out test: ${cfg.test_lakes} lakes never used for training or choosing (seeds ${cfg.test_seeds}). ` +
    `Learned = 3 groups of 5 Q-learning fishers per rule, each trained on ${cfg.episodes.toLocaleString()} practice lakes. Myopic = each fisher sends the boats that pay most this season. Profit = all five fishers over 50 seasons.`;
  const rows = RES.test.map((t) => `<tr class="${t.rule.kind === RES.best.kind ? "best" : ""}"><td>${t.rule.label}</td><td>${t.learned.collapse_pct}%</td><td>${t.learned.mean_profit}</td><td>${t.learned.mean_final_stock}</td><td>${t.greedy.collapse_pct}%</td><td>${t.greedy.mean_profit}</td></tr>`).join("");
  const ob = RES.test_one_boat_promise;
  $("#res-test").innerHTML = `<tr><th>Rule (setting picked on validation)</th><th>AI: collapsed</th><th>AI: profit</th><th>AI: fish left</th><th>Myopic: collapsed</th><th>Myopic: profit</th></tr>${rows}` +
    `<tr><td>Reference: all keep a one-boat promise, no rules</td><td>${ob.collapse_pct}%</td><td>${ob.mean_profit}</td><td>${ob.mean_final_stock}</td><td></td><td></td></tr>`;
  $("#res-best").textContent = `Best on validation: ${RES.best.label}. All numbers come from train/Train.scala; CI re-trains and checks they match.`;
  const vrows = RES.validation.map((v) => `<tr><td>${v.rule.label}</td><td>${v.learned.collapse_pct}%</td><td>${v.learned.mean_profit}</td><td>${v.rule.kind === "fines" ? v.learned.over_limit_pct + "%" : ""}</td><td>${v.greedy.collapse_pct}%</td><td>${v.greedy.mean_profit}</td></tr>`).join("");
  $("#res-val").innerHTML = `<tr><th>Rule</th><th>AI: collapsed</th><th>AI: profit</th><th>Boats over limit</th><th>Myopic: collapsed</th><th>Myopic: profit</th></tr>${vrows}`;
}

// ---------- start ----------
function tabs() {
  document.querySelectorAll("nav button").forEach((b) => b.addEventListener("click", () => {
    document.querySelectorAll("nav button").forEach((x) => x.setAttribute("aria-selected", String(x === b)));
    document.querySelectorAll(".panel").forEach((p) => (p.hidden = p.id !== b.dataset.panel));
  }));
}

async function main() {
  tabs();
  RES = await (await fetch("results.json")).json();
  $("#kind").value = RES.best.kind;
  fillParams();
  $("#kind").addEventListener("change", fillParams);
  $("#train").addEventListener("click", train);
  $("#fish").addEventListener("click", fishLake);
  $("#you-new").addEventListener("click", () => trained && newYouLake());
  document.querySelectorAll("button.boats").forEach((b) => b.addEventListener("click", () => youFish(Number(b.dataset.b))));
  document.querySelectorAll("button.boats").forEach((b) => (b.disabled = true));
  showResults();
  drawCurve(); drawStock($("#stockchart"), []); drawLake($("#water"), 0, [], {});
  drawLake($("#you-water"), 0, [], {});
  const fp = Commons.fingerprint();
  $("#status").textContent = `${Commons.version()} · in your browser · fingerprint ${fp === RES.fingerprint ? "matches the JVM ✓" : "differs ✗"}`;
  document.body.dataset.ready = "1";
  document.body.dataset.parity = fp === RES.fingerprint ? "1" : "0";
  if ("serviceWorker" in navigator && location.protocol !== "file:") navigator.serviceWorker.register("sw.js").catch(() => {});
}

main().catch((e) => { $("#status").textContent = "Could not start: " + e; console.error(e); });
