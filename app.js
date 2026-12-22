// Hindu Calendar: the page. Every calendar fact comes from the Java engine (compiled to JavaScript
// by TeaVM), through one function: window.panchangDay(y, m, d, localMidnightMs, lat, lon) -> JSON.
// This file only handles cities, time zones and drawing.

const CITIES = [
  { id: "delhi", name: "New Delhi", lat: 28.6139, lon: 77.2090, tz: "Asia/Kolkata" },
  { id: "mumbai", name: "Mumbai", lat: 19.0760, lon: 72.8777, tz: "Asia/Kolkata" },
  { id: "hyderabad", name: "Hyderabad", lat: 17.3850, lon: 78.4867, tz: "Asia/Kolkata" },
  { id: "bengaluru", name: "Bengaluru", lat: 12.9716, lon: 77.5946, tz: "Asia/Kolkata" },
  { id: "chennai", name: "Chennai", lat: 13.0827, lon: 80.2707, tz: "Asia/Kolkata" },
  { id: "kolkata", name: "Kolkata", lat: 22.5726, lon: 88.3639, tz: "Asia/Kolkata" },
  { id: "varanasi", name: "Varanasi", lat: 25.3176, lon: 82.9739, tz: "Asia/Kolkata" },
  { id: "kathmandu", name: "Kathmandu", lat: 27.7172, lon: 85.3240, tz: "Asia/Kathmandu" },
  { id: "chicago", name: "Chicago", lat: 41.8781, lon: -87.6298, tz: "America/Chicago" },
  { id: "newyork", name: "New York", lat: 40.7128, lon: -74.0060, tz: "America/New_York" },
  { id: "dallas", name: "Dallas", lat: 32.7767, lon: -96.7970, tz: "America/Chicago" },
  { id: "bayarea", name: "San Francisco Bay Area", lat: 37.5485, lon: -121.9886, tz: "America/Los_Angeles" },
  { id: "toronto", name: "Toronto", lat: 43.6532, lon: -79.3832, tz: "America/Toronto" },
  { id: "london", name: "London", lat: 51.5072, lon: -0.1276, tz: "Europe/London" },
  { id: "dubai", name: "Dubai", lat: 25.2048, lon: 55.2708, tz: "Asia/Dubai" },
  { id: "singapore", name: "Singapore", lat: 1.3521, lon: 103.8198, tz: "Asia/Singapore" },
  { id: "sydney", name: "Sydney", lat: -33.8688, lon: 151.2093, tz: "Australia/Sydney" },
];

const $ = (s) => document.querySelector(s);
const params = new URLSearchParams(location.search);
const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];

let city = CITIES[0];
let selected = null; // {y, m, d}
let viewY, viewM;
const cache = new Map();

function store(key, value) {
  try { localStorage.setItem(key, value); } catch { /* storage unavailable */ }
}
function load(key) {
  try { return localStorage.getItem(key); } catch { return null; }
}

// ---------- time zones ----------
function offsetMinutes(utcMs, tz) {
  const p = {};
  for (const part of new Intl.DateTimeFormat("en-US", {
    timeZone: tz, hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", minute: "2-digit", second: "2-digit",
  }).formatToParts(new Date(utcMs))) p[part.type] = part.value;
  const asUtc = Date.UTC(+p.year, +p.month - 1, +p.day, +p.hour % 24, +p.minute, +p.second);
  return Math.round((asUtc - utcMs) / 60000);
}

function localMidnight(y, m, d, tz) {
  const guess = Date.UTC(y, m - 1, d);
  let t = guess - offsetMinutes(guess, tz) * 60000;
  t = guess - offsetMinutes(t, tz) * 60000;
  return t;
}

function todayIn(tz) {
  const p = {};
  for (const part of new Intl.DateTimeFormat("en-US", { timeZone: tz, year: "numeric", month: "2-digit", day: "2-digit" })
    .formatToParts(new Date())) p[part.type] = part.value;
  return { y: +p.year, m: +p.month, d: +p.day };
}

function fmtTime(ms, ref) {
  const t = new Intl.DateTimeFormat("en-US", { timeZone: city.tz, hour: "numeric", minute: "2-digit" }).format(new Date(ms));
  if (!ref) return t;
  const dayOf = (x) => new Intl.DateTimeFormat("en-CA", { timeZone: city.tz }).format(new Date(x));
  return dayOf(ms) === dayOf(ref) ? t : `${t}, ${new Intl.DateTimeFormat("en-US", { timeZone: city.tz, weekday: "short" }).format(new Date(ms))}`;
}

const key = (o) => `${o.y}-${String(o.m).padStart(2, "0")}-${String(o.d).padStart(2, "0")}`;
const addDays = (o, n) => { const t = new Date(Date.UTC(o.y, o.m - 1, o.d + n)); return { y: t.getUTCFullYear(), m: t.getUTCMonth() + 1, d: t.getUTCDate() }; };
const daysInMonth = (y, m) => new Date(Date.UTC(y, m, 0)).getUTCDate();

// ---------- the Java engine ----------
function day(o) {
  const k = `${city.id}|${key(o)}`;
  if (!cache.has(k)) {
    const json = window.panchangDay(o.y, o.m, o.d, localMidnight(o.y, o.m, o.d, city.tz), city.lat, city.lon);
    cache.set(k, JSON.parse(json));
  }
  return cache.get(k);
}

// ---------- drawing ----------
function moonSvg(tithi, size, cls) {
  const e = ((tithi - 0.5) * 12) * Math.PI / 180; // elongation in the middle of the tithi
  const r = 10, c = 12;
  const k = Math.cos(e); // terminator ellipse: +1 new, -1 full
  const waxing = tithi <= 15;
  const rx = Math.abs(k) * r;
  // lit part: the outer semicircle on the lit side, closed by the terminator
  const sweepOuter = waxing ? 1 : 0;
  const sweepInner = (k > 0) === waxing ? 0 : 1;
  const lit = `M ${c} ${c - r} A ${r} ${r} 0 0 ${sweepOuter} ${c} ${c + r} A ${rx} ${r} 0 0 ${sweepInner} ${c} ${c - r} Z`;
  return `<svg class="${cls}" width="${size}" height="${size}" viewBox="0 0 24 24" aria-hidden="true">
    <circle cx="${c}" cy="${c}" r="${r}" fill="#3b3346"/>
    <path d="${lit}" fill="#f6e7b0"/>
    <circle cx="${c}" cy="${c}" r="${r}" fill="none" stroke="#00000022"/></svg>`;
}

function renderToday() {
  const p = day(selected);
  const isToday = key(selected) === key(todayIn(city.tz));
  const greg = new Date(Date.UTC(selected.y, selected.m - 1, selected.d));
  const gregText = `${p.weekday}, ${MONTHS[greg.getUTCMonth()]} ${selected.d}, ${selected.y}`;
  const fests = p.festivals.length ? `<div class="fest-banner">🪔 ${p.festivals.join(" · ")}</div>` : "";
  const obs = p.observance && !p.festivals.length ? `<div class="fest-banner" style="background:#eef7f0;border-color:#bfe0c9;color:#205c38">${p.observance}</div>` : "";
  $("#today").innerHTML = `
    <div class="date">
      ${moonSvg(p.tithiNumber, 74, "moonbig")}
      <div>
        <div class="greg">${isToday ? "Today · " : ""}${gregText}</div>
        <div class="big">${p.paksha} ${p.tithi}</div>
        <div class="lunar">${p.monthPurnimanta} month${p.monthPurnimanta !== p.month ? ` <span class="muted small">(${p.month} amanta)</span>` : ""}</div>
      </div>
    </div>
    ${fests}${obs}
    <div class="limbs">
      <div class="limb"><div class="k">Tithi</div><div class="v">${p.paksha} ${p.tithi}</div><div class="t">until ${fmtTime(p.tithiEnds, p.sunrise)}</div></div>
      <div class="limb"><div class="k">Nakshatra</div><div class="v">${p.nakshatra}</div><div class="t">until ${fmtTime(p.nakshatraEnds, p.sunrise)}</div></div>
      <div class="limb"><div class="k">Yoga</div><div class="v">${p.yoga}</div><div class="t">until ${fmtTime(p.yogaEnds, p.sunrise)}</div></div>
      <div class="limb"><div class="k">Karana</div><div class="v">${p.karana}</div><div class="t">at sunrise</div></div>
      <div class="limb"><div class="k">Vara</div><div class="v">${p.vara}</div><div class="t">${p.weekday}</div></div>
      <div class="limb"><div class="k">Moon sign</div><div class="v">${p.moonRashi}</div><div class="t">Sun in ${p.sunRashi}</div></div>
    </div>
    <div class="sunrow"><span>🌅 Sunrise <b>${fmtTime(p.sunrise)}</b></span><span>🌇 Sunset <b>${fmtTime(p.sunset)}</b></span></div>
    <div class="samvat">Vikram Samvat ${p.vikramSamvat} · Shaka ${p.shakaSamvat} · ${city.name}</div>`;
}

function renderMonth() {
  $("#month-title").textContent = `${MONTHS[viewM - 1]} ${viewY}`;
  const first = day({ y: viewY, m: viewM, d: 1 });
  const last = day({ y: viewY, m: viewM, d: daysInMonth(viewY, viewM) });
  const names = [...new Set([first.monthPurnimanta, last.monthPurnimanta])];
  $("#month-sub").textContent = `${names.join(" – ")} · Vikram Samvat ${last.vikramSamvat}`;
  const startDow = new Date(Date.UTC(viewY, viewM - 1, 1)).getUTCDay();
  const today = key(todayIn(city.tz));
  let html = "";
  for (let i = 0; i < startDow; i++) html += `<div class="cell empty"></div>`;
  for (let d = 1; d <= daysInMonth(viewY, viewM); d++) {
    const o = { y: viewY, m: viewM, d };
    const p = day(o);
    const cls = ["cell"];
    if (p.festivals.length) cls.push("festival");
    if (p.observance === "Ekadashi") cls.push("ekadashi");
    if (key(o) === today) cls.push("today-cell");
    if (selected && key(o) === key(selected)) cls.push("selected");
    const label = p.festivals.length ? p.festivals[0].replace(/ \(.*\)/, "") : "";
    html += `<button class="${cls.join(" ")}" data-d="${d}" title="${p.paksha} ${p.tithi}${p.festivals.length ? " · " + p.festivals.join(", ") : ""}">
      <span class="n">${d}${moonSvg(p.tithiNumber, 15, "moonsm")}</span>
      <span class="ti">${p.paksha[0]} ${p.tithi}</span>
      ${label ? `<span class="fe">${label}</span>` : ""}</button>`;
  }
  $("#grid").innerHTML = html;
  for (const b of document.querySelectorAll(".cell[data-d]")) {
    b.addEventListener("click", () => { selected = { y: viewY, m: viewM, d: +b.dataset.d }; renderToday(); renderMonth(); });
  }
}

let upcomingRun = 0;
function renderUpcoming() {
  const run = ++upcomingRun;
  const start = todayIn(city.tz);
  const list = $("#upcoming");
  list.innerHTML = "";
  $("#upcoming-note").textContent = "Looking ahead…";
  let i = 0;
  const DAYS = 180;
  const step = () => {
    if (run !== upcomingRun) return;
    for (let n = 0; n < 12 && i < DAYS; n++, i++) {
      const o = addDays(start, i);
      for (const f of day(o).festivals) {
        const li = document.createElement("li");
        const when = new Date(Date.UTC(o.y, o.m - 1, o.d)).toLocaleDateString("en-US", { timeZone: "UTC", month: "short", day: "numeric", weekday: "short" });
        li.innerHTML = `<span class="when">${when}</span><span>${f}</span><span class="in">${i === 0 ? "today" : i === 1 ? "tomorrow" : `in ${i} days`}</span>`;
        li.addEventListener("click", () => { selected = o; viewY = o.y; viewM = o.m; renderToday(); renderMonth(); window.scrollTo({ top: 0, behavior: "smooth" }); });
        list.appendChild(li);
      }
    }
    if (i < DAYS) setTimeout(step, 0);
    else $("#upcoming-note").textContent = `Next 6 months for ${city.name}. Dates follow common rules; regional traditions can differ by a day.`;
  };
  step();
}

function renderAll() {
  renderToday();
  renderMonth();
  renderUpcoming();
}

// ---------- start ----------
function init() {
  const sel = $("#city");
  sel.innerHTML = CITIES.map((c) => `<option value="${c.id}">${c.name}</option>`).join("") + `<option value="here">📍 My location</option>`;
  const wanted = params.get("city") || load("panchang-city") || "delhi";
  city = CITIES.find((c) => c.id === wanted) || CITIES[0];
  sel.value = city.id;
  sel.addEventListener("change", () => {
    if (sel.value === "here") {
      if (!navigator.geolocation) { sel.value = city.id; return; }
      navigator.geolocation.getCurrentPosition((pos) => {
        city = { id: "here", name: "My location", lat: pos.coords.latitude, lon: pos.coords.longitude, tz: Intl.DateTimeFormat().resolvedOptions().timeZone };
        selected = todayIn(city.tz); viewY = selected.y; viewM = selected.m; renderAll();
      }, () => { sel.value = city.id; });
      return;
    }
    city = CITIES.find((c) => c.id === sel.value);
    store("panchang-city", city.id);
    selected = todayIn(city.tz); viewY = selected.y; viewM = selected.m;
    renderAll();
  });
  const dateParam = params.get("date");
  selected = dateParam ? { y: +dateParam.slice(0, 4), m: +dateParam.slice(5, 7), d: +dateParam.slice(8, 10) } : todayIn(city.tz);
  viewY = selected.y; viewM = selected.m;
  $("#prev").addEventListener("click", () => { viewM--; if (viewM < 1) { viewM = 12; viewY--; } renderMonth(); });
  $("#next").addEventListener("click", () => { viewM++; if (viewM > 12) { viewM = 1; viewY++; } renderMonth(); });
  $("#go-today").addEventListener("click", () => { selected = todayIn(city.tz); viewY = selected.y; viewM = selected.m; renderToday(); renderMonth(); });
  $("#loading").hidden = true;
  $("#app").hidden = false;
  renderAll();
}

// Called when the TeaVM output has loaded: run its main(), which publishes window.panchangDay.
window.startJava = async function startJava() {
  try {
    if (!window.panchangDay && typeof window.main === "function") window.main();
    if (!window.panchangDay) {
      const mod = await import("./js/panchang.js");
      if (typeof mod.main === "function") mod.main();
    }
    if (!window.panchangDay) throw new Error("the Java engine did not start");
    init();
  } catch (err) {
    console.error(err);
    $("#loading").innerHTML = `<p><b>Sorry, the calendar couldn't start in this browser.</b></p><p class="muted">${err}</p>`;
  }
};

if ("serviceWorker" in navigator && !window.Capacitor && location.protocol === "https:") {
  navigator.serviceWorker.register("sw.js").catch(() => {});
}
