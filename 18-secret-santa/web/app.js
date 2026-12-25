// The page: text boxes in, R (webR) does the work, SVG out. All the logic is in R/*.R; this file only draws.
import { WebR, ChannelType } from "./webr/webr.mjs";

const SAMPLE_PEOPLE = "Asha\nBen\nCara\nDev\nElla\nFarid\nGrace\nHiro";
const SAMPLE_RULES = "Asha & Ben\nCara & Dev\nElla & Farid\nGrace -> Asha\nHiro -> Cara";
const R_FILES = ["R/json.R", "R/santa.R", "R/features.R", "R/trained.R", "R/api.R"];
const COLORS = ["#f25f5c", "#f5b83d", "#3fb27f", "#5aa9e6", "#c084fc", "#ff9f6e", "#7dd3c0", "#e879a6"];

const $ = (id) => document.getElementById(id);
const people = $("people");
const rules = $("rules");
const status = $("status");
let webR = null;
let last = null;

function esc(s) {
  return String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
}
const fmt = (x, d = 1) => Number(x).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
const pct = (x, d = 1) => `${fmt(100 * x, d)}%`;

function restore() {
  try {
    people.value = localStorage.getItem("santa.people") ?? SAMPLE_PEOPLE;
    rules.value = localStorage.getItem("santa.rules") ?? SAMPLE_RULES;
  } catch {
    people.value = SAMPLE_PEOPLE;
    rules.value = SAMPLE_RULES;
  }
}
function remember() {
  try {
    localStorage.setItem("santa.people", people.value);
    localStorage.setItem("santa.rules", rules.value);
  } catch { /* private mode: fine */ }
}

// ---- tabs ----------------------------------------------------------------------------------------------
const tabs = [["tab-draw", "panel-draw"], ["tab-fair", "panel-fair"], ["tab-how", "panel-how"]];
for (const [t, p] of tabs) {
  $(t).addEventListener("click", () => {
    for (const [t2, p2] of tabs) {
      $(t2).setAttribute("aria-selected", String(t2 === t));
      $(p2).hidden = p2 !== p;
    }
  });
}

// ---- R -------------------------------------------------------------------------------------------------
async function startR() {
  const t0 = performance.now();
  webR = new WebR({ baseUrl: new URL("./webr/", location.href).href, channelType: ChannelType.PostMessage, interactive: false });
  await webR.init();
  for (const f of R_FILES) {
    const code = await (await fetch(f)).text();
    await webR.evalRVoid(code);
  }
  const ver = await webR.evalRString("paste(R.version$major, R.version$minor, sep = '.')");
  status.textContent = `R ${ver} is running in your browser (started in ${fmt((performance.now() - t0) / 1000)} s)`;
  status.classList.add("ready");
  $("draw").disabled = false;
  $("fair").disabled = false;
  document.body.dataset.ready = "1";
}

async function callR(fn, extra = "") {
  const seed = crypto.getRandomValues(new Uint32Array(1))[0] % 2147483647;
  const json = await webR.evalRString(`${fn}(people_txt, rules_txt${extra}, seed = ${seed})`,
    { env: { people_txt: people.value, rules_txt: rules.value } });
  return JSON.parse(json);
}

// ---- the draw ------------------------------------------------------------------------------------------
async function draw() {
  remember();
  $("draw").disabled = true;
  const t0 = performance.now();
  try {
    const r = await callR("santa_draw");
    r.ms = performance.now() - t0;
    last = r;
    showDraw(r);
  } catch (e) {
    $("result").innerHTML = `<div class="error">Something went wrong: ${esc(e.message || e)}</div>`;
  } finally {
    $("draw").disabled = false;
  }
}

function countText(r) {
  if (r.exact) {
    const c = Math.round(10 ** r.log10_count);
    return c < 1e15 ? c.toLocaleString("en-US") : `about 10^${Math.round(r.log10_count)}`;
  }
  const e = Math.floor(r.log10_count);
  return `about ${fmt(10 ** (r.log10_count - e), 1)} × 10^${e}`;
}

function showDraw(r) {
  const out = $("result");
  if (!r.ok) {
    let stuck = "";
    if (r.stuck) {
      const s = new Set(r.stuck);
      stuck = `<div class="chips">${r.names.map((n, i) => `<span class="chip ${s.has(i) ? "bad" : ""}">${esc(n)}</span>`).join("")}</div>`;
    }
    out.innerHTML = `<div class="error"><h3>No draw possible</h3><p>${esc(r.error)}</p>${stuck}</div>`;
    return;
  }
  const how = r.method === "exact" ? "Picked exactly at random among all of them"
    : r.method === "rejection" ? `Shuffled until one broke no rule (${r.tries.toLocaleString("en-US")} ${r.tries === 1 ? "try" : "tries"}): every valid draw equally likely`
    : "A swap chain mixed a valid draw (big, tightly ruled group)";
  const warn = r.bad_lines.length ? `<p class="warn">Skipped ${r.bad_lines.length === 1 ? "a rule" : "rules"} I couldn't read: ${r.bad_lines.map(esc).join(", ")}</p>` : "";
  const loops = r.cycles.length;
  out.innerHTML = `
    <div class="stats">
      <div class="stat"><b>${countText(r)}</b><span>${r.exact ? "possible fair draws (counted exactly)" : "possible fair draws (estimated by the model)"}</span></div>
      <div class="stat"><b>${fmt(r.bits)} bits</b><span>of secrecy: like guessing ${fmt(r.bits, 0)} coin flips</span></div>
      <div class="stat"><b>${loops} ${loops === 1 ? "loop" : "loops"}</b><span>${how}</span></div>
    </div>
    ${warn}
    <h3>Pass the phone around</h3>
    <p class="muted">Tap your name to see who you're buying for, then hide it before passing it on.</p>
    <div class="reveal" id="reveal">${r.names.map((n, i) => `<button class="name" data-i="${i}">${esc(n)}</button>`).join("")}</div>
    <div class="secret" id="secret" hidden></div>
    <div class="organiser">
      <button id="show-graph" class="ghost">Show the whole draw (organiser)</button>
      <button id="again" class="ghost">Draw again</button>
      <button id="copy" class="ghost" hidden>Copy the list</button>
    </div>
    <div id="graph" hidden></div>`;
  for (const b of out.querySelectorAll(".name")) {
    b.addEventListener("click", () => {
      const i = Number(b.dataset.i);
      const s = $("secret");
      s.hidden = false;
      s.innerHTML = `<p><b>${esc(r.names[i])}</b>, you're buying for</p><p class="who">${esc(r.names[r.to[i]])} 🎁</p><button id="hide" class="primary">Hide it</button>`;
      $("hide").addEventListener("click", () => { s.hidden = true; s.innerHTML = ""; });
    });
  }
  $("again").addEventListener("click", draw);
  $("show-graph").addEventListener("click", () => {
    const g = $("graph");
    g.hidden = !g.hidden;
    $("copy").hidden = g.hidden;
    $("show-graph").textContent = g.hidden ? "Show the whole draw (organiser)" : "Hide the whole draw";
    if (!g.hidden) g.innerHTML = graphSVG(r);
  });
  $("copy").addEventListener("click", async () => {
    const txt = r.names.map((n, i) => `${n} -> ${r.names[r.to[i]]}`).join("\n");
    try { await navigator.clipboard.writeText(txt); $("copy").textContent = "Copied"; } catch { $("copy").textContent = "Couldn't copy"; }
  });
}

// Each loop of givers is drawn as its own ring: A -> B -> C -> A.
function graphSVG(r) {
  const cyc = r.cycles;
  const rings = cyc.map((c) => ({ c, rad: c.length === 2 ? 50 : Math.max(72, (c.length * 100) / (2 * Math.PI)) }));
  const cols = Math.min(rings.length, rings.length > 4 ? 3 : 2);
  const W = 640;
  const cellW = W / cols;
  let y = 0;
  const placed = [];
  for (let i = 0; i < rings.length; i += cols) {
    const row = rings.slice(i, i + cols);
    const h = Math.max(...row.map((q) => q.rad)) * 2 + 90;
    row.forEach((q, k) => placed.push({ ...q, cx: cellW * (k + 0.5), cy: y + h / 2 }));
    y += h;
  }
  const H = Math.max(y, 200);
  let defs = "";
  let body = "";
  placed.forEach((q, ri) => {
    const col = COLORS[ri % COLORS.length];
    defs += `<marker id="ah${ri}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="${col}"/></marker>`;
    const L = q.c.length;
    const pts = q.c.map((p, k) => {
      const a = -Math.PI / 2 + (2 * Math.PI * k) / L;
      return [q.cx + q.rad * Math.cos(a), q.cy + q.rad * Math.sin(a)];
    });
    for (let k = 0; k < L; k++) {
      const [x1, y1] = pts[k];
      const [x2, y2] = pts[(k + 1) % L];
      const dx = x2 - x1, dy = y2 - y1, d = Math.hypot(dx, dy) || 1;
      const ux = dx / d, uy = dy / d, off = 26;
      const sx = x1 + ux * off, sy = y1 + uy * off, ex = x2 - ux * off, ey = y2 - uy * off;
      // bend outwards from the ring centre (both arrows of a pair stay apart)
      const mx = (sx + ex) / 2, my = (sy + ey) / 2;
      let nx = -uy, ny = ux;
      if ((mx - q.cx) * nx + (my - q.cy) * ny < 0) { nx = -nx; ny = -ny; }
      const bend = L === 2 ? 30 : 14;
      body += `<path d="M${sx.toFixed(1)},${sy.toFixed(1)} Q${(mx + nx * bend).toFixed(1)},${(my + ny * bend).toFixed(1)} ${ex.toFixed(1)},${ey.toFixed(1)}" stroke="${col}" stroke-width="3" fill="none" marker-end="url(#ah${ri})"/>`;
    }
    q.c.forEach((p, k) => {
      const [x, yy] = pts[k];
      const name = r.names[p];
      body += `<g><circle cx="${x.toFixed(1)}" cy="${yy.toFixed(1)}" r="22" fill="#121c33" stroke="${col}" stroke-width="3"/>` +
        `<text x="${x.toFixed(1)}" y="${(yy + 5).toFixed(1)}" text-anchor="middle" font-size="13" font-weight="700" fill="#f4f6fb">${esc(name.length > 6 ? name.slice(0, 5) + "…" : name)}</text></g>`;
    });
  });
  const list = r.names.map((n, i) => `<li>${esc(n)} → ${esc(r.names[r.to[i]])}</li>`).join("");
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="The draw as loops of givers"><defs>${defs}</defs>${body}</svg>
    <p class="muted center">Each arrow points from a giver to the person they buy for. ${cyc.length === 1 ? "Everyone is in one big loop." : `${cyc.length} separate loops.`}</p>
    <ul class="pairs">${list}</ul>`;
}

// ---- fairness ------------------------------------------------------------------------------------------
async function fairness() {
  remember();
  $("fair").disabled = true;
  $("fair-out").innerHTML = `<p class="muted">Running 2,000 paper-hat draws and 2,000 app draws in R…</p>`;
  try {
    const f = await callR("santa_fairness", ", draws = 2000L");
    if (!f.ok) { $("fair-out").innerHTML = `<div class="error">${esc(f.error)}</div>`; return; }
    const w = f.worst;
    $("fair-out").innerHTML = `
      <div class="stats">
        <div class="stat bad"><b>${pct(w.hat)}</b><span>${esc(w.giver)} drew ${esc(w.recipient)} with the paper hat</span></div>
        <div class="stat good"><b>${pct(w.fair)}</b><span>the fair chance: ${esc(w.giver)} → ${esc(w.recipient)}</span></div>
        <div class="stat"><b>${fmt(100 * f.hat_max_gap)} vs ${fmt(100 * f.app_max_gap)}</b><span>largest gap in points: paper hat vs this app (the app's is just noise from ${f.draws.toLocaleString("en-US")} draws)</span></div>
      </div>
      <div class="heat-row">
        ${heat("Fair chances (exact, from R)", f.names, f.exact, null)}
        ${heat("Paper hat (2,000 draws)", f.names, f.hat, f.exact)}
        ${heat("This app (2,000 draws)", f.names, f.app, f.exact)}
      </div>
      <p class="muted">Rows give, columns receive. Red cells come up more often than they should, blue cells less often.</p>`;
  } catch (e) {
    $("fair-out").innerHTML = `<div class="error">Something went wrong: ${esc(e.message || e)}</div>`;
  } finally {
    $("fair").disabled = false;
  }
}

function heat(title, names, M, ref) {
  const n = names.length;
  const short = (s) => esc(s.length > 4 ? s.slice(0, 3) + "." : s);
  let h = `<div class="heat"><h4>${esc(title)}</h4><table><tr><th></th>${names.map((x) => `<th>${short(x)}</th>`).join("")}</tr>`;
  for (let i = 0; i < n; i++) {
    h += `<tr><th>${short(names[i])}</th>`;
    for (let j = 0; j < n; j++) {
      const v = M[i][j];
      let bg = "transparent";
      if (ref) {
        const d = v - ref[i][j];
        const a = Math.min(1, Math.abs(d) / 0.08);
        bg = d > 0 ? `rgba(242,95,92,${a.toFixed(2)})` : `rgba(90,169,230,${a.toFixed(2)})`;
      } else if (v > 0) bg = `rgba(63,178,127,${Math.min(1, v * 3).toFixed(2)})`;
      h += `<td style="background:${bg}">${v > 0 ? Math.round(100 * v) : "·"}</td>`;
    }
    h += "</tr>";
  }
  return h + "</table></div>";
}

// ---- how it works (numbers from reports/results.json, written by train/train.R) -------------------------
async function how() {
  let R;
  try { R = await (await fetch("results.json")).json(); } catch { return; }
  const T = R.test, B = R.bigger_groups, M = R.big_groups_monte_carlo, F = R.fairness, S = R.sample_group;
  const row = (name, a, b, c) => `<tr><td>${name}</td><td>${fmt(a.mae_bits, 2)}</td><td>${fmt(b.mae_bits, 2)}</td><td>${fmt(c, 2)}</td></tr>`;
  $("how").innerHTML = `
    <h2>How it works</h2>
    <p><b>The puzzle.</b> Everyone gives one gift and gets one. Nobody draws themselves, couples don't draw each other, and maybe nobody gets the same person as last year. A valid draw is a <i>perfect matching</i> between givers and receivers, and a fair draw picks one of all the valid draws, each equally likely.</p>
    <p><b>Can it be done?</b> R looks for a matching with augmenting paths. If there is none, Hall's theorem names the reason: a group of people who between them may only give to fewer people than they are.</p>
    <p><b>Counting and fair sampling.</b> For up to ${R.exact_max} people R counts every valid draw exactly (dynamic programming over subsets of receivers) and then picks one exactly at random, walking the same table backwards. It also gives the exact chance of every pairing, which is what the fairness check compares with.</p>
    <p><b>The learned part.</b> For bigger groups (an office party of 40) exact counting is out of reach. A linear regression, trained in R on ${R.model.train_groups.toLocaleString("en-US")} simulated groups of ${R.model.train_people} people, learns a correction to the "row product" rule of thumb and estimates how many random shuffles are valid. That number picks the method (shuffle until valid, or a swap chain) and gives the "bits of secrecy". Error is in bits: 1 bit means off by a factor of 2.</p>
    <table class="res"><tr><th>Estimate</th><th>Held-out, ${T.people.min}–${T.people.max} people</th><th>Bigger, ${B.people.min}–${B.people.max} people</th><th>20–40 people (vs Monte Carlo)</th></tr>
      ${row("Poisson rule of thumb", T.poisson, B.poisson, M.poisson)}
      ${row("Row product", T.row_product, B.row_product, M.row_product)}
      ${row("<b>Learned model</b>", T.model, B.model, M.model)}
    </table>
    <p><b>Is the hat fair?</b> On ${F.groups} held-out groups of 5 to 9 people, 2,000 draws each, the paper hat's largest gap from the fair chance averaged <b>${fmt(100 * F.hat_mean_max_gap)} points</b> (worst ${fmt(100 * F.hat_worst)}); this app's exact sampler ${fmt(100 * F.exact_mean_max_gap)} points, which is sampling noise. In the sample group, the hat gives ${esc(S.worst.giver)} → ${esc(S.worst.recipient)} ${pct(S.worst.hat)} of the time instead of ${pct(S.worst.fair)}.</p>
    <p class="muted"><b>Honest limits.</b> The groups used to train and test the estimator are simulated (couples, households, last year's pairs, random requests), not real party lists. The 20–40 check compares with a Monte Carlo estimate, itself a little noisy, and only on the groups loose enough to measure that way. The swap chain is checked against exact chances on small groups, not proven to mix for every big one.</p>`;
}

// ---- start ---------------------------------------------------------------------------------------------
restore();
$("draw").addEventListener("click", draw);
$("fair").addEventListener("click", fairness);
$("sample").addEventListener("click", () => { people.value = SAMPLE_PEOPLE; rules.value = SAMPLE_RULES; remember(); });
$("clear").addEventListener("click", () => { people.value = ""; rules.value = ""; people.focus(); });
how();
startR().catch((e) => { status.textContent = `R could not start: ${e.message || e}`; status.classList.add("bad"); });
if ("serviceWorker" in navigator && location.protocol !== "file:") {
  navigator.serviceWorker.register("sw.js").catch(() => {});
}
