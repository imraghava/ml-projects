// The page: sends JSON requests to PHP (running in a Web Worker with php-wasm) and draws the answers.
// All the economics and the learning are PHP (../lib/PriceWar/); this file only draws charts and buttons.

const $ = (s) => document.querySelector(s);
const BASE = new URL('./', location.href).href;
const worker = new Worker(new URL('./worker.js', import.meta.url), { type: 'module' });
let nextId = 1;
const waiting = new Map();
worker.onmessage = (e) => {
  const { id, result, error } = e.data;
  const w = waiting.get(id);
  waiting.delete(id);
  if (error) w.reject(new Error(error));
  else w.resolve(result);
};
const rpc = (type, req) => new Promise((resolve, reject) => {
  const id = nextId++;
  waiting.set(id, { resolve, reject });
  worker.postMessage({ id, type, req, base: BASE });
});
const php = (req) => rpc('call', req);

const CSS = getComputedStyle(document.documentElement);
const C = (n) => CSS.getPropertyValue(n).trim();
const COL = { a: C('--blue'), b: C('--accent'), nash: C('--red'), mono: C('--green'), grid: C('--line'), muted: C('--muted'), text: C('--text') };
const money = (x) => `$${x.toFixed(2)}`;
const per100 = (x) => x * 100;

let M = null; // market summary
let R = null; // results.json
let AG = null; // shipped trained pairs
let trained = null; // the session trained on this page
const body = document.body;

// ---------- tabs
document.querySelectorAll('nav button').forEach((b) => b.addEventListener('click', () => showTab(b.dataset.tab)));
function showTab(name) {
  document.querySelectorAll('nav button').forEach((b) => b.setAttribute('aria-selected', String(b.dataset.tab === name)));
  document.querySelectorAll('.tab').forEach((t) => { t.hidden = t.id !== `tab-${name}`; });
  if (name === 'cut') drawCut(currentCut(), 99);
  if (name === 'play') drawPlay();
}

// ---------- a small line chart on canvas
function chart(canvas, { series, xMin, xMax, yMin, yMax, xLabel, xTick = (v) => v, hlines = [], vlines = [] }) {
  const dpr = window.devicePixelRatio || 1;
  const cssW = canvas.clientWidth || canvas.width;
  const cssH = Math.round(cssW * (canvas.height / canvas.width));
  canvas.style.height = `${cssH}px`;
  if (canvas.width !== Math.round(cssW * dpr)) {
    canvas.dataset.h0 ??= String(canvas.height / canvas.width);
  }
  canvas.width = Math.round(cssW * dpr);
  canvas.height = Math.round(cssH * dpr);
  const g = canvas.getContext('2d');
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  g.clearRect(0, 0, cssW, cssH);
  const L = 54, Rm = 14, T = 14, B = 40;
  const w = cssW - L - Rm, h = cssH - T - B;
  const X = (v) => L + ((v - xMin) / (xMax - xMin || 1)) * w;
  const Y = (v) => T + (1 - (v - yMin) / (yMax - yMin)) * h;
  g.font = '12px system-ui, sans-serif';
  g.fillStyle = COL.muted;
  g.strokeStyle = COL.grid;
  g.lineWidth = 1;
  const step = 0.1;
  for (let v = Math.ceil(yMin / step) * step; v <= yMax + 1e-9; v += step) {
    g.beginPath(); g.moveTo(L, Y(v)); g.lineTo(L + w, Y(v)); g.stroke();
    g.textAlign = 'right'; g.fillText(`$${v.toFixed(2)}`, L - 6, Y(v) + 4);
  }
  g.textAlign = 'center';
  for (let i = 0; i <= 5; i++) {
    const v = xMin + ((xMax - xMin) * i) / 5;
    g.fillText(xTick(v), X(v), T + h + 16);
  }
  if (xLabel) g.fillText(xLabel, L + w / 2, T + h + 33);
  for (const l of vlines) {
    g.strokeStyle = l.color; g.setLineDash([3, 4]); g.beginPath(); g.moveTo(X(l.x), T); g.lineTo(X(l.x), T + h); g.stroke(); g.setLineDash([]);
    g.fillStyle = l.color; g.textAlign = 'left'; g.fillText(l.label, X(l.x) + 4, T + 12);
  }
  for (const l of hlines) {
    g.strokeStyle = l.color; g.lineWidth = 1.5; g.setLineDash([6, 5]);
    g.beginPath(); g.moveTo(L, Y(l.y)); g.lineTo(L + w, Y(l.y)); g.stroke(); g.setLineDash([]);
    g.fillStyle = l.color; g.textAlign = 'right'; g.fillText(l.label, L + w - 4, Y(l.y) - 5);
  }
  for (const s of series) {
    if (!s.points.length) continue;
    g.strokeStyle = s.color; g.lineWidth = s.width ?? 2.5; g.globalAlpha = s.alpha ?? 1;
    g.setLineDash(s.dash ?? []);
    g.beginPath();
    s.points.forEach(([x, y], i) => {
      if (i === 0) g.moveTo(X(x), Y(y));
      else if (s.step) { g.lineTo(X(x), Y(s.points[i - 1][1])); g.lineTo(X(x), Y(y)); } else g.lineTo(X(x), Y(y));
    });
    if (s.step) { const [x, y] = s.points[s.points.length - 1]; g.lineTo(X(x + 1), Y(y)); }
    g.stroke();
    g.setLineDash([]);
    if (s.dots) {
      g.fillStyle = s.color;
      s.points.forEach(([x, y]) => { g.beginPath(); g.arc(X(x + (s.step ? 0.5 : 0)), Y(y), 3.5, 0, 7); g.fill(); });
    }
    g.globalAlpha = 1;
  }
}

const priceLines = () => [
  { y: M.nash_price, color: COL.nash, label: `competitive $${M.nash_price.toFixed(2)}` },
  { y: M.monopoly_price, color: COL.mono, label: `monopoly $${M.monopoly_price.toFixed(2)}` },
];
const yRange = () => ({ yMin: Math.floor(M.prices[0] * 10) / 10, yMax: Math.ceil(M.prices[14] * 10) / 10 });
const idxToPrice = (v) => M.prices[0] + (M.prices[14] - M.prices[0]) * (v / 14);

// ---------- Watch them learn
let learnTrace = [];
let learnBlock = 5000;
function drawLearn(maxT) {
  const pts = (k) => learnTrace.map((p, i) => [((i + 1) * learnBlock) / 1000, idxToPrice(p[k])]);
  const xMax = Math.max(maxT / 1000, (learnTrace.length * learnBlock) / 1000, 100);
  chart($('#learn-chart'), {
    series: [{ points: pts(0), color: COL.a }, { points: pts(1), color: COL.b }],
    xMin: 0, xMax, ...yRange(), xLabel: 'rounds played (thousands); each point is the average price over 5,000 rounds',
    xTick: (v) => `${Math.round(v)}K`, hlines: priceLines(),
  });
}

function describeOutcome(o, imp, rounds, memory, head) {
  const pA = o.price[0], pB = o.price[1];
  const gain = Math.round(o.gain * 100);
  const verdict = gain < 15 ? 'That is close to a real price war: prices near the competitive level.'
    : gain < 50 ? 'Prices ended above the competitive level, but well below what a cartel would charge.'
      : 'Prices ended far above the competitive level, close to what a cartel would charge, and the shops never exchanged a word.';
  const cyc = o.length === 1 ? 'They settle on one pair of prices.' : `They settle into a ${o.length}-round cycle of prices.`;
  const perRound = (o.profit[0] + o.profit[1]) / 2;
  const cut = imp.punished
    ? `<b>Undercut test:</b> when Shop A cut its price once, Shop B cut too the next round (punishment), and they were back on their old prices after ${imp.back_after ?? 'more than 15'} rounds. The cut <b>${imp.gain_from_cut < 0 ? 'cost' : 'earned'}</b> Shop A ${money(Math.abs(per100(imp.gain_from_cut)))} of discounted profit, so it doesn't pay.`
    : `<b>Undercut test:</b> Shop B did not fight back after Shop A's cut, so the high prices are not protected by any threat${imp.gain_from_cut > 0 ? `: the cut earned Shop A ${money(per100(imp.gain_from_cut))}` : ''}.`;
  return `${head}<p>After <b>${rounds.toLocaleString()}</b> rounds ${memory ? '' : '(no memory) '}the shops charge <b>${money(pA)}</b> and <b>${money(pB)}</b> on average. ${cyc}</p>
    <p class="big"><b>${gain}%</b> profit gain <span class="muted">(0% = the competitive profit, 100% = a monopoly's)</span></p>
    <p>${verdict}</p><p>${cut} <a href="#" data-goto="cut">See it</a>.</p>
    <p class="muted small">Profit for each shop: ${money(per100(perRound))} a round per 100 customers (competitive ${money(per100(M.nash_profit))}, monopoly ${money(per100(M.monopoly_profit))}).</p>`;
}

async function train() {
  const btns = [$('#train'), $('#newseed')];
  btns.forEach((b) => { b.disabled = true; });
  const req = { op: 'train_start', seed: parseInt($('#seed').value, 10) || 1, alpha: +$('#alpha').value, beta: +$('#beta').value, memory: $('#memory').checked ? 1 : 0 };
  await php(req);
  learnTrace = [];
  const expect = Math.round(Math.log(1 / 0.0045) / req.beta);
  $('#outcome').innerHTML = '<p class="muted">Training… both shops start out trying random prices, and explore less and less.</p>';
  const t0 = performance.now();
  let r;
  do {
    r = await php({ op: 'train_step', n: 100000, since: learnTrace.length });
    learnTrace.push(...r.trace);
    drawLearn(expect);
    const secs = (performance.now() - t0) / 1000;
    $('#progress').textContent = `${r.t.toLocaleString()} rounds · exploring ${(100 * r.eps).toFixed(1)}% of the time · ${Math.round(r.t / secs / 1000)}K rounds/s in PHP`;
  } while (!r.done);
  trained = { outcome: r.outcome, impulse: r.impulse, t: r.t, memory: req.memory, seed: req.seed };
  $('#progress').textContent += r.converged ? ' · converged' : ' · stopped at the limit';
  $('#outcome').innerHTML = describeOutcome(r.outcome, r.impulse, r.t, req.memory, `<h3>Seed ${req.seed}${req.memory ? '' : ', no memory'}</h3>`);
  fillCutSources();
  $('#cut-source').value = 'mine';
  btns.forEach((b) => { b.disabled = false; });
  body.dataset.trained = String(Number(body.dataset.trained || 0) + 1);
}
$('#train').addEventListener('click', () => train().catch(fail));
$('#newseed').addEventListener('click', () => { $('#seed').value = String(1 + Math.floor(Math.random() * 9999)); train().catch(fail); });
document.addEventListener('click', (e) => {
  const a = e.target.closest('[data-goto]');
  if (a) { e.preventDefault(); showTab(a.dataset.goto); window.scrollTo({ top: 0 }); }
});

// ---------- Undercut test
function fillCutSources() {
  const sel = $('#cut-source');
  const keep = sel.value;
  sel.innerHTML = (trained ? `<option value="mine">The shops you trained (seed ${trained.seed}${trained.memory ? '' : ', no memory'})</option>` : '')
    + AG.agents.map((a, i) => `<option value="${i}">Trained pair ${i + 1} (test seed ${a.seed}, ${Math.round(a.gain * 100)}% gain)</option>`).join('');
  if (keep && [...sel.options].some((o) => o.value === keep)) sel.value = keep;
}
function currentCut() {
  const v = $('#cut-source').value;
  return v === 'mine' && trained ? trained.impulse : AG.agents[+v || 0].impulse;
}
function drawCut(imp, upto) {
  const P = (k) => imp.path.slice(0, upto + 1).map((p, i) => [i - 1, M.prices[p[k]]]);
  const avg = R.impulse.qlearn;
  chart($('#cut-chart'), {
    series: [
      { points: avg.map((p, i) => [i - 1, p[0]]), color: COL.a, dash: [5, 5], width: 1.5, alpha: 0.6 },
      { points: avg.map((p, i) => [i - 1, p[1]]), color: COL.b, dash: [5, 5], width: 1.5, alpha: 0.6 },
      { points: P(0), color: COL.a, step: true, dots: true },
      { points: P(1), color: COL.b, step: true, dots: true, width: 2 },
    ],
    xMin: -1, xMax: 16, ...yRange(), xLabel: 'round (0 = the undercut)', xTick: (v) => String(Math.round(v)),
    hlines: priceLines(), vlines: [{ x: 0, color: COL.muted, label: 'Shop A cuts' }],
  });
  if (upto < imp.path.length - 1) return;
  const before = M.prices[imp.path[0][0]];
  const cutP = M.prices[imp.path[1][0]];
  const next = M.prices[imp.path[2][1]];
  $('#cut-text').innerHTML = imp.punished
    ? `<p>Shop A ${cutP < before ? 'drops' : 'moves'} from ${money(before)} to <b>${money(cutP)}</b> for one round: the price that makes it the most money this round against Shop B's price. The very next round Shop B answers with <b>${money(next)}</b>: a punishment. ${imp.back_after ? `Both climb back to their old prices within <b>${imp.back_after}</b> rounds.` : ''} Counting the punishment, the cut ${imp.gain_from_cut < 0 ? 'lost' : 'gained'} Shop A <b>${money(Math.abs(per100(imp.gain_from_cut)))}</b> (per 100 customers, discounted), so the learned rules make cheating unprofitable.</p>
       <p class="muted">That reward-and-punishment pattern is what economists call tacit collusion. Across the 100 held-out test pairs, ${R.test.qlearn.punished}% punished the cut, and the cut paid off in only ${R.test.qlearn.cut_pays}%.</p>`
    : `<p>Shop B does not react to the cut: its next price is ${money(next)}. These high prices are not protected by a threat, so they are not collusion in the economists' sense; they are left over from learning that stopped early.</p>
       <p class="muted">Shops without memory can't punish at all: across 100 held-out pairs ${R.test.memoryless.punished}% punished, and the cut paid off in ${R.test.memoryless.cut_pays}%.</p>`;
}
async function animateCut() {
  const imp = currentCut();
  $('#cut-go').disabled = true;
  for (let k = 0; k < imp.path.length; k++) {
    drawCut(imp, k);
    await new Promise((r) => setTimeout(r, k < 4 ? 450 : 160));
  }
  $('#cut-go').disabled = false;
  body.dataset.cut = String(Number(body.dataset.cut || 0) + 1);
}
$('#cut-go').addEventListener('click', () => animateCut());
$('#cut-source').addEventListener('change', () => drawCut(currentCut(), 99));

// ---------- Run a shop yourself
let game = null;
function resetGame() {
  const a = AG.agents[+$('#opponent').value || 0];
  const [ai, you] = a.cycle[0];
  game = { agent: +$('#opponent').value || 0, aiLast: ai, youLast: you, rounds: [], you: 0, ai: 0 };
  $('#you-total').textContent = $('#ai-total').textContent = '$0.00';
  $('#you-avg').textContent = $('#ai-avg').textContent = '';
  $('#last-round').textContent = '–';
  $('#last-detail').textContent = `The AI's last price was ${money(M.prices[ai])}; yours counts as ${money(M.prices[you])}.`;
  $('#play-round').textContent = 'Round 1';
  drawPlay();
}
async function playRound(price) {
  const r = await php({ op: 'play', agent: game.agent, ai_last: game.aiLast, you_last: game.youLast, you: price });
  game.rounds.push(r);
  game.aiLast = r.ai;
  game.youLast = r.you;
  game.you += per100(r.you_profit);
  game.ai += per100(r.ai_profit);
  const n = game.rounds.length;
  $('#you-total').textContent = money(game.you);
  $('#ai-total').textContent = money(game.ai);
  $('#you-avg').textContent = `${money(game.you / n)} a round`;
  $('#ai-avg').textContent = `${money(game.ai / n)} a round`;
  $('#last-round').textContent = `${money(r.you_price)} vs ${money(r.ai_price)}`;
  $('#last-detail').textContent = `You sold to ${Math.round(r.you_share * 100)} of 100 customers and made ${money(per100(r.you_profit))}; the AI sold to ${Math.round(r.ai_share * 100)} and made ${money(per100(r.ai_profit))}.`;
  $('#play-round').textContent = `Round ${n + 1}`;
  drawPlay();
  body.dataset.played = String(n);
}
function drawPlay() {
  if (!game) return;
  const n = game.rounds.length;
  const from = Math.max(0, n - 25);
  const pts = (k) => game.rounds.slice(from).map((r, i) => [from + i + 1, k === 'ai' ? r.ai_price : r.you_price]);
  chart($('#play-chart'), {
    series: [{ points: pts('ai'), color: COL.a, step: true, dots: true }, { points: pts('you'), color: COL.b, step: true, dots: true, width: 2 }],
    xMin: from + 1, xMax: Math.max(from + 26, 10), ...yRange(), xLabel: 'round (blue: the AI, orange: you)', xTick: (v) => String(Math.round(v)), hlines: priceLines(),
  });
}
function buildPriceButtons() {
  const nash = M.prices.reduce((b, p, i) => (Math.abs(p - M.nash_price) < Math.abs(M.prices[b] - M.nash_price) ? i : b), 0);
  const mono = M.prices.reduce((b, p, i) => (Math.abs(p - M.monopoly_price) < Math.abs(M.prices[b] - M.monopoly_price) ? i : b), 0);
  $('#price-buttons').innerHTML = M.prices.map((p, i) => `<button data-p="${i}" class="${i === nash ? 'nash' : ''} ${i === mono ? 'mono' : ''}" title="${i === nash ? 'about the competitive price' : i === mono ? 'about the monopoly price' : ''}">${money(p)}</button>`).join('');
  $('#price-buttons').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-p]');
    if (b) playRound(+b.dataset.p).catch(fail);
  });
}
$('#play-reset').addEventListener('click', resetGame);
$('#opponent').addEventListener('change', resetGame);

// ---------- How it works
function buildHow() {
  const t = R.test;
  const row = (name, s, bold) => `<tr${bold ? ' class="best"' : ''}><td>${name}</td><td>${s.gain.toFixed(1)}%${s.gain_ci95 ? ` <span class="muted">± ${s.gain_ci95}</span>` : ''}</td><td>${money(s.price)}</td><td>${s.punished != null ? `${s.punished}%` : '–'}</td><td>${s.cut_pays != null ? `${s.cut_pays}%` : '–'}</td></tr>`;
  const ch = R.tuning.chosen;
  $('#how').innerHTML = `
  <h2>The market</h2>
  <p>Two shops sell similar products. Customers like a lower price, but not all of them switch at once, and some buy nothing if both are too dear (logit demand, the standard model from the economics paper this follows: Calvano, Calzolari, Denicolò and Pastorello, <i>American Economic Review</i>, 2020). Each item costs $1.00 to make. Each round both shops choose one of ${M.m} prices from ${money(M.prices[0])} to ${money(M.prices[14])}.</p>
  <p>If each shop simply does what is best for itself this round, they end at the <b>competitive (Nash) price, ${money(M.nash_price)}</b>. If they acted as one company (a cartel) they would both charge the <b>monopoly price, ${money(M.monopoly_price)}</b> and both earn more. Agreeing to do that is illegal. The question is whether pricing algorithms can learn it on their own.</p>
  <h2>The AI: Q-learning</h2>
  <p>Each shop keeps a table: for every pair of last-round prices (${M.m}×${M.m} = 225 situations) and every price it could charge, how much profit it expects now and in the future (future profit counts 95% as much per round). After each round it nudges that number toward what happened: <code>Q ← (1−α)·Q + α·(profit + 0.95·best Q next round)</code>. At first it tries random prices; the chance of a random try fades as e<sup>−βt</sup>. Training stops when neither shop's best price in any situation has changed for 25,000 rounds. All of it is PHP, written from scratch, running in your browser.</p>
  <h2>Measured honestly</h2>
  <p>The learning rate and the exploration speed were chosen on <b>tuning seeds 1 to 25</b> (best: α = ${ch.alpha}, β = ${ch.beta}), by a rule fixed in advance: the most profit among settings where at least 90% of runs settle. The results below are from <b>100 fresh seeds (1001 to 1100)</b>, run once.</p>
  <table><thead><tr><th>Pricing method</th><th>Profit gain</th><th>Mean price</th><th>Punish a cut</th><th>A cut pays off</th></tr></thead><tbody>
  ${row('Always the competitive price', t.nash)}
  ${row('Two best-response bots (the textbook baseline)', t.best_response)}
  ${row('Q-learning, no memory', t.memoryless)}
  ${row('Q-learning, remembers last prices', t.qlearn, true)}
  ${row('Monopoly / cartel (reference)', t.monopoly)}
  </tbody></table>
  <p class="muted small">Profit gain: 0% = the competitive profit, 100% = a monopoly's. ± is a 95% confidence interval over the 100 test runs.</p>
  <p><b>The surprising part:</b> shops <i>without</i> memory end with even higher prices (${t.memoryless.gain}%), but they cannot punish a cut, and a cut pays off ${t.memoryless.cut_pays}% of the time; their prices are high only because they stopped experimenting before learning that undercutting pays. Shops <i>with</i> memory punish ${t.qlearn.punished}% of cuts and the cut pays in only ${t.qlearn.cut_pays}%: that reward-and-punishment scheme is what makes it collusion.</p>
  <h2>Against rivals they never met</h2>
  <table><thead><tr><th>Rival (fixed rule)</th><th>Trained shop earns</th><th>A competitive-price shop earns</th></tr></thead><tbody>
  ${Object.values(R.duels).map((d) => `<tr><td>${d.name}</td><td>${money(per100(d.ai_profit))}</td><td>${money(per100(d.nash_shop_profit))}</td></tr>`).join('')}
  </tbody></table>
  <p class="muted small">Per round per 100 customers, 200 rounds, mean over the 100 test pairs. Against a rival who always charges the competitive price, the trained shop does a little worse than simply charging it too: what it learned was tuned to a rival like itself.</p>
  <h2>Honest limitations</h2>
  <ul>
  <li>The market is simulated (a standard textbook demand model), not real shop data.</li>
  <li>Fifteen prices and one round of memory keep it small enough to train in a browser in a few seconds.</li>
  <li>Both shops learn at the same time with the same settings; a real rival might not.</li>
  <li>"Converged" means the learned rules stopped changing, not that they are the best possible.</li>
  </ul>`;
}

// ---------- start
function fail(err) {
  console.error(err);
  $('#status').textContent = `Something went wrong: ${err.message}`;
  $('#status').className = 'err';
}

async function start() {
  [R, AG] = await Promise.all([fetch('results.json').then((r) => r.json()), fetch('agents.json').then((r) => r.json())]);
  M = AG.market;
  const boot = await rpc('boot');
  M = await php({ op: 'market' });
  $('#status').textContent = `PHP ${boot.version} is running in your browser (started in ${(boot.ms / 1000).toFixed(1)} s).`;
  $('#status').className = 'ok';
  $('#nash-profit').textContent = per100(M.nash_profit).toFixed(2);
  $('#mono-profit').textContent = per100(M.monopoly_profit).toFixed(2);
  const a0 = AG.agents[0];
  learnTrace = a0.trace;
  drawLearn(a0.rounds);
  $('#outcome').innerHTML = describeOutcome(
    { price: a0.cycle.reduce((s, c) => [s[0] + M.prices[c[0]] / a0.cycle.length, s[1] + M.prices[c[1]] / a0.cycle.length], [0, 0]),
      gain: a0.gain, length: a0.cycle.length,
      profit: [0, 1].map((k) => a0.cycle.reduce((s, c) => s + (k ? profitOf(c[1], c[0]) : profitOf(c[0], c[1])), 0) / a0.cycle.length) },
    a0.impulse, a0.rounds, 1, `<h3>A pair trained earlier (test seed ${a0.seed}). Press <i>Train two shops</i> to train your own.</h3>`);
  fillCutSources();
  $('#opponent').innerHTML = AG.agents.map((a, i) => `<option value="${i}">AI shop ${i + 1} (trained on test seed ${a.seed})</option>`).join('');
  buildPriceButtons();
  resetGame();
  buildHow();
  drawCut(currentCut(), 99);
  ['#train', '#newseed', '#cut-go'].forEach((s) => { $(s).disabled = false; });
  body.dataset.ready = '1';
}
function profitOf(own, rival) {
  const e = (p) => Math.exp((M.quality - p) / M.mu);
  const po = M.prices[own], pr = M.prices[rival];
  return (po - M.cost) * e(po) / (e(po) + e(pr) + Math.exp(M.outside / M.mu));
}
window.addEventListener('resize', () => { if (M && learnTrace.length) drawLearn(0); drawPlay(); if (M) drawCut(currentCut(), 99); });
start().catch(fail);

if ('serviceWorker' in navigator && location.protocol !== 'file:' && !navigator.userAgent.includes('Capacitor')) {
  navigator.serviceWorker.register('sw.js').catch(() => {});
}
