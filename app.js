// The page only draws: the street graph, Dijkstra, the A* searches and the learned heuristic are C++, compiled to
// WebAssembly by Emscripten (route.js + route.wasm). Each search answer comes back as JSON text.
import createRoute from "./route.js";

const $ = (s) => document.querySelector(s);
const METHODS = [
  { name: "Dijkstra", color: "#ef4444" },
  { name: "A* straight line", color: "#f59e0b" },
  { name: "A* learned", color: "#22c55e" },
  { name: "A* landmarks (ALT)", color: "#93c5fd" },
];
const PLACES = [
  ["Wrigley Field", 41.9484, -87.6553],
  ["Midway Airport", 41.7868, -87.7522],
  ["The Loop (Willis Tower)", 41.8789, -87.6359],
  ["Navy Pier", 41.8917, -87.6086],
  ["O'Hare Airport", 41.9786, -87.9048],
  ["University of Chicago (Hyde Park)", 41.7886, -87.5987],
  ["Lincoln Park Zoo", 41.9211, -87.634],
  ["Garfield Park Conservatory", 41.8863, -87.7173],
  ["Guaranteed Rate Field (Sox)", 41.8299, -87.6338],
  ["Loyola University (Rogers Park)", 41.9995, -87.6578],
  ["Pullman National Monument", 41.6929, -87.6086],
  ["Humboldt Park", 41.9056, -87.7016],
];
const W = 420, H = 560;

let M, RES, G, api;
let start = -1, end = -1, nextTap = "start";
let view = null;
let anim = 0;
let raced = 0;

// ---------- the graph, for drawing (the C++ has its own copy) ----------
function parseGraph(buf) {
  const dv = new DataView(buf.buffer);
  const n = dv.getUint32(4, true), m = dv.getUint32(8, true);
  const lat0 = dv.getFloat64(16, true), lon0 = dv.getFloat64(24, true);
  let o = 32;
  const x = new Float32Array(buf.buffer.slice(o, o + 4 * n)); o += 4 * n;
  const y = new Float32Array(buf.buffer.slice(o, o + 4 * n)); o += 4 * n;
  const off = new Uint32Array(buf.buffer.slice(o, o + 4 * (n + 1))); o += 4 * (n + 1);
  const to = new Uint32Array(buf.buffer.slice(o, o + 4 * m)); o += 4 * m;
  o += 4 * m; // lengths
  const cls = new Uint8Array(buf.buffer.slice(o, o + m));
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (let i = 0; i < n; i++) {
    x0 = Math.min(x0, x[i]); x1 = Math.max(x1, x[i]); y0 = Math.min(y0, y[i]); y1 = Math.max(y1, y[i]);
  }
  return { n, m, lat0, lon0, x, y, off, to, cls, box: [x0, y0, x1, y1] };
}

function project(lat, lon) {
  const k = (Math.PI / 180) * 6371008.8;
  return [(lon - G.lon0) * k * Math.cos((G.lat0 * Math.PI) / 180), (lat - G.lat0) * k];
}

// ---------- views and drawing ----------
function fitView(x0, y0, x1, y1, pad = 0.06) {
  const w = x1 - x0, h = y1 - y0;
  x0 -= w * pad; x1 += w * pad; y0 -= h * pad; y1 += h * pad;
  const s = Math.min(W / (x1 - x0), H / (y1 - y0));
  const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
  return { s, cx, cy, key: `${x0.toFixed(0)},${y0.toFixed(0)},${x1.toFixed(0)},${y1.toFixed(0)}` };
}
const px = (v, i) => [W / 2 + (G.x[i] - v.cx) * v.s, H / 2 - (G.y[i] - v.cy) * v.s];

const STYLE = [ // by class index: expressway, arterial, collector, local, court, lower level, ramp, other
  ["#5b4a2a", 2.2], ["#3a4560", 1.2], ["#323c52", 1.0], ["#242d40", 0.6], ["#242d40", 0.6], ["#3a4560", 1.0], ["#5b4a2a", 1.4], ["#242d40", 0.6],
];
const ORDER = [3, 4, 7, 2, 5, 1, 6, 0];
let baseCache = { key: "", canvas: null };

function baseMap(v) {
  if (baseCache.key === v.key) return baseCache.canvas;
  const cv = document.createElement("canvas");
  cv.width = W * 2; cv.height = H * 2;
  const c = cv.getContext("2d");
  c.scale(2, 2);
  c.fillStyle = "#0e1626"; c.fillRect(0, 0, W, H);
  const paths = ORDER.map(() => new Path2D());
  const at = Object.fromEntries(ORDER.map((k, i) => [k, i]));
  const scale = Math.max(0.6, Math.min(2.2, v.s / 0.012));
  for (let u = 0; u < G.n; u++) {
    const [ax, ay] = px(v, u);
    for (let e = G.off[u]; e < G.off[u + 1]; e++) {
      const t = G.to[e];
      const [bx, by] = px(v, t);
      if ((ax < -5 && bx < -5) || (ax > W + 5 && bx > W + 5) || (ay < -5 && by < -5) || (ay > H + 5 && by > H + 5)) continue;
      const p = paths[at[G.cls[e]]];
      p.moveTo(ax, ay); p.lineTo(bx, by);
    }
  }
  ORDER.forEach((k, i) => {
    c.strokeStyle = STYLE[k][0]; c.lineWidth = STYLE[k][1] * Math.sqrt(scale); c.stroke(paths[i]);
  });
  baseCache = { key: v.key, canvas: cv };
  return cv;
}

function marker(c, v, node, color, label) {
  if (node < 0) return;
  const [x, y] = px(v, node);
  c.beginPath(); c.arc(x, y, 7, 0, Math.PI * 2);
  c.fillStyle = color; c.fill(); c.lineWidth = 2; c.strokeStyle = "#0b1220"; c.stroke();
  c.font = "bold 12px Inter, system-ui, sans-serif"; c.fillStyle = "#eef1f6";
  c.fillText(label, x + 10, y - 8);
}

function drawPath(c, v, path, color) {
  if (!path || path.length < 2) return;
  c.lineJoin = "round"; c.lineCap = "round";
  const line = () => { c.beginPath(); path.forEach((n, i) => { const [x, y] = px(v, n); i ? c.lineTo(x, y) : c.moveTo(x, y); }); };
  line(); c.strokeStyle = "#0b1220"; c.lineWidth = 6; c.stroke();
  line(); c.strokeStyle = color; c.lineWidth = 3.2; c.stroke();
}

function drawFrame(cv, v, visited, upto, color, path) {
  const c = cv.getContext("2d");
  c.setTransform(2, 0, 0, 2, 0, 0);
  c.drawImage(baseMap(v), 0, 0, W, H);
  if (visited) {
    c.fillStyle = color + "88";
    const r = Math.max(1.2, Math.min(3, v.s * 60));
    for (let i = 0; i < upto; i++) {
      const [x, y] = px(v, visited[i]);
      c.fillRect(x - r / 2, y - r / 2, r, r);
    }
  }
  if (path) drawPath(c, v, path, "#ffffff");
  marker(c, v, start, "#22c55e", "start");
  marker(c, v, end, "#ef4444", "end");
}

// ---------- the four maps ----------
const maps = METHODS.map((m, i) => {
  const box = document.createElement("div");
  box.className = "map";
  box.innerHTML = `<div class="lab"><b style="color:${m.color}">${m.name}</b><span class="count" id="count${i}">ready</span></div>`;
  const cv = document.createElement("canvas");
  cv.width = W * 2; cv.height = H * 2;
  cv.setAttribute("aria-label", `${m.name} map`);
  box.appendChild(cv);
  $("#maps").appendChild(box);
  cv.addEventListener("click", (ev) => tap(cv, ev));
  return { box, cv };
});

function cityView() { const [x0, y0, x1, y1] = G.box; return fitView(x0, y0, x1, y1, 0.02); }

function drawAll(results = null, upto = null) {
  maps.forEach((mp, i) => {
    const r = results && results[i];
    drawFrame(mp.cv, view, r ? r.visited : null, r ? (upto ? upto[i] : r.visited.length) : 0, METHODS[i].color,
      r && (!upto || upto[i] >= r.visited.length) ? r.path : null);
  });
}

function tap(cv, ev) {
  if (!api) return;
  const rect = cv.getBoundingClientRect();
  const sx = ((ev.clientX - rect.left) / rect.width) * W, sy = ((ev.clientY - rect.top) / rect.height) * H;
  const wx = view.cx + (sx - W / 2) / view.s, wy = view.cy - (sy - H / 2) / view.s;
  const node = api.nearest(wx, wy);
  if (nextTap === "start") {
    start = node; end = -1; nextTap = "end";
    $("#from").value = ""; $("#to").value = "";
    cancelAnimationFrame(anim);
    METHODS.forEach((_, i) => { $(`#count${i}`).textContent = "tap the destination"; maps[i].box.classList.remove("done"); });
    drawAll();
  } else {
    end = node; nextTap = "start";
    $("#to").value = "";
    race();
  }
}

// ---------- the race ----------
const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}`;
const fmt = (n) => Math.round(n).toLocaleString("en-US");

function race() {
  if (start < 0 || end < 0 || start === end) return;
  cancelAnimationFrame(anim);
  const results = METHODS.map((_, i) => api.route(i, start, end, 1));
  // timing without recording the visited list; the best of 3 runs
  const ms = METHODS.map((_, i) => {
    let best = Infinity;
    for (let k = 0; k < 3; k++) { const t0 = performance.now(); api.route(i, start, end, 0); best = Math.min(best, performance.now() - t0); }
    return best;
  });
  // zoom to what Dijkstra explored (the biggest area), and keep both ends in view
  const d = results[0].visited.concat([start, end]);
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const n of d) { x0 = Math.min(x0, G.x[n]); x1 = Math.max(x1, G.x[n]); y0 = Math.min(y0, G.y[n]); y1 = Math.max(y1, G.y[n]); }
  const minSpan = 2500;
  if (x1 - x0 < minSpan) { const c = (x0 + x1) / 2; x0 = c - minSpan / 2; x1 = c + minSpan / 2; }
  if (y1 - y0 < minSpan) { const c = (y0 + y1) / 2; y0 = c - minSpan / 2; y1 = c + minSpan / 2; }
  view = fitView(x0, y0, x1, y1);
  const most = Math.max(...results.map((r) => r.visited.length));
  const rate = Math.max(1, Math.ceil(most / 150)); // Dijkstra takes about 150 frames; the rest finish sooner
  let frame = 0;
  maps.forEach((mp) => mp.box.classList.remove("done"));
  const step = () => {
    frame++;
    const upto = results.map((r) => Math.min(r.visited.length, frame * rate));
    drawAll(results, upto);
    upto.forEach((u, i) => {
      const done = u >= results[i].visited.length;
      $(`#count${i}`).textContent = done ? `${fmt(results[i].expanded)} nodes · ${mmss(results[i].cost)}` : `${fmt(u)} nodes…`;
      maps[i].box.classList.toggle("done", done);
    });
    if (upto.some((u, i) => u < results[i].visited.length)) anim = requestAnimationFrame(step);
    else { raced++; document.body.dataset.raced = String(raced); }
  };
  anim = requestAnimationFrame(step);
  showStats(results, ms);
}

function showStats(results, ms) {
  const best = results[0].cost;
  const rows = results.map((r, i) => {
    const extra = ((r.cost - best) / best) * 100;
    return `<tr><td><span class="dot" style="background:${METHODS[i].color}"></span>${METHODS[i].name}</td>` +
      `<td>${fmt(r.expanded)}</td><td>${((r.expanded / results[0].expanded) * 100).toFixed(1)}%</td>` +
      `<td>${ms[i].toFixed(2)}</td><td>${mmss(r.cost)}</td><td>${(r.metres / 1000).toFixed(1)}</td>` +
      `<td class="${extra > 1e-6 ? "worse" : ""}">${extra > 1e-6 ? "+" + extra.toFixed(1) + "%" : "fastest"}</td></tr>`;
  });
  $("#stats").innerHTML = "<tr><th>Method</th><th>Nodes explored</th><th>vs Dijkstra</th><th>ms in your browser</th>" +
    "<th>Drive time</th><th>km</th><th>Route</th></tr>" + rows.join("");
  const g = api.estimates(start, end);
  $("#guess").innerHTML = `Guesses of the time left, from the start: true <b>${mmss(best)}</b> · straight line ` +
    `<b>${mmss(g.line)}</b> · learned <b>${mmss(g.learned)}</b> · landmarks <b>${mmss(g.landmarks)}</b>. ` +
    `The closer a guess is without going over, the less A* has to explore.`;
  const items = results[0].streets.filter((s) => s.m >= 100);
  $("#dirs").innerHTML = items.map((s) =>
    `<li>${s.name} <span class="m">${(s.m / 1000).toFixed(1)} km · ${mmss(s.s)} · ${s.class}</span></li>`).join("") ||
    "<li>Just around the corner.</li>";
}

// ---------- results tab ----------
function showResults() {
  const T = RES.test, D = T["Dijkstra"];
  $("#res-intro").textContent = `Trips between random intersections; their destinations were never used for training ` +
    `(${RES.split.train_samples.toLocaleString()} exact travel times to ${RES.split.train_goals} goals) or for choosing ` +
    `the settings (${RES.split.validation_trips} validation trips). Run once. Times in ms are from a native run and vary by machine.`;
  $("#res-test").innerHTML = "<tr><th>Method</th><th>Nodes explored</th><th>vs Dijkstra</th><th>Fastest route found</th><th>Mean extra time</th><th>Worst</th></tr>" +
    METHODS.map((m) => {
      const s = T[m.name];
      return `<tr class="${m.name === "A* learned" ? "best" : ""}"><td><span class="dot" style="background:${m.color}"></span>${m.name}</td>` +
        `<td>${fmt(s.mean_expanded)}</td><td>${((s.mean_expanded / D.mean_expanded) * 100).toFixed(1)}%</td>` +
        `<td>${s.optimal_pct.toFixed(1)}%</td><td>${s.mean_extra_pct.toFixed(2)}%</td><td>${s.max_extra_pct.toFixed(1)}%</td></tr>`;
    }).join("");
  const L = T["A* learned"], S = T["A* straight line"], A = T["A* landmarks (ALT)"];
  $("#res-note").textContent = `The learned guess looks at ${((L.mean_expanded / S.mean_expanded) * 100).toFixed(0)}% of what ` +
    `straight-line A* looks at, and pays for it: ${(100 - L.optimal_pct).toFixed(1)}% of its routes are slower than the fastest, by ` +
    `${L.mean_extra_pct.toFixed(2)}% on average. Landmarks look at even less (${((A.mean_expanded / D.mean_expanded) * 100).toFixed(1)}% of Dijkstra) and are always exact, ` +
    `at the cost of ${RES.landmarks.memory_mb} MB of stored travel times.`;
  $("#res-len").innerHTML = "<tr><th>Trip</th><th>n</th>" + METHODS.map((m) => `<th>${m.name.replace(" (ALT)", "")}</th>`).join("") + "</tr>" +
    RES.test_by_length.map((b) => `<tr><td>${b.bin}</td><td>${b.trips}</td>` +
      METHODS.map((m) => `<td>${fmt(b[m.name].mean_expanded)}${m.name === "A* learned" ? ` <span class="hint">+${b[m.name].mean_extra_pct.toFixed(2)}%</span>` : ""}</td>`).join("") + "</tr>").join("");
  const F = RES.heldout_fit;
  $("#res-fit").innerHTML = "<tr><th>Guess of the time left</th><th>Mean error</th><th>Too high</th></tr>" +
    `<tr><td>Straight line at expressway speed</td><td>${F.straight_line_mae_s.toFixed(0)} s</td><td>${F.straight_line_too_high_pct.toFixed(1)}%</td></tr>` +
    `<tr><td>Learned (least squares)</td><td>${F.learned_mae_s.toFixed(0)} s</td><td>${F.learned_too_high_pct.toFixed(1)}%</td></tr>` +
    `<tr class="best"><td>Learned × ${RES.model.lambda.toFixed(2)} (what A* uses)</td><td>${F.learned_scaled_mae_s.toFixed(0)} s</td><td>${F.learned_scaled_too_high_pct.toFixed(1)}%</td></tr>`;
  $("#res-fit-note").textContent = `On ${RES.split.label_test_samples.toLocaleString()} held-out (place, destination) pairs; ` +
    `the true time left averages ${F.mean_time_s.toFixed(0)} s. Chosen features: ${RES.model.features}.`;
  $("#res-val").innerHTML = "<tr><th>Features</th><th>Safety factor</th><th>Nodes explored</th><th>Mean extra time</th><th>Fastest route found</th></tr>" +
    RES.validation.map((v) => `<tr class="${v.picked ? "best" : ""}"><td>${RES.fits[v.set].features}</td><td>${v.lambda.toFixed(2)}</td>` +
      `<td>${fmt(v.stats.mean_expanded)}</td><td>${v.stats.mean_extra_pct.toFixed(2)}%</td><td>${v.stats.optimal_pct.toFixed(1)}%</td></tr>`).join("");
  $("#res-graph").textContent = `${RES.graph.intersections.toLocaleString()} intersections and ${RES.graph.edges.toLocaleString()} one-way street edges ` +
    `(the largest part of the drivable network where every place reaches every other), ${RES.graph.street_names.toLocaleString()} street names.`;
  $("#res-speeds").textContent = Object.entries(RES.graph.speeds_kmh).map(([k, v]) => `${k} ${v} km/h`).join(", ");
}

function tabs() {
  document.querySelectorAll("nav button").forEach((b) => b.addEventListener("click", () => {
    document.querySelectorAll("nav button").forEach((x) => x.setAttribute("aria-selected", String(x === b)));
    document.querySelectorAll(".panel").forEach((p) => { p.hidden = p.id !== b.dataset.panel; });
  }));
}

// ---------- start ----------
async function main() {
  tabs();
  const [mod, graphBuf, res] = await Promise.all([
    createRoute(),
    fetch("graph.bin").then((r) => r.arrayBuffer()),
    fetch("results.json").then((r) => r.json()),
  ]);
  M = mod; RES = res;
  const bytes = new Uint8Array(graphBuf);
  G = parseGraph(bytes);
  const t0 = performance.now();
  const ptr = M._rp_alloc(bytes.length);
  M.HEAPU8.set(bytes, ptr);
  const n = M._rp_load(ptr, bytes.length);
  const w = RES.model.weights.concat([0, 0, 0, 0]);
  M._rp_set_model(RES.model.set, RES.model.lambda, w[0], w[1], w[2], w[3]);
  M._rp_prepare_landmarks(RES.landmarks.count);
  const loadMs = performance.now() - t0;
  const str = (p) => M.UTF8ToString(p);
  api = {
    route: (m, s, t, rec) => JSON.parse(str(M._rp_route(m, s, t, rec))),
    nearest: (x, y) => M._rp_nearest(x, y),
    estimates: (u, t) => JSON.parse(str(M._rp_estimates(u, t))),
  };
  const fp = str(M._rp_fingerprint());
  const same = fp === RES.fingerprint;
  document.body.dataset.parity = same ? "1" : "0";
  $("#status").textContent = `C++ running as WebAssembly: ${n.toLocaleString()} Chicago intersections loaded and 8 landmarks prepared in ` +
    `${(loadMs / 1000).toFixed(1)} s · ${same ? "same answers as the native build ✓" : "answers differ from the native build ✗ (" + fp + ")"}`;
  for (const id of ["#from", "#to"]) {
    $(id).innerHTML = `<option value="">(tapped on the map)</option>` + PLACES.map((p, i) => `<option value="${i}">${p[0]}</option>`).join("");
  }
  $("#from").value = "0"; $("#to").value = "1";
  const place = (i) => { const [x, y] = project(PLACES[i][1], PLACES[i][2]); return api.nearest(x, y); };
  const fromSelects = () => {
    if ($("#from").value !== "") start = place(+$("#from").value);
    if ($("#to").value !== "") end = place(+$("#to").value);
  };
  $("#from").addEventListener("change", () => { fromSelects(); race(); });
  $("#to").addEventListener("change", () => { fromSelects(); race(); });
  $("#go").addEventListener("click", () => { fromSelects(); race(); });
  $("#swap").addEventListener("click", () => {
    const a = $("#from").value; $("#from").value = $("#to").value; $("#to").value = a;
    [start, end] = [end, start]; race();
  });
  let seed = 7;
  $("#random").addEventListener("click", () => {
    const r = () => { seed = (seed * 16807) % 2147483647; return seed % G.n; };
    start = r(); end = r(); $("#from").value = ""; $("#to").value = ""; race();
  });
  ["#go", "#swap", "#random"].forEach((s) => { $(s).disabled = false; });
  view = cityView();
  fromSelects();
  drawAll();
  showResults();
  document.body.dataset.ready = "1";
  race();
}

main().catch((e) => {
  $("#status").textContent = "Could not start: " + e;
  console.error(e);
});

if ("serviceWorker" in navigator && location.protocol !== "file:") navigator.serviceWorker.register("sw.js").catch(() => {});
