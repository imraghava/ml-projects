'use strict';
const $ = (id) => document.getElementById(id);
const COLORS = { jpg: '#e8833a', png: '#f2c14e', gif: '#c9a227', bmp: '#a3722d', pdf: '#e05b5b', zip: '#8e6bd8', gz: '#b18cf0',
  wav: '#3fb8c9', elf: '#7d8796', txt: '#5aa9f0', html: '#3d7be0', json: '#36c5a0', csv: '#7fd17a', xml: '#2f9e6e', unknown: '#2a3350' };
let NAMES = {};
const pct = (v) => `${(v * 100).toFixed(0)}%`;

document.querySelectorAll('nav button').forEach((b) => b.addEventListener('click', () => {
  document.querySelectorAll('nav button').forEach((x) => x.setAttribute('aria-selected', String(x === b)));
  document.querySelectorAll('.tab').forEach((t) => { t.hidden = t.id !== `tab-${b.dataset.tab}`; });
}));

function detail(el, r, extra = '') {
  const top = r.top.map((t) => `<div class="row"><span>${NAMES[t.type] || t.type}</span><div class="track"><div class="fill" style="width:${(t.p * 100).toFixed(1)}%;background:${COLORS[t.type]}"></div><span class="num">${pct(t.p)}</span></div></div>`).join('');
  el.innerHTML = `<h3>Block ${r.block}${r.offset !== undefined ? ` · offset ${r.offset.toLocaleString()}` : ''}</h3>
    ${extra}<p>The model says <b>${NAMES[r.type]}</b> (${pct(r.confidence)} sure). Entropy ${r.entropy.toFixed(2)} bits per byte (8 = looks random).
    A magic-number check says: <b>${r.magic === 'unknown' ? 'no idea' : NAMES[r.magic]}</b>.</p><div class="bars">${top}</div>`;
}

async function evidence() {
  $('ev-run').disabled = true;
  const res = await fetch('api/evidence').then((r) => r.json());
  const map = $('ev-map');
  map.className = 'map ev';
  map.innerHTML = '';
  res.rows.forEach((r) => {
    const pair = document.createElement('div');
    pair.className = 'pair';
    pair.innerHTML = `<div class="blk" title="actual: ${NAMES[r.actual]}" style="background:${COLORS[r.actual]}"></div><div class="blk ${r.type === r.actual ? '' : 'wrong'}" title="model: ${NAMES[r.type]}" style="background:${COLORS[r.type]}"></div>`;
    pair.addEventListener('click', () => {
      map.querySelectorAll('.sel').forEach((x) => x.classList.remove('sel'));
      pair.querySelectorAll('.blk').forEach((x) => x.classList.add('sel'));
      detail($('ev-detail'), r, `<p>Really: <b>${NAMES[r.actual]}</b> (from test file ${r.file}). ${r.type === r.actual ? '✅ The model got it.' : '❌ The model got this one wrong.'}</p>`);
    });
    map.appendChild(pair);
  });
  $('ev-score').textContent = `Model: ${res.right} of ${res.blocks} right · magic-number check: ${res.magic_right} of ${res.blocks}`;
  document.body.dataset.evidence = String(res.right);
  $('ev-run').disabled = false;
}

async function scan(file) {
  $('scan-status').textContent = `Reading ${file.name}…`;
  const fd = new FormData();
  fd.append('file', file);
  const r = await fetch('api/scan', { method: 'POST', body: fd });
  const res = await r.json();
  if (!r.ok) { $('scan-status').textContent = res.error || 'error'; return; }
  $('scan-status').textContent = '';
  const top = res.counts.slice(0, 6).map((c) => `<div class="row"><span>${c.name}</span><div class="track"><div class="fill" style="width:${(100 * c.blocks / res.blocks_scanned).toFixed(1)}%;background:${COLORS[c.type]}"></div><span class="num">${c.blocks} blocks</span></div></div>`).join('');
  $('scan-summary').innerHTML = `<h3>${res.file}: ${res.bytes.toLocaleString()} bytes, ${res.blocks_total.toLocaleString()} blocks${res.step > 1 ? ` (every ${res.step}th shown)` : ''}</h3>
    <p>Most blocks look like <b>${res.counts[0].name}</b>. Files that hold other files (a Word document is a ZIP, a PDF holds images and compressed text) show a mix.</p><div class="bars">${top}</div>`;
  const map = $('scan-map');
  map.className = 'map';
  map.innerHTML = '';
  res.rows.forEach((row) => {
    const b = document.createElement('div');
    b.className = 'blk';
    b.style.background = COLORS[row.type];
    b.style.opacity = String(0.45 + 0.55 * row.confidence);
    b.title = `${NAMES[row.type]} ${pct(row.confidence)}`;
    b.addEventListener('click', () => { map.querySelectorAll('.sel').forEach((x) => x.classList.remove('sel')); b.classList.add('sel'); detail($('scan-detail'), row); });
    map.appendChild(b);
  });
  document.body.dataset.scanned = String(res.blocks_scanned);
}

function resultsHtml(R) {
  const T = R.test;
  const bars = T.methods.map((m, i) => `<div class="row"><span>${m.method}</span><div class="track"><div class="fill" style="width:${m.accuracy}%;background:${i === T.methods.length - 1 ? 'var(--accent)' : '#4a5a80'}"></div><span class="num">${m.accuracy.toFixed(1)}%</span></div></div>`).join('');
  const per = T.per_type.map((t) => `<tr><td><i style="display:inline-block;width:10px;height:10px;border-radius:2px;background:${COLORS[t.type]}"></i> ${t.name}</td><td class="n">${t.precision.toFixed(1)}%</td><td class="n">${t.recall.toFixed(1)}%</td><td class="n">${t.entropy_rule_recall.toFixed(1)}%</td><td>${t.most_confused_with ? NAMES[t.most_confused_with] : ''}</td></tr>`).join('');
  const types = T.per_type.map((t) => t.type);
  const n = {};
  T.confusion.forEach((c) => { n[c.actual] = (n[c.actual] || 0) + c.count; });
  const cm = `<table><tr><th>actual ↓ / model →</th>${types.map((t) => `<th>${t}</th>`).join('')}</tr>${types.map((a) => `<tr><th>${a}</th>${types.map((p) => {
    const c = T.confusion.find((x) => x.actual === a && x.predicted === p).count;
    const s = c / n[a];
    return `<td style="background:rgba(${a === p ? '54,197,160' : '239,106,91'},${Math.min(1, s * 1.4).toFixed(2)})">${c || ''}</td>`;
  }).join('')}</tr>`).join('')}</table>`;
  return `<div class="card"><h3>Measured honestly</h3>
    <p>${R.data.test_blocks.toLocaleString()} test blocks from ${(R.data.test_blocks / R.data.blocks_per_file).toLocaleString()} files the model never saw. Every block comes from the middle of its file. ${R.data.types} types, so guessing gets ${T.chance}%.</p>
    <div class="bars">${bars}</div>
    <p class="small muted">Model chosen on separate validation files: ${R.chosen}. Right type in its top two guesses: ${T.top2_accuracy}%. ${R.speed.ms_per_block} ms per block.</p></div>
    <div class="card"><h3>Per file type</h3><table><tr><th>Type</th><th class="n">Precision</th><th class="n">Recall</th><th class="n">Entropy rule recall</th><th>Most often mistaken for</th></tr>${per}</table></div>
    <div class="card cm"><h3>Confusion matrix (test blocks)</h3>${cm}<p class="small muted">Compressed formats (ZIP, Gzip, PNG and PDF all use the same Deflate compression) are the hard ones: their blocks look like random bytes.</p></div>
    <div class="card"><h3>Interactive dashboard</h3><p>The same results as a Tableau dashboard: <a href="https://public.tableau.com/app/profile/raghava">public.tableau.com/app/profile/raghava</a></p></div>`;
}

async function start() {
  try {
    const info = await fetch('api/info').then((r) => r.json());
    info.types.forEach((t) => { NAMES[t.id] = t.name; });
    NAMES.unknown = 'unknown';
    $('legend').innerHTML = info.types.map((t) => `<span><i style="background:${COLORS[t.id]}"></i>${t.name}</span>`).join('');
    $('status').textContent = 'Ready. The ML.NET model runs on the server; your files are never stored.';
    document.body.dataset.ready = '1';
  } catch (e) {
    $('status').textContent = `Could not reach the server: ${e.message}`;
    $('status').className = 'err';
    return;
  }
  $('ev-run').addEventListener('click', evidence);
  $('file').addEventListener('change', (e) => { if (e.target.files[0]) scan(e.target.files[0]); });
  fetch('results.json').then((r) => r.json()).then((R) => { $('results').innerHTML = resultsHtml(R); document.body.dataset.results = '1'; }).catch(() => {});
  evidence();
}
start();
if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(() => {});
