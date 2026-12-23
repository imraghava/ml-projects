// The page: drawing, storage and dates. Every prediction and simulation comes from the Kotlin engine
// (js/resolution.js, compiled by Kotlin/JS), through the global `resolution` object.
"use strict";

const K = window.resolution;
const $ = (s) => document.querySelector(s);
const STORE = "resolution-keeper-v1";
const DAY = 86400000;
const params = new URLSearchParams(location.search);

// ---------- dates (all in UTC days, so daylight saving never shifts a day) ----------
function todayUtc() {
  const q = params.get("today");
  if (q && /^\d{4}-\d{2}-\d{2}$/.test(q)) return Date.parse(q + "T00:00:00Z");
  const d = new Date();
  return Date.UTC(d.getFullYear(), d.getMonth(), d.getDate());
}
const TODAY = todayUtc();
const iso = (t) => new Date(t).toISOString().slice(0, 10);
const fmt = (t, opt) => new Date(t).toLocaleDateString("en-US", { timeZone: "UTC", ...opt });
const dowMon0 = (t) => (new Date(t).getUTCDay() + 6) % 7;
const daysSince = (start) => Math.round((TODAY - Date.parse(start + "T00:00:00Z")) / DAY);

// ---------- storage ----------
const SAMPLES = [
  { name: "Morning run, 20 minutes", committed: true, days: "111111101111110111011" },
  { name: "Read 20 pages", committed: false, days: "111111011101100100010" },
  { name: "No phone after 10 pm", committed: false, days: "110111011111001111100" },
];

function load() {
  try {
    const s = JSON.parse(localStorage.getItem(STORE));
    if (s && Array.isArray(s.habits)) return s;
  } catch (e) { /* storage may be unavailable */ }
  return sampleState();
}
function sampleState() {
  return {
    sample: true,
    habits: SAMPLES.map((h, i) => ({
      id: "s" + i, name: h.name, committed: h.committed,
      start: iso(TODAY - (h.days.length - 1) * DAY), days: h.days,
    })),
  };
}
function save() {
  try { localStorage.setItem(STORE, JSON.stringify(state)); } catch (e) { /* ignore */ }
}
let state = load();

// days string padded/trimmed to today: '1' done, '0' not done
function history(h) {
  const n = daysSince(h.start) + 1;
  if (n <= 0) return "";
  return (h.days || "").padEnd(n, "0").slice(0, n);
}

// ---------- habits tab ----------
const reasonText = {
  rate: (r, p) => `${Math.round(r.value * p.checkpoint)} of the first ${p.checkpoint} days done`,
  lastWeek: (r, p) => (p.checkpoint === 7 ? `${Math.round(r.value * 7)} of the first 7 days` : `${Math.round(r.value * 7)} of days ${p.checkpoint - 6}-${p.checkpoint}`),
  trend: (r) => (r.value > 0.01 ? "picking up since week 1" : r.value < -0.01 ? "slipping since week 1" : "steady since week 1"),
  streak: (r, p) => `streak on day ${p.checkpoint}: ${Math.round(r.value * 7)} days`,
  longest: (r) => `longest streak: ${Math.round(r.value * 7)} days`,
  doubleMiss: (r, p) => `missed two days in a row ${Math.round((r.value * p.checkpoint) / 7)} times`,
  weekendGap: (r) => (r.value > 0.05 ? "weekends slip" : r.value < -0.05 ? "weekends are your best days" : "weekends hold up"),
  committed: (r) => (r.value > 0 ? "you made a commitment" : "no commitment device"),
};

function ring(chance) {
  const r = 34, c = 2 * Math.PI * r;
  const col = chance >= 0.6 ? "var(--green)" : chance >= 0.35 ? "var(--gold)" : "var(--red)";
  return `<svg viewBox="0 0 84 84" class="ring"><circle cx="42" cy="42" r="${r}" class="track"/>
    <circle cx="42" cy="42" r="${r}" stroke="${col}" stroke-dasharray="${(chance * c).toFixed(1)} ${c.toFixed(1)}" transform="rotate(-90 42 42)"/>
    <text x="42" y="49" text-anchor="middle">${Math.round(chance * 100)}%</text></svg>`;
}

function advice(h, hist, p) {
  const n = hist.length;
  const doneToday = hist[n - 1] === "1";
  if (n >= 2 && hist[n - 2] === "0" && !doneToday) return "You missed yesterday. Never miss twice: do a two-minute version today.";
  if (p.chance !== undefined && p.chance < 0.35 && !h.committed) return "Low odds so far. A commitment device (tell a friend, a small bet) changes today-you's payoff.";
  if (p.streak >= 7) return `${p.streak}-day streak. Habits take about two months to feel automatic: keep the chain going.`;
  return doneToday ? "Done today. See you tomorrow." : "Not done yet today.";
}

function renderHabits() {
  $("#todayLabel").textContent = "Today: " + fmt(TODAY, { weekday: "long", month: "long", day: "numeric", year: "numeric" });
  $("#sampleNote").innerHTML = state.sample ? ' · These are sample habits. <button id="clearSample" class="link">Start fresh</button>' : "";
  const list = $("#habitList");
  list.innerHTML = "";
  for (const h of state.habits) {
    const hist = history(h);
    const doneToday = hist.endsWith("1");
    // today only counts once it's done: a day isn't missed until it's over
    const forModel = doneToday ? hist : hist.slice(0, -1);
    const p = JSON.parse(K.predict(forModel, dowMon0(Date.parse(h.start + "T00:00:00Z")), !!h.committed));
    const card = document.createElement("article");
    card.className = "card habit";
    let pred;
    if (p.finished) {
      pred = `<div class="pred"><div class="big">${p.stuck ? "✅ It stuck" : "Week 10 is over"}</div><div class="muted">${p.stuck ? "Done on 5+ days in week 10." : "Fewer than 5 days in week 10: start a new round?"}</div></div>`;
    } else if (p.needMore !== undefined) {
      pred = `<div class="pred"><div class="big">${p.needMore} more day${p.needMore > 1 ? "s" : ""}</div><div class="muted">until the first prediction (day 7)</div></div>`;
    } else {
      const reasons = p.reasons.map((r) =>
        `<li class="${r.push >= 0 ? "up" : "down"}">${r.push >= 0 ? "▲" : "▼"} ${reasonText[r.feature](r, p)}</li>`).join("");
      pred = `<div class="pred">${ring(p.chance)}<div><div class="muted">Chance it's still going in week 10</div>
        <ul class="reasons">${reasons}</ul><div class="muted small">Day-${p.checkpoint} model: reads days 1-${p.checkpoint}${p.checkpoint < 28 ? ` · updates on day ${p.checkpoint + 7}` : ""}</div></div></div>`;
    }
    // grid: one row per week since the start, Monday first
    const startDow = dowMon0(Date.parse(h.start + "T00:00:00Z"));
    let cells = "";
    for (let i = 0; i < startDow; i++) cells += `<span class="cell pad"></span>`;
    for (let i = 0; i < hist.length; i++) {
      const t = Date.parse(h.start + "T00:00:00Z") + i * DAY;
      const cls = hist[i] === "1" ? "done" : i === hist.length - 1 ? "today" : "miss";
      cells += `<button class="cell ${cls}" data-h="${h.id}" data-i="${i}" title="${fmt(t, { weekday: "short", month: "short", day: "numeric" })}">${new Date(t).getUTCDate()}</button>`;
    }
    card.innerHTML = `
      <div class="habit-head"><h3>${escapeHtml(h.name)}</h3>
        ${h.committed ? '<span class="badge">committed</span>' : ""}
        <button class="link del" data-del="${h.id}" aria-label="Delete">✕</button></div>
      <div class="habit-body">${pred}
        <div class="grid-wrap"><div class="dows">${"MTWTFSS".split("").map((d) => `<span>${d}</span>`).join("")}</div>
        <div class="grid">${cells}</div></div></div>
      <div class="habit-foot"><button class="primary today-btn ${doneToday ? "on" : ""}" data-today="${h.id}">${doneToday ? "✓ Done today" : "Mark today done"}</button>
        <span class="muted">Day ${hist.length} · ${advice(h, hist, p)}</span></div>`;
    list.appendChild(card);
  }
}

function escapeHtml(s) {
  return s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

function toggle(id, i) {
  const h = state.habits.find((x) => x.id === id);
  const hist = history(h).split("");
  hist[i] = hist[i] === "1" ? "0" : "1";
  h.days = hist.join("");
  save();
  renderHabits();
}

document.addEventListener("click", (e) => {
  const t = e.target.closest("button");
  if (!t) return;
  if (t.dataset.today) toggle(t.dataset.today, history(state.habits.find((x) => x.id === t.dataset.today)).length - 1);
  else if (t.dataset.h) toggle(t.dataset.h, +t.dataset.i);
  else if (t.dataset.del) {
    state.habits = state.habits.filter((x) => x.id !== t.dataset.del);
    save(); renderHabits();
  } else if (t.id === "clearSample") {
    state = { habits: [] }; save(); renderHabits();
  }
});

$("#addForm").addEventListener("submit", (e) => {
  e.preventDefault();
  const name = $("#newName").value.trim();
  if (!name) return;
  if (state.sample) state = { habits: [] };
  state.habits.push({ id: "h" + Date.now(), name, committed: $("#newCommit").checked, start: iso(TODAY), days: "" });
  $("#newName").value = ""; $("#newCommit").checked = false;
  save(); renderHabits();
});

// ---------- game tab ----------
let seed = +(params.get("seed") || 11);
function renderLife() {
  const beta = +$("#beta").value, stake = +$("#stake").value;
  $("#betaOut").textContent = Math.round(beta * 100) + "%";
  $("#stakeOut").textContent = stake === 0 ? "none" : stake.toFixed(2);
  const life = JSON.parse(K.simulate(beta, stake, seed));
  $("#lifeStrip").innerHTML = life.did.split("").map((d, i) =>
    `<span class="${d === "1" ? "done" : "miss"} ${i >= 63 ? "wk10" : ""}" title="day ${i + 1}"></span>`).join("");
  const W = 700, H = 180, L = 40, B = 150, T = 15;
  const x = (i) => L + (i * (W - L - 10)) / 69;
  const y = (v) => B - v * (B - T);
  let svg = `<line x1="${L}" y1="${B}" x2="${W - 10}" y2="${B}" class="axis"/>`;
  for (const v of [0, 0.5, 1]) svg += `<text x="${L - 6}" y="${y(v) + 4}" text-anchor="end" class="tick">${v}</text>`;
  for (const d of [1, 14, 28, 42, 56, 70]) svg += `<text x="${x(d - 1)}" y="${B + 18}" text-anchor="${d === 70 ? "end" : d === 1 ? "start" : "middle"}" class="tick">day ${d}</text>`;
  svg += `<rect x="${x(63) - 4}" y="${T}" width="${x(69) - x(63) + 8}" height="${B - T}" class="wk10band"/>`;
  svg += `<text x="${x(66)}" y="${T + 12}" text-anchor="middle" class="tick">week 10</text>`;
  svg += `<polyline class="line green" points="${life.strength.map((v, i) => `${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(" ")}"/>`;
  svg += `<text x="${L + 6}" y="${T + 12}" class="legend green">habit strength (how automatic it is)</text>`;
  $("#lifeChart").innerHTML = svg;
  $("#lifeVerdict").innerHTML = `Done on <b>${life.daysDone} of 70</b> days. Still going in week 10: ` +
    (life.stuck ? '<b class="g">yes, it stuck</b>' : '<b class="r">no, it faded</b>');
}

let cohortTimer;
function renderCohort() {
  const stake = +$("#stake").value || 0.25;
  const c = JSON.parse(K.cohort(stake, 300, 1));
  const W = 700, H = 260, L = 50, B = 215, T = 20;
  const x = (b) => L + ((b - 0.3) / 0.7) * (W - L - 20);
  const y = (v) => B - v * (B - T);
  let svg = `<line x1="${L}" y1="${B}" x2="${W - 20}" y2="${B}" class="axis"/>`;
  for (const v of [0, 0.25, 0.5, 0.75, 1]) svg += `<line x1="${L}" x2="${W - 20}" y1="${y(v)}" y2="${y(v)}" class="gridline"/><text x="${L - 8}" y="${y(v) + 4}" text-anchor="end" class="tick">${v * 100}%</text>`;
  c.beta.forEach((b) => (svg += `<text x="${x(b)}" y="${B + 18}" text-anchor="middle" class="tick">${Math.round(b * 100)}%</text>`));
  svg += `<text x="${(L + W) / 2}" y="${B + 38}" text-anchor="middle" class="tick">how much today-you counts the future</text>`;
  const line = (vals, cls) => `<polyline class="line ${cls}" points="${vals.map((v, i) => `${x(c.beta[i])},${y(v)}`).join(" ")}"/>` +
    vals.map((v, i) => `<circle cx="${x(c.beta[i])}" cy="${y(v)}" r="4" class="dot ${cls}"/>`).join("");
  svg += line(c.without, "red") + line(c.with, "gold");
  svg += `<text x="${L + 10}" y="${T + 14}" class="legend gold">with a commitment stake of ${stake.toFixed(2)}</text>`;
  svg += `<text x="${L + 10}" y="${T + 34}" class="legend red">no commitment</text>`;
  $("#cohortChart").innerHTML = svg;
}

$("#beta").addEventListener("input", renderLife);
$("#stake").addEventListener("input", () => { renderLife(); clearTimeout(cohortTimer); cohortTimer = setTimeout(renderCohort, 150); });
$("#newPerson").addEventListener("click", () => { seed++; renderLife(); });

// ---------- how tab ----------
async function renderHow() {
  const res = await fetch("results.json").then((r) => r.json());
  $("#nTrain").textContent = res.data.train.toLocaleString("en-US");
  $("#nTest").textContent = res.data.test.toLocaleString("en-US");
  const pct = (v) => (v * 100).toFixed(1) + "%";
  let t = `<table><thead><tr><th>Checkpoint</th><th>Model AUC</th><th>Baseline AUC<br><span class="muted">days done so far</span></th><th>Model accuracy</th><th>Baseline rule</th><th>AUC, harder world</th></tr></thead><tbody>`;
  for (const c of res.checkpoints) {
    t += `<tr><td>day ${c.day}</td><td><b>${c.test.model.auc.toFixed(3)}</b></td><td>${c.test.rate_rule.auc.toFixed(3)}</td>
      <td><b>${pct(c.test.model.accuracy)}</b></td><td>${pct(c.test.rate_rule.accuracy)}</td><td>${c.shift.model.auc.toFixed(3)}</td></tr>`;
  }
  t += `</tbody></table><p class="muted small">Held-out test: ${res.data.test.toLocaleString("en-US")} simulated people. ${pct(res.data.base_rate_test)} of their habits stuck, so always guessing "won't stick" scores ${pct(res.checkpoints[0].test.majority.accuracy)}. AUC: the chance a habit that stuck gets a higher score than one that didn't (0.5 = coin flip).</p>`;
  $("#resultsTable").innerHTML = t;
  let cal = `<table><thead><tr><th>Model said</th><th>Habits</th><th>Average prediction</th><th>Actually stuck</th></tr></thead><tbody>`;
  for (const b of res.calibration_day21) cal += `<tr><td>${Math.round(b.from * 100)}-${Math.round(b.to * 100)}%</td><td>${b.n}</td><td>${pct(b.predicted)}</td><td>${pct(b.actual)}</td></tr>`;
  $("#calTable").innerHTML = cal + `</tbody></table><p class="muted small">Day-21 model on the test set. Well calibrated here, but only because the test people come from the same simulator.</p>`;
}

$("#retrain").addEventListener("click", () => {
  $("#retrainOut").textContent = "Training…";
  setTimeout(() => {
    const t0 = performance.now();
    const r = JSON.parse(K.trainAgain(4000, Math.floor(Math.random() * 1e6)));
    const ms = Math.round(performance.now() - t0);
    $("#retrainOut").innerHTML = `Trained on ${r.train.toLocaleString("en-US")} new people and tested on ${r.test.toLocaleString("en-US")} more in <b>${ms} ms</b>: ` +
      `AUC <b>${r.auc.toFixed(3)}</b> (baseline ${r.baselineAuc.toFixed(3)}), accuracy <b>${(r.accuracy * 100).toFixed(1)}%</b>.`;
  }, 30);
});

// ---------- tabs ----------
function show(tab) {
  document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
  document.querySelectorAll(".panel").forEach((p) => (p.hidden = p.id !== tab));
  if (tab === "game" && !$("#lifeStrip").innerHTML) { renderLife(); renderCohort(); }
  if (tab === "how" && !$("#resultsTable").innerHTML) renderHow();
}
document.querySelectorAll(".tab").forEach((b) => b.addEventListener("click", () => show(b.dataset.tab)));

$("#loading").remove();
renderHabits();
show(params.get("tab") || "habits");
document.body.dataset.ready = "1";

if ("serviceWorker" in navigator && location.protocol !== "file:") {
  navigator.serviceWorker.register("sw.js").catch(() => {});
}
