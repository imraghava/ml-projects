// 2026 Year in Review: the web front end.
// The numbers are SQL (sql/dashboard.sql) run by DuckDB-WASM; the clusters and recommendations are Python
// (src/review) run by Pyodide. This file starts both engines and draws what they return.

import * as duckdb from "./duckdb/duckdb.mjs";

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const fmt = (x) => (typeof x === "number" ? x.toLocaleString("en-US") : esc(x));
const pct = (x, d = 1) => (100 * x).toFixed(d) + "%";
const FAM = { text: "#3b82f6", agents: "#f59e0b", tabular: "#22c55e", search: "#93c5fd", vision: "#ef4444" };
const FAM_NAME = { text: "Language and text", agents: "Games, agents and RL", tabular: "Prediction from tables",
  search: "Maps, time and search", vision: "Images" };
const famChip = (f) => `<span class="fam" style="--c:${FAM[f]}">${esc(FAM_NAME[f] || f)}</span>`;
const params = new URLSearchParams(location.search);

let conn = null, py = null, api = null, QUERIES = {}, PROJECTS = [], RESULTS = null;
const liked = new Set();

// ---------- tabs ----------
function showTab(name) {
  document.querySelectorAll("nav button").forEach((b) => b.setAttribute("aria-selected", b.dataset.panel === name));
  document.querySelectorAll(".panel").forEach((p) => (p.hidden = p.id !== name));
}
document.querySelectorAll("nav button").forEach((b) => b.addEventListener("click", () => showTab(b.dataset.panel)));

// ---------- SQL (DuckDB-WASM) ----------
function parseSql(text) {
  const out = {};
  for (const block of text.split(/^-- name: /m).slice(1)) {
    const nl = block.indexOf("\n");
    out[block.slice(0, nl).trim()] = block.slice(nl + 1).trim().replace(/;$/, "");
  }
  return out;
}

async function query(sql) {
  const res = await conn.query(sql);
  const cols = res.schema.fields.map((f) => f.name);
  const rows = res.toArray().map((r) => {
    const o = r.toJSON();
    for (const k of cols) if (typeof o[k] === "bigint") o[k] = Number(o[k]);
    return o;
  });
  return { cols, rows };
}

async function startSql() {
  const base = new URL("duckdb/", location.href).href;
  const worker = new Worker(base + "duckdb-browser-eh.worker.js");
  const db = new duckdb.AsyncDuckDB(new duckdb.VoidLogger(), worker);
  await db.instantiate(base + "duckdb-eh.wasm");
  for (const t of ["projects", "loc", "commits", "planned"]) {
    await db.registerFileText(`${t}.csv`, await (await fetch(`tables/${t}.csv`)).text());
  }
  conn = await db.connect();
  const setup = await (await fetch("tables/setup.sql")).text();
  for (const stmt of setup.split(";").map((s) => s.trim()).filter(Boolean)) await conn.query(stmt);
  QUERIES = parseSql(await (await fetch("sql/dashboard.sql")).text());
  document.querySelectorAll("pre[data-sql]").forEach((p) => (p.textContent = QUERIES[p.dataset.sql] + ";"));
  const v = (await query("SELECT version() AS v")).rows[0].v;
  $("#st-sql").textContent = `SQL: DuckDB ${v} ✓`;
  await drawDashboard();
  setupPlayground();
  document.body.dataset.sql = "1";
}

function table(el, { cols, rows }, render = {}) {
  el.innerHTML = `<tr>${cols.map((c) => `<th>${esc(c.replaceAll("_", " "))}</th>`).join("")}</tr>` +
    rows.map((r) => `<tr>${cols.map((c) => `<td>${render[c] ? render[c](r[c], r) : fmt(r[c])}</td>`).join("")}</tr>`).join("");
}

function bars(el, rows, label, value, color = () => "#3b82f6", suffix = () => "") {
  const max = Math.max(...rows.map((r) => r[value]));
  el.innerHTML = rows.map((r) => `<div class="bar"><span class="bl">${esc(r[label])}</span>
    <span class="bt"><i style="width:${(100 * r[value]) / max}%;background:${color(r)}"></i></span>
    <span class="bv">${fmt(r[value])}${suffix(r)}</span></div>`).join("");
}

async function drawDashboard() {
  const k = (await query(QUERIES.kpis)).rows[0];
  const cards = [[k.projects, "projects built"], [k.languages, "programming languages"], [k.lines, "lines of code"],
    [k.commits, "commits"], [k.live_apps, "live apps"], [k.in_browser, "run in the browser, no server"],
    [k.planned, "ideas planned next"]];
  $("#kpis").innerHTML = cards.map(([n, l]) => `<div class="kpi"><b>${fmt(n)}</b><span>${l}</span></div>`).join("");
  document.body.dataset.kpiProjects = k.projects;

  const lines = await query(QUERIES.lines_by_language);
  bars($("#q-lines"), lines.rows, "language", "lines", () => "#3b82f6", (r) => ` <small>${r.share_pct}%</small>`);
  const days = (await query(QUERIES.commits_per_day)).rows;
  const max = Math.max(...days.map((d) => d.commits));
  $("#q-days").innerHTML = days.map((d) => `<div class="col" title="${d.day}: ${d.commits} commits">
    <i style="height:${(100 * d.commits) / max}%"></i><span>${d.day.slice(8)}</span></div>`).join("");
  table($("#q-langs"), await query(QUERIES.by_language));
  table($("#q-fam"), await query(QUERIES.families), { family: (f) => famChip(f) });
  bars($("#q-runs"), (await query(QUERIES.where_it_runs)).rows, "runs", "projects", () => "#22c55e");

  PROJECTS = (await query("SELECT p.*, (SELECT sum(lines)::BIGINT FROM loc l WHERE l.num = p.num) AS lines FROM projects p ORDER BY num")).rows;
  $("#projects").innerHTML = PROJECTS.map((p) => `<div class="proj">
    <div class="ph"><b>${String(p.num).padStart(2, "0")} · ${esc(p.title)}</b>${famChip(p.family)}</div>
    <div class="pm">${esc(p.language)} · ${esc(p.runs_in)} · ${fmt(p.lines)} lines${p.live ? ` · <a href="${esc(p.live)}" target="_blank" rel="noopener">live app</a>` : ""}</div>
    <div class="pd">${esc(p.headline.length > 230 ? p.headline.slice(0, 227) + "…" : p.headline)}</div></div>`).join("");
}

const EXAMPLES = {
  "Busiest days": "SELECT day, count(DISTINCT sha) AS commits\nFROM commits\nGROUP BY day\nORDER BY commits DESC\nLIMIT 5",
  "Biggest projects": null,
  "Tests per language": "SELECT language, sum(test_files) AS test_files, count(*) AS projects\nFROM projects\nGROUP BY language\nORDER BY test_files DESC",
  "Next month's languages": "SELECT language, count(*) AS ideas\nFROM planned\nGROUP BY language\nORDER BY ideas DESC",
};

function setupPlayground() {
  EXAMPLES["Biggest projects"] = QUERIES.biggest;
  $("#examples").innerHTML = Object.keys(EXAMPLES).map((n) => `<button class="chip" data-ex="${esc(n)}">${esc(n)}</button>`).join("");
  document.querySelectorAll("[data-ex]").forEach((b) => b.addEventListener("click", () => {
    $("#sql-text").value = EXAMPLES[b.dataset.ex];
    runSql();
  }));
  $("#sql-text").value = EXAMPLES["Busiest days"];
  $("#sql-go").disabled = false;
  $("#sql-go").addEventListener("click", runSql);
  runSql();
}

async function runSql() {
  const t0 = performance.now();
  try {
    const r = await query($("#sql-text").value);
    table($("#sql-out"), { cols: r.cols, rows: r.rows.slice(0, 200) });
    $("#sql-msg").textContent = `${r.rows.length} rows in ${(performance.now() - t0).toFixed(0)} ms`;
    document.body.dataset.sqlRuns = Number(document.body.dataset.sqlRuns || 0) + 1;
  } catch (e) {
    $("#sql-out").innerHTML = "";
    $("#sql-msg").textContent = "Error: " + e.message;
  }
}

// ---------- Python (Pyodide) ----------
async function startPython() {
  const local = "./pyodide/";
  let loadPyodide;
  try {
    ({ loadPyodide } = await import(local + "pyodide.mjs"));
    py = await loadPyodide({ indexURL: local });
  } catch (err) {
    console.warn("Local Pyodide failed, using the CDN", err);
    const cdn = "https://cdn.jsdelivr.net/npm/pyodide@314.0.8/";
    ({ loadPyodide } = await import(cdn + "pyodide.mjs"));
    py = await loadPyodide({ indexURL: cdn });
  }
  const files = await (await fetch("py/files.json")).json();
  py.FS.mkdirTree("/home/pyodide/review");
  py.FS.mkdirTree("/home/pyodide/data");
  for (const f of files.code) py.FS.writeFile("/home/pyodide/review/" + f, await (await fetch("py/review/" + f)).text());
  for (const f of files.data) py.FS.writeFile("/home/pyodide/data/" + f, await (await fetch("py/data/" + f)).text());
  py.runPython("import sys; sys.path.insert(0, '/home/pyodide')");
  api = py.pyimport("review.api");
  const info = JSON.parse(api.init("/home/pyodide/data"));
  $("#st-py").textContent = `Python: Pyodide ${py.version} ✓ (${info.vocabulary.toLocaleString()} words learned)`;
  drawClusters(3);
  drawLikes();
  drawRecs();
  $("#idea-go").disabled = false;
  checkIdea();
  document.body.dataset.py = "1";
}

const titleOf = (n) => (PROJECTS.find((p) => p.num === n) || { title: "#" + n }).title;

function drawClusters(k) {
  $("#k-val").textContent = k;
  const t0 = performance.now();
  const cl = JSON.parse(api.clusters(k));
  const sil = RESULTS ? RESULTS.clustering.silhouette[String(k)] : null;
  $("#cl-list").innerHTML = cl.map((c) => `<div class="card cl">
    <h2>Group ${c.cluster + 1} <small>${c.members.length} projects</small></h2>
    <p class="terms">${c.terms.map((t) => `<span>${esc(t)}</span>`).join("")}</p>
    <div class="chips">${c.members.map((m) => `<button class="chip pj" data-num="${m}" style="--c:${FAM[projFam(m)]}">${String(m).padStart(2, "0")} ${esc(titleOf(m))}</button>`).join("")}</div>
    <p class="hint">${Object.entries(c.families).map(([f, n]) => `${n} ${FAM_NAME[f].toLowerCase()}`).join(" · ")}</p></div>`).join("") +
    `<p class="hint full">k = ${k}${sil != null ? `, silhouette ${sil.toFixed(3)}` : ""} · worked out in ${(performance.now() - t0).toFixed(0)} ms in Python. The colour of each project is its hand-written family label, shown only to compare.</p>`;
  document.querySelectorAll(".pj").forEach((b) => b.addEventListener("click", () => showSimilar(Number(b.dataset.num))));
  document.body.dataset.k = k;
}

const projFam = (n) => (PROJECTS.find((p) => p.num === n) || { family: "text" }).family;

function showSimilar(num) {
  const s = JSON.parse(api.similar(num));
  $("#sim-title").textContent = `Closest to ${String(num).padStart(2, "0")} · ${titleOf(num)}`;
  $("#sim").innerHTML = `<table><tr><th>Project</th><th>Language</th><th>Family</th><th>Similarity</th></tr>${s.map((r) =>
    `<tr><td>${String(r.num).padStart(2, "0")} · ${esc(r.title)}</td><td>${esc(r.language)}</td><td>${famChip(projFam(r.num))}</td><td>${r.sim.toFixed(3)}</td></tr>`).join("")}</table>`;
}

$("#k").addEventListener("input", (e) => { if (api) drawClusters(Number(e.target.value)); });

function drawLikes() {
  $("#likes").innerHTML = PROJECTS.map((p) => `<button class="chip like${liked.has(p.num) ? " on" : ""}" data-num="${p.num}">${String(p.num).padStart(2, "0")} ${esc(p.title)}</button>`).join("");
  document.querySelectorAll(".like").forEach((b) => b.addEventListener("click", () => {
    const n = Number(b.dataset.num);
    liked.has(n) ? liked.delete(n) : liked.add(n);
    b.classList.toggle("on");
    drawRecs();
  }));
}

function drawRecs() {
  const rows = JSON.parse(api.recommend(JSON.stringify([...liked]), 0));
  const head = liked.size ? "Like what you picked" : "Novelty (gap)";
  $("#rec").innerHTML = `<tr><th>#</th><th>Idea</th><th>Language</th><th>Model's family</th><th>Closest built</th><th>${head}</th></tr>` +
    rows.map((r, i) => `<tr${i < 5 ? ' class="best"' : ""}><td>${i + 1}</td><td><b>${esc(r.title.split(":")[0])}</b><br><small>${esc(r.ai_part)}</small></td>
      <td>${esc(r.language)}</td><td>${famChip(r.family_model)}</td><td>${String(r.nearest).padStart(2, "0")} · ${esc(titleOf(r.nearest))}</td>
      <td>${r.score.toFixed(3)}</td></tr>`).join("");
  document.body.dataset.recs = rows.length;
}

function checkIdea() {
  const text = $("#idea").value.trim();
  if (!text) return;
  const r = JSON.parse(api.classify(text));
  const ranked = Object.entries(r.sims).sort((a, b) => b[1] - a[1]);
  $("#idea-out").innerHTML = `<p>Family: ${famChip(r.family)} · closest built project: <b>${String(r.nearest.num).padStart(2, "0")} · ${esc(r.nearest.title)}</b> (similarity ${r.nearest.sim.toFixed(3)}) · novelty <b>${r.novelty.toFixed(3)}</b></p>
    <div class="bars">${ranked.map(([f, s]) => `<div class="bar"><span class="bl">${esc(FAM_NAME[f])}</span><span class="bt"><i style="width:${Math.max(0, s) * 100 / Math.max(ranked[0][1], 1e-9)}%;background:${FAM[f]}"></i></span><span class="bv">${s.toFixed(3)}</span></div>`).join("")}</div>
    <p class="hint">Words it knew: ${r.known_words.length ? r.known_words.map(esc).join(", ") : "none (so it can only guess)"}</p>`;
  document.body.dataset.idea = r.family;
}
$("#idea-go").addEventListener("click", checkIdea);
$("#idea").addEventListener("keydown", (e) => { if (e.key === "Enter" && api) checkIdea(); });

// ---------- results ----------
async function drawResults() {
  RESULTS = await (await fetch("results.json")).json();
  const t = RESULTS.test, c = RESULTS.clustering, nb = RESULTS.neighbours;
  $("#res").innerHTML = `
    <h3>Held-out test: name the family of ${t.ideas} planned ideas the model never saw</h3>
    <table id="res-test"><tr><th>Method</th><th>Right</th></tr>
      <tr class="best"><td>Nearest family centre (TF-IDF, this model)</td><td>${pct(t.model_accuracy)}</td></tr>
      <tr><td>Project that shares the most words (no weighting)</td><td>${pct(t.overlap_accuracy)}</td></tr>
      <tr><td>Always say the biggest family</td><td>${pct(t.majority_accuracy)}</td></tr></table>
    <p class="hint">${t.ideas - t.ideas_in_seen_families} ideas are about images, a family with no built project, so the model can't name it: they count as wrong. On the other ${t.ideas_in_seen_families}: ${pct(t.model_accuracy_seen)}. The labels are a hand-written judgement, written before the model existed.</p>
    <h3>Groups (k-means, labels never used)</h3>
    <table id="res-cl"><tr><th>Grouping</th><th>Agreement with the families (adjusted Rand)</th><th>Purity</th></tr>
      <tr class="best"><td>Groups found from README words (k = ${c.k_chosen})</td><td>${c.ari_vs_families.toFixed(3)}</td><td>${pct(c.purity)}</td></tr>
      <tr><td>Group by programming language</td><td>${c.baseline_language_ari.toFixed(3)}</td><td>${pct(c.baseline_language_purity)}</td></tr>
      <tr><td>Random groups of the same sizes</td><td>${c.baseline_random_ari.toFixed(3)}</td><td></td></tr></table>
    <p class="hint">Silhouette by k: ${Object.entries(c.silhouette).map(([k, s]) => `${k}: ${s.toFixed(3)}`).join(" · ")}. All are low: the groups overlap a lot.</p>
    <h3>Nearest neighbours</h3>
    <p>Of each project's 3 most similar projects, <b>${pct(nb.precision_at_3)}</b> are in its family (random: ${pct(nb.random_precision)}).</p>
    <h3>Every test idea</h3>
    <div class="scroll"><table id="res-rows"><tr><th>Day</th><th>Idea</th><th>Label</th><th>Model</th><th>Word overlap</th><th>Novelty</th></tr>
    ${t.rows.map((r) => `<tr><td>${r.day}</td><td>${esc(r.title)}</td><td>${famChip(r.label)}</td><td class="${r.model === r.label ? "ok" : "bad"}">${esc(r.model)}</td><td class="${r.overlap === r.label ? "ok" : "bad"}">${esc(r.overlap)}</td><td>${r.novelty.toFixed(3)}</td></tr>`).join("")}</table></div>`;
}

// ---------- start ----------
if ("serviceWorker" in navigator && location.protocol !== "file:") navigator.serviceWorker.register("sw.js").catch(() => {});
showTab(params.get("tab") || "dash");
drawResults().catch((e) => console.error(e));
const sqlReady = startSql().catch((e) => { $("#st-sql").textContent = "SQL failed: " + e.message; console.error(e); });
sqlReady.then(() => startPython()).catch((e) => { $("#st-py").textContent = "Python failed: " + e.message; console.error(e); })
  .finally(() => { if (document.body.dataset.sql && document.body.dataset.py) document.body.dataset.ready = "1"; });
