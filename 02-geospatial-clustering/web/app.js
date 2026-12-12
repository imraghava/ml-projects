const PALETTE = ["#3b82f6", "#f59e0b", "#22c55e", "#ef4444", "#a78bfa", "#06b6d4", "#ec4899", "#84cc16", "#f97316",
  "#14b8a6", "#818cf8", "#eab308", "#0ea5e9", "#d946ef", "#4ade80", "#facc15"];
const R = 6371.0088;
const $ = (id) => document.getElementById(id);

const haversine = (a, b) => {
  const [p1, p2] = [a[4], b[4]].map((d) => (d * Math.PI) / 180);
  const dphi = p2 - p1, dl = ((b[5] - a[5]) * Math.PI) / 180;
  const h = Math.sin(dphi / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(Math.min(1, h)));
};
const naive = (a, b) => 111.195 * Math.hypot(b[4] - a[4], b[5] - a[5]);

const MODES = {
  sphere: "Hubs: K-means on the sphere ✓",
  naive: "Hubs: K-means on raw degrees ✗",
  dbscan: "Metro clusters: DBSCAN (haversine, 40 km)",
};

let D, mode = "sphere", pts = [], picked = [], view;

function project(lat, lon) {
  const x = (lon > 0 ? lon - 360 : lon) * Math.cos((38 * Math.PI) / 180);
  return [x, lat];
}

function fit(canvas) {
  // Fit to airports west of Greenwich (all 50 states); the 3 far-Pacific islands fall just off-canvas.
  const xy = D.airports.filter((a) => a[5] < 0).map((a) => project(a[4], a[5]));
  const xs = xy.map((p) => p[0]), ys = xy.map((p) => p[1]);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const pad = 40, s = Math.min((canvas.width - 2 * pad) / (x1 - x0), (canvas.height - 2 * pad) / (y1 - y0));
  const ox = (canvas.width - (x1 - x0) * s) / 2, oy = (canvas.height - (y1 - y0) * s) / 2;
  view = (lat, lon) => { const [x, y] = project(lat, lon); return [ox + (x - x0) * s, canvas.height - (oy + (y - y0) * s)]; };
  pts = D.airports.map((a) => view(a[4], a[5]));
}

function draw() {
  const c = $("map"), g = c.getContext("2d");
  g.clearRect(0, 0, c.width, c.height);
  const m = D.methods[mode];
  D.airports.forEach((a, i) => {
    const lab = m.labels[i];
    g.fillStyle = lab < 0 ? "#334155" : PALETTE[lab % PALETTE.length];
    g.globalAlpha = lab < 0 ? 0.6 : 0.95;
    g.beginPath();
    g.arc(pts[i][0], pts[i][1], lab < 0 ? 2.2 : 3.2, 0, 2 * Math.PI);
    g.fill();
  });
  g.globalAlpha = 1;
  if (m.hubs) {
    m.hubs.forEach(([lat, lon], k) => {
      const [x, y] = view(lat, lon);
      star(g, x, y, 15, PALETTE[k % PALETTE.length]);
    });
  }
  if (picked.length) {
    const [a, b] = picked.map((i) => pts[i]);
    g.strokeStyle = "#fff"; g.lineWidth = 3;
    if (b) { g.beginPath(); g.moveTo(...a); g.lineTo(...b); g.stroke(); }
    picked.forEach((i) => { g.beginPath(); g.arc(...pts[i], 9, 0, 2 * Math.PI); g.stroke(); });
  }
}

function star(g, x, y, r, fill) {
  g.beginPath();
  for (let i = 0; i < 10; i++) {
    const ang = -Math.PI / 2 + (i * Math.PI) / 5, rr = i % 2 ? r * 0.45 : r;
    g.lineTo(x + rr * Math.cos(ang), y + rr * Math.sin(ang));
  }
  g.closePath(); g.fillStyle = fill; g.fill(); g.strokeStyle = "#fff"; g.lineWidth = 2.5; g.stroke();
}

function stats() {
  const m = D.methods[mode], s = m.stats;
  if (mode === "dbscan") {
    $("s1").innerHTML = `<b>${s.clusters}</b><span>dense metro clusters found (radius 40 km, ≥ 6 airports)</span>`;
    $("s2").innerHTML = `<b>${s.noise_pct}%</b><span>isolated airports (grey): not part of any metro</span>`;
  } else {
    $("s1").innerHTML = `<b>${Math.round(s.mean_km)} km</b><span>mean true distance from an airport to its hub</span>`;
    $("s2").innerHTML = `<b>${s.within_300km_pct}%</b><span>of airports within 300 km of their hub (p95 ${Math.round(s.p95_km)} km)</span>`;
  }
  $("s3").innerHTML = `<b>${D.nearest_neighbour_wrong_pct.Alaska}%</b><span>of Alaskan airports get the wrong "nearest airport" with flat-degree distance (${D.nearest_neighbour_wrong_pct.overall_pct}% overall)</span>`;
}

function nearest(x, y) {
  let best = -1, bd = 1e9;
  pts.forEach(([px, py], i) => { const d = (px - x) ** 2 + (py - y) ** 2; if (d < bd) { bd = d; best = i; } });
  return bd < 400 ? best : -1;
}

function canvasXY(e) {
  const c = $("map"), r = c.getBoundingClientRect();
  return [((e.clientX - r.left) * c.width) / r.width, ((e.clientY - r.top) * c.height) / r.height];
}

function label(a) { return `<b>${a[0]}</b> ${a[1]}<br><span class="muted">${a[2]}, ${a[3]}</span>`; }

function onMove(e) {
  const i = nearest(...canvasXY(e)), tip = $("tip");
  if (i < 0) { tip.style.display = "none"; return; }
  const a = D.airports[i], m = D.methods[mode];
  const extra = m.dist_km ? `<br>${m.dist_km[i]} km to its hub` : m.labels[i] < 0 ? "<br>isolated (noise)" : `<br>metro cluster #${m.labels[i]}`;
  tip.innerHTML = label(a) + extra;
  tip.style.display = "block"; tip.style.left = e.clientX + 14 + "px"; tip.style.top = e.clientY + 14 + "px";
}

function onClick(e) {
  const i = nearest(...canvasXY(e));
  if (i < 0) return;
  picked = picked.length === 2 ? [i] : [...picked, i];
  const [a, b] = picked.map((k) => D.airports[k]);
  if (!b) {
    $("check").innerHTML = `${label(a)}<br><span class="muted">…now click a second airport</span>`;
  } else {
    const t = haversine(a, b), n = naive(a, b), err = ((n - t) / t) * 100;
    $("check").innerHTML = `${a[0]} → ${b[0]}<div class="big">${Math.round(t).toLocaleString()} km true</div>
      flat degrees say <b>${Math.round(n).toLocaleString()} km</b>
      (<b style="color:${Math.abs(err) > 10 ? "#ef4444" : "#22c55e"}">${err >= 0 ? "+" : ""}${err.toFixed(0)}%</b>)`;
  }
  draw();
}

async function main() {
  D = await (await fetch("data.json")).json();
  Object.entries(MODES).forEach(([k, txt]) => {
    const b = document.createElement("button");
    b.textContent = txt; b.dataset.mode = k; b.className = k === mode ? "on" : "";
    b.onclick = () => { mode = k; document.querySelectorAll("#modes button").forEach((x) => x.classList.toggle("on", x.dataset.mode === k)); draw(); stats(); };
    $("modes").appendChild(b);
  });
  $("nnAll").textContent = D.nearest_neighbour_wrong_pct.overall_pct + "%";
  $("nnAk").textContent = D.nearest_neighbour_wrong_pct.Alaska + "%";
  fit($("map")); draw(); stats();
  window.__map = { airports: D.airports, point: (i) => pts[i] }; // used by the automated UI test
  $("map").addEventListener("mousemove", onMove);
  $("map").addEventListener("mouseleave", () => ($("tip").style.display = "none"));
  $("map").addEventListener("click", onClick);
}
main();
