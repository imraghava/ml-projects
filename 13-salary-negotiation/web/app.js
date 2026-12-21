// Salary Negotiation Simulator: the web front end.
// All the thinking (the AI boss, the Bayesian coach, the simulations) is Python in src/negotiate,
// running in the browser through Pyodide. This file only draws the screen and passes clicks to Python.

const PYODIDE_LOCAL = "./pyodide/";
const PYODIDE_CDN = "https://cdn.jsdelivr.net/npm/pyodide@314.0.8/";

const $ = (s) => document.querySelector(s);
const money = (x) => "$" + Math.round(x).toLocaleString("en-US");
const round500 = (x) => Math.round(x / 500) * 500;
const pct = (x, d = 0) => (100 * x).toFixed(d) + "%";
const params = new URLSearchParams(location.search);

let api = null;
let scenarios = [];
let st = null; // the current game state from Python
let scenarioId = params.get("scenario") || "swe-offer";
let coachOn = params.get("coach") !== "0";
let askValue = null;
let seedCounter = Number(params.get("seed") || Math.floor(Math.random() * 1e6));

// ---------- start Python ----------
async function boot() {
  let py;
  try {
    const { loadPyodide } = await import(PYODIDE_LOCAL + "pyodide.mjs");
    py = await loadPyodide({ indexURL: PYODIDE_LOCAL });
  } catch (err) {
    console.warn("Local Pyodide failed, using the CDN", err);
    $("#loading-detail").textContent = "Loading Python from the CDN…";
    const { loadPyodide } = await import(PYODIDE_CDN + "pyodide.mjs");
    py = await loadPyodide({ indexURL: PYODIDE_CDN });
  }
  $("#loading-detail").textContent = "Loading the negotiation code…";
  const files = await (await fetch("py/files.json")).json();
  py.FS.mkdirTree("/home/pyodide/negotiate");
  for (const f of files) {
    const src = await (await fetch("py/negotiate/" + f)).text();
    py.FS.writeFile("/home/pyodide/negotiate/" + f, src);
  }
  py.runPython("import sys; sys.path.insert(0, '/home/pyodide')");
  api = py.pyimport("negotiate.api");
  scenarios = JSON.parse(api.list_scenarios());
  $("#loading").hidden = true;
  showTab(params.get("tab") || "play");
  renderScenarios();
  newGame();
  loadFullResults();
}

// ---------- tabs ----------
function showTab(name) {
  document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("active", b.dataset.tab === name));
  document.querySelectorAll(".panel-tab").forEach((s) => (s.hidden = s.id !== "tab-" + name));
}
document.querySelectorAll(".tab").forEach((b) =>
  b.addEventListener("click", () => { if (api) showTab(b.dataset.tab); }));

// ---------- scenarios ----------
function renderScenarios() {
  const box = $("#scenarios");
  box.innerHTML = "";
  for (const s of scenarios) {
    const b = document.createElement("button");
    b.className = "scn" + (s.id === scenarioId ? " active" : "");
    b.innerHTML = `<b>${s.kind === "raise" ? "📈" : "📨"} ${s.title}</b><span>${s.role}</span>`;
    b.addEventListener("click", () => { scenarioId = s.id; renderScenarios(); newGame(); });
    box.appendChild(b);
  }
}

function newGame() {
  st = JSON.parse(api.new_game(scenarioId, seedCounter++));
  askValue = null;
  render();
}

function act(action, amount = 0) {
  st = JSON.parse(api.move(st.id, action, Math.round(amount)));
  render();
}

// ---------- drawing ----------
function render() {
  const s = st.scenario;
  $("#boss-name").textContent = "🧑‍💼 " + s.boss;
  $("#scenario-line").textContent = s.kind === "raise"
    ? `${s.role} · you earn ${money(s.fallback)} now`
    : `${s.role} · your current job pays ${money(s.fallback)}`;
  $("#round").textContent = st.done ? "Finished" : st.is_final ? "Final offer" : `Ask ${st.round + 1} of ${st.rounds}`;
  renderChat();
  renderControls();
  renderCoach();
  renderReveal();
}

function renderChat() {
  const chat = $("#chat");
  chat.innerHTML = "";
  for (const e of st.events) {
    const d = document.createElement("div");
    d.className = "msg " + (e.who === "employer" ? "boss" : "you");
    let html = e.text.replace(/\$[\d,]+/g, (m) => `<span class="amt">${m}</span>`);
    if (e.who === "employer") {
      if (e.kind === "final") html += `<br><span class="chip final">Final offer</span>`;
      if (e.hint === "above") html += `<br><span class="chip above">Said: above their budget</span>`;
      if (e.hint === "within") html += `<br><span class="chip within">Said: they can stretch</span>`;
    }
    d.innerHTML = html;
    chat.appendChild(d);
  }
  chat.scrollTop = chat.scrollHeight;
}

function sliderMax() {
  const s = st.scenario;
  return Math.ceil((s.high * 1.15) / s.step) * s.step;
}

function renderControls() {
  const c = $("#controls");
  c.hidden = st.done;
  if (st.done) return;
  const s = st.scenario;
  const range = $("#ask-range");
  range.min = st.offer + s.step;
  range.max = sliderMax();
  range.step = s.step;
  const tip = st.coach.advice ? st.coach.advice.ask : null;
  if (askValue === null || askValue <= st.offer) {
    askValue = coachOn && tip && tip > st.offer ? tip : Math.ceil((st.offer * 1.08) / s.step) * s.step;
  }
  askValue = Math.min(Math.max(askValue, Number(range.min)), Number(range.max));
  range.value = askValue;
  $("#ask-input").value = money(askValue);
  const finalOffer = st.is_final;
  $("#ask-range").disabled = $("#ask-input").disabled = finalOffer;
  $("#btn-ask").hidden = finalOffer;
  $("#btn-decline").hidden = !finalOffer;
  $("#btn-ask").textContent = `Ask for ${money(askValue)}`;
  $("#btn-accept").textContent = `Accept ${money(st.offer)}`;
  $("#btn-decline").textContent = `Decline (keep ${money(s.fallback)})`;
  $(".ask-label").textContent = finalOffer ? "No more counter-offers: accept or decline" : "Your ask";
  renderPreview();
}

let previewQueued = false;
function renderPreview() {
  if (previewQueued) return;
  previewQueued = true;
  requestAnimationFrame(() => {
    previewQueued = false;
    const box = $("#preview");
    if (!st || st.done || st.is_final) { box.innerHTML = ""; return; }
    if (!coachOn) { box.innerHTML = `<span class="muted">Coach hidden: trust your gut.</span>`; return; }
    const p = JSON.parse(api.preview(st.id, askValue));
    const risk = p.walk_risk >= 0.005 ? pct(p.walk_risk) : "0%";
    box.innerHTML =
      `<span>Chance they can pay it: <b>${pct(p.p_within)}</b></span>` +
      `<span>Risk they walk: <b style="color:${p.walk_risk > 0.1 ? "var(--red)" : "inherit"}">${risk}</b></span>` +
      `<span>Average outcome: <b>${money(p.expected)}</b></span>`;
    drawHist();
  });
}

function setAsk(v) {
  const s = st.scenario;
  const range = $("#ask-range");
  v = Math.round(v / s.step) * s.step;
  askValue = Math.min(Math.max(v, Number(range.min)), Number(range.max));
  range.value = askValue;
  $("#ask-input").value = money(askValue);
  $("#btn-ask").textContent = `Ask for ${money(askValue)}`;
  renderPreview();
}

$("#ask-range").addEventListener("input", (e) => setAsk(Number(e.target.value)));
$("#ask-input").addEventListener("change", (e) => {
  const raw = e.target.value.replace(/[^0-9.kK]/g, "");
  let v = parseFloat(raw);
  if (/k/i.test(raw)) v *= 1000;
  if (!isNaN(v)) setAsk(v);
});
$("#btn-ask").addEventListener("click", () => act("ask", askValue));
$("#btn-accept").addEventListener("click", () => act("accept"));
$("#btn-decline").addEventListener("click", () => act("decline"));
$("#coach-on").checked = coachOn;
$("#coach-on").addEventListener("change", (e) => { coachOn = e.target.checked; renderCoach(); renderPreview(); });

function renderCoach() {
  $("#coach-body").hidden = !coachOn;
  $("#coach-off").hidden = coachOn;
  if (!coachOn || !st) return;
  const c = st.coach;
  $("#estimate").innerHTML = st.done
    ? `My final guess at their limit: <b>${money(round500(c.mean))}</b>`
    : `Their limit is probably <b>${money(round500(c.low))} – ${money(round500(c.high))}</b> <span class="muted small">(80% sure)</span>`;
  const adv = $("#advice");
  if (c.advice && !st.done) {
    const a = c.advice;
    const accept = a.ask <= st.offer;
    adv.hidden = false;
    adv.innerHTML = accept
      ? `💡 <b>Take the offer.</b> Asking for more isn't worth the risk of them walking away.`
      : `💡 <b>Try asking ${money(a.ask)}.</b> ${pct(a.p_within)} chance they can pay it, ${pct(a.walk_risk)} risk they walk. ` +
        `Averaged over every boss I still believe in, that's the best ask.<br><button class="btn" id="use-tip">Use this ask</button>`;
    const btn = $("#use-tip");
    if (btn) btn.addEventListener("click", () => setAsk(a.ask));
  } else if (st.is_final && !st.done) {
    adv.hidden = false;
    const diff = c.final_vs_fallback;
    adv.innerHTML = diff > 0
      ? `💡 <b>Accept.</b> The final offer is ${money(diff)} more than your fallback.`
      : `💡 <b>Decline.</b> Your fallback pays more than this offer.`;
  } else {
    adv.hidden = true;
  }
  const styles = c.styles;
  const names = { tough: "🧊 Tough", steady: "⚖️ Steady", flexible: "🌊 Flexible" };
  $("#styles").innerHTML = `<div class="muted small" style="margin-bottom:4px">What kind of boss is this?</div>` +
    ["tough", "steady", "flexible"].map((k) =>
      `<div class="row"><span>${names[k]}</span><div class="bar"><i style="width:${pct(styles[k])}"></i></div><span>${pct(styles[k])}</span></div>`).join("");
  drawHist();
}

function drawHist() {
  if (!coachOn || !st) return;
  const svg = $("#hist");
  const s = st.scenario;
  const c = st.coach;
  const x0 = 12, x1 = 348, yTop = 44, yBot = 140, NB = 24;
  const tip = c.advice && c.advice.ask > st.offer ? c.advice.ask : null;
  const showAsk = !st.done && !st.is_final && askValue;
  // zoom to where the coach's belief is, plus the markers
  const xs = c.marginal.map((m) => m[0]);
  const marks = [st.offer, Math.min(...xs), Math.max(...xs)];
  if (showAsk) marks.push(askValue);
  if (tip) marks.push(tip);
  if (st.done) marks.push(st.summary.limit);
  let dmin = Math.min(...marks), dmax = Math.max(...marks);
  const pad = Math.max((dmax - dmin) * 0.06, s.step * 2);
  dmin -= pad; dmax += pad;
  const X = (v) => x0 + ((v - dmin) / (dmax - dmin)) * (x1 - x0);
  // re-bin the belief over the visible range
  const bmin = Math.min(...xs), bmax = Math.max(...xs) + 1;
  const grid = (s.high - s.low) / 160; // the coach's grid spacing
  const bw = Math.max(1, Math.ceil((bmax - bmin) / NB / grid)) * grid;
  const bins = new Map();
  for (const [x, p] of c.marginal) {
    const k = Math.floor((x - bmin) / bw);
    bins.set(k, (bins.get(k) || 0) + p);
  }
  const pmax = Math.max(...bins.values(), 1e-9);
  let g = "";
  for (const [k, p] of bins) {
    const a = bmin + k * bw, h = (p / pmax) * (yBot - yTop);
    g += `<rect x="${X(a) + 0.6}" y="${yBot - h}" width="${Math.max(1, X(a + bw) - X(a) - 1.2)}" height="${h}" rx="2" fill="#5eb8ad" opacity="0.85"/>`;
  }
  g += `<line x1="${x0}" x2="${x1}" y1="${yBot}" y2="${yBot}" stroke="#d0d5dd"/>`;
  const step = niceStep((dmax - dmin) / 4);
  for (let v = Math.ceil(dmin / step) * step; v <= dmax; v += step) {
    g += `<text x="${X(v)}" y="${yBot + 14}" text-anchor="middle">${money(v).replace(",000", "K").replace(/,(\d)00$/, ".$1K")}</text>`;
  }
  const mark = (v, color, label, row, dashed) => {
    const x = X(v);
    g += `<line x1="${x}" x2="${x}" y1="${12 + row * 12}" y2="${yBot}" stroke="${color}" stroke-width="2.2" ${dashed ? 'stroke-dasharray="4 3"' : ""}/>`;
    const anchor = x > 260 ? "end" : x < 100 ? "start" : "middle";
    const dx = anchor === "end" ? -4 : anchor === "start" ? 4 : 0;
    g += `<text x="${x + dx}" y="${9 + row * 12}" text-anchor="${anchor}" style="fill:${color};font-weight:700">${label}</text>`;
  };
  mark(st.offer, "#98a2b3", "offer " + money(st.offer), 0, true);
  if (showAsk) mark(askValue, "#2563eb", "you " + money(askValue), 1);
  if (tip) mark(tip, "#16a34a", "tip " + money(tip), 2);
  if (st.done) mark(st.summary.limit, "#dc2626", "real limit " + money(st.summary.limit), 1);
  svg.innerHTML = g;
}

function niceStep(raw) {
  const p = Math.pow(10, Math.floor(Math.log10(raw)));
  for (const m of [1, 2, 2.5, 5, 10]) if (m * p >= raw) return m * p;
  return 10 * p;
}

function renderReveal() {
  const r = $("#reveal");
  r.hidden = !st.done;
  if (!st.done) return;
  const m = st.summary, s = st.scenario;
  const title = m.outcome === "deal" ? `🎉 Deal at ${money(m.salary)}`
    : m.outcome === "walked" ? `🚪 ${s.boss.split(",")[0]} walked away` : `👋 You turned down the final offer`;
  const share = m.salary / m.limit;
  const lo = Math.min(m.opening, m.salary, s.fallback) - s.step * 2;
  const hi = Math.max(m.limit, m.salary) + s.step * 2;
  const P = (v) => ((v - lo) / (hi - lo)) * 100;
  const coachErr = Math.abs(st.coach.mean - m.limit) / m.limit;
  const styleName = { tough: "tough", steady: "steady", flexible: "flexible" }[m.style];
  let lesson;
  if (m.outcome === "walked") lesson = `You asked for more than they could pay, and the risk caught up with you. You keep ${money(s.fallback)}.`;
  else if (m.outcome === "declined") lesson = `You keep your fallback of ${money(s.fallback)}.`;
  else if (share >= 0.97) lesson = `Excellent: you got ${pct(share)} of everything they could pay.`;
  else if (m.salary === m.opening) lesson = `You took the first offer. They could have paid ${money(m.limit - m.salary)} more.`;
  else lesson = `You won ${money(m.salary - m.opening)} over their first offer, and left ${money(m.limit - m.salary)} on the table.`;
  r.innerHTML = `
    <h3>${title}</h3>
    <p>The hidden limit was <b>${money(m.limit)}</b>, and this was a <b>${styleName}</b> boss. ${lesson}</p>
    <div class="track">
      <div class="rail"></div>
      <div class="fill" style="width:${P(m.salary)}%"></div>
      ${Math.abs(P(m.opening) - P(m.salary)) > 16 ? `<div class="pin" style="left:${P(m.opening)}%;color:#667085">first offer<br>${money(m.opening)}</div>` : ""}
      <div class="pin" style="left:${P(m.salary)}%;color:#0f766e">${m.salary === m.opening ? "first offer, accepted" : m.outcome === "deal" ? "you got" : "your fallback"}<br>${money(m.salary)}</div>
      <div class="pin below" style="left:${P(m.limit)}%;color:#dc2626">hidden limit<br>${money(m.limit)}</div>
    </div>
    <div class="stats">
      <div class="stat"><b>${pct(share)}</b><span>of their limit</span></div>
      <div class="stat"><b>${m.salary - m.opening >= 0 ? "+" : "−"}${money(Math.abs(m.salary - m.opening))}</b><span>vs the first offer</span></div>
      <div class="stat"><b>${pct(coachErr, 1)}</b><span>coach's guess was off by</span></div>
    </div>
    <div class="buttons">
      <button class="btn primary" id="again">Play again</button>
      <button class="btn" id="next-scn">Try another scenario</button>
    </div>`;
  $("#again").addEventListener("click", newGame);
  $("#next-scn").addEventListener("click", () => {
    const i = scenarios.findIndex((x) => x.id === scenarioId);
    scenarioId = scenarios[(i + 1) % scenarios.length].id;
    renderScenarios();
    newGame();
  });
}

// ---------- strategy lab ----------
let labSeed = 20000;
function labRows(rows, el) {
  const best = Math.max(...rows.map((r) => r.share_of_limit));
  const sorted = [...rows].sort((a, b) => b.share_of_limit - a.share_of_limit);
  const lo = 0.6;
  el.innerHTML = sorted.map((r) => `
    <div class="labrow ${r.share_of_limit === best ? "best" : ""}">
      <span>${r.strategy === "coach" ? "🧠 " : ""}${r.label}</span>
      <div class="bar"><i style="width:${Math.max(2, ((r.share_of_limit - lo) / (1 - lo)) * 100)}%"></i></div>
      <span class="num"><b>${pct(r.share_of_limit, 1)}</b> of limit · ${pct(r.walk_away_rate)} walked</span>
    </div>`).join("");
}

$("#btn-lab").addEventListener("click", () => {
  const btn = $("#btn-lab");
  btn.disabled = true;
  $("#lab-status").textContent = "Negotiating with 80 bosses × 5 strategies, in Python…";
  setTimeout(() => {
    const t = performance.now();
    const rows = JSON.parse(api.lab(20, labSeed));
    labSeed += 20;
    labRows(rows, $("#lab-chart"));
    $("#lab-status").textContent = `400 negotiations in ${((performance.now() - t) / 1000).toFixed(1)} s. Run it again for new bosses.`;
    btn.disabled = false;
    btn.textContent = "▶ Run 80 more bosses";
  }, 30);
});

async function loadFullResults() {
  try {
    const res = await (await fetch("results.json")).json();
    const rows = [...res.strategies].sort((a, b) => b.share_of_limit - a.share_of_limit);
    $("#lab-full").innerHTML = `<table><thead><tr><th>Strategy</th><th>Share of limit</th><th>Gain vs first offer</th><th>Boss walked</th></tr></thead><tbody>` +
      rows.map((r) => `<tr><td>${r.label}</td><td><b>${pct(r.share_of_limit, 1)}</b></td><td>${r.avg_gain_vs_first_offer < 0 ? "−" : ""}${money(Math.abs(r.avg_gain_vs_first_offer))}</td><td>${pct(r.walk_away_rate, 1)}</td></tr>`).join("") +
      `</tbody></table>`;
  } catch {
    $("#lab-full").textContent = "";
  }
}

// ---------- offline + install ----------
if ("serviceWorker" in navigator && !window.Capacitor && location.protocol === "https:") {
  navigator.serviceWorker.register("sw.js").catch(() => {});
}

boot().catch((err) => {
  console.error(err);
  $("#loading").innerHTML = `<p><b>Sorry, Python couldn't start in this browser.</b></p><p class="muted">${err}</p>`;
});
