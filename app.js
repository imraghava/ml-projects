// The page: draws the board and the AI's thinking, and sends every question to the Lua code in the Web Worker.
'use strict';
const $ = (id) => document.getElementById(id);
const worker = new Worker('worker.js');
let nextId = 0;
const pending = new Map();
worker.onmessage = (e) => {
  const { id, result, error } = e.data;
  const p = pending.get(id);
  pending.delete(id);
  if (error) p.reject(new Error(error)); else p.resolve(result);
};
const ask = (req, type = 'call') => new Promise((resolve, reject) => {
  const id = ++nextId;
  pending.set(id, { resolve, reject });
  worker.postMessage({ id, type, req });
});
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const fmt = (n) => Number(n).toLocaleString('en-US');
const pct = (v) => `${Math.round(v * 100)}%`;

// ---------- the board ----------
function makeBoard(el, onColumn) {
  el.innerHTML = '';
  const cols = [];
  for (let c = 1; c <= 7; c++) {
    const col = document.createElement('div');
    col.className = 'col';
    col.dataset.col = c;
    const holes = {};
    for (let r = 6; r >= 1; r--) {
      const cell = document.createElement('div');
      cell.className = 'cell';
      const hole = document.createElement('div');
      hole.className = 'hole';
      cell.appendChild(hole);
      col.appendChild(cell);
      holes[r] = hole;
    }
    if (onColumn) {
      col.addEventListener('click', () => onColumn(c));
      col.addEventListener('mouseenter', () => col.classList.add('hover'));
      col.addEventListener('mouseleave', () => col.classList.remove('hover'));
    }
    el.appendChild(col);
    cols[c] = { col, holes };
  }
  return {
    draw(moves, { line = [], hint = 0, animateLast = false } = {}) {
      const heights = [0, 0, 0, 0, 0, 0, 0, 0];
      for (let c = 1; c <= 7; c++) for (let r = 1; r <= 6; r++) cols[c].holes[r].innerHTML = '';
      moves.forEach((c, i) => {
        const r = ++heights[c];
        const d = document.createElement('div');
        d.className = `disc p${(i % 2) + 1}`;
        if (animateLast && i === moves.length - 1) d.classList.add('drop');
        if (line.some(([lc, lr]) => lc === c && lr === r)) d.classList.add('win');
        cols[c].holes[r].appendChild(d);
      });
      if (hint && heights[hint] < 6) {
        const d = document.createElement('div');
        d.className = 'disc hint';
        cols[hint].holes[heights[hint] + 1].appendChild(d);
      }
    },
    lock(on) { cols.slice(1).forEach(({ col }) => col.classList.toggle('locked', on)); },
  };
}

// ---------- Play ----------
const game = { moves: [], human: 1, busy: false, over: false, games: 0 };
let playBoard;

function verdictText(v, who) {
  if (!v || !v.kind) return '';
  if (v.kind === 'win') return `${who} can force a win in ${Math.ceil(v.plies / 2)} move${v.plies > 2 ? 's' : ''}`;
  if (v.kind === 'loss') return `${who} loses in ${Math.ceil(v.plies / 2)} move${v.plies > 2 ? 's' : ''} against best play`;
  if (v.chance !== undefined) return `${who === 'You' ? 'Your' : 'Its'} chances from here, by the learned model after the search: ${pct(v.chance)}`;
  return `score ${Math.round(v.score)}`;
}

function showColumns(el, res) {
  el.innerHTML = '';
  const entries = Object.entries(res.columns || {});
  if (!entries.length) return;
  // res.position is after the AI's move; count that disc back out to know which columns were full before it
  res = { ...res, position: { moves: res.position.moves.slice(0, -1) } };
  const val = (v) => v.kind === 'win' ? 1 : v.kind === 'loss' ? 0 : (v.chance !== undefined ? v.chance : 0.5 + Math.max(-0.45, Math.min(0.45, v.score / 60)));
  for (let c = 1; c <= 7; c++) {
    const v = res.columns[String(c)];
    const box = document.createElement('div');
    box.className = 'c';
    if (v) {
      if (c === res.column) box.classList.add('best');
      if (v.kind === 'win' || v.kind === 'loss') box.classList.add(v.kind);
      const label = v.kind === 'win' ? 'wins' : v.kind === 'loss' ? 'loses' : (v.chance !== undefined ? pct(v.chance) : Math.round(v.score));
      box.innerHTML = `<div class="val">${label}</div><div class="bar" style="height:${Math.round(8 + 70 * val(v))}%"></div><div class="lab">${c}</div>`;
    } else {
      const full = (res.position.moves || []).filter((m) => m === c).length >= 6;
      box.innerHTML = `<div class="val">${full ? 'full' : 'skipped'}</div><div class="bar" style="height:0"></div><div class="lab">${c}</div>`;
    }
    el.appendChild(box);
  }
}

function setMeter(redChance) {
  $('meter-red').style.width = `${(redChance * 100).toFixed(1)}%`;
  $('meter-text').textContent = `red ${pct(redChance)} · yellow ${pct(1 - redChance)}`;
}

function finish(pos) {
  game.over = true;
  playBoard.lock(true);
  const youWon = pos.status === game.human, draw = pos.status === 3;
  $('turn').innerHTML = draw ? 'A draw: the board is full.' : youWon ? '🎉 You win! Four in a row.' : 'The AI wins this one. Try again, or pick an easier level.';
  document.body.dataset.result = draw ? 'draw' : youWon ? 'you' : 'ai';
}

async function refresh(animate) {
  const pos = await ask({ op: 'position', moves: game.moves });
  playBoard.draw(game.moves, { line: pos.line, animateLast: animate });
  setMeter(pos.red_chance);
  return pos;
}

async function aiTurn() {
  game.busy = true;
  playBoard.lock(true);
  const lv = $('level').selectedOptions[0];
  $('turn').innerHTML = `<span class="${game.human === 1 ? 'y' : 'r'}">The AI</span> is thinking (${lv.dataset.depth} moves ahead)…`;
  const t0 = performance.now();
  const res = await ask({ op: 'move', moves: game.moves, level: $('level').value, eval: $('eval').value, seed: Math.floor(Math.random() * 2e9) + 1, exact: true });
  const wait = 350 - (performance.now() - t0);
  if (wait > 0) await sleep(wait);
  game.moves = res.position.moves;
  playBoard.draw(game.moves, { line: res.position.line, animateLast: true });
  setMeter(res.position.red_chance);
  document.body.dataset.aimoves = String(Number(document.body.dataset.aimoves || 0) + 1);
  if (res.random) {
    $('ai-summary').innerHTML = `Played column <b>${res.column}</b> at random (the ${lv.textContent.split(' ')[0]} level makes some random moves on purpose).`;
    $('ai-cols').innerHTML = '';
  } else {
    $('ai-summary').innerHTML = `Played column <b>${res.column}</b> after looking <b>${res.depth}</b> moves ahead: <b>${fmt(res.nodes)}</b> position${res.nodes === 1 ? '' : 's'} in ${fmt(res.ms)} ms, judged by the ${res.eval === 'hand' ? 'hand-written score' : 'learned model'}. ${verdictText(res.verdict, 'It')}.`;
    showColumns($('ai-cols'), res);
  }
  game.busy = false;
  if (res.position.status !== 0) return finish(res.position);
  playBoard.lock(false);
  $('turn').innerHTML = `<span class="${game.human === 1 ? 'r' : 'y'}">Your turn</span>: tap a column.`;
}

async function humanMove(c) {
  if (game.busy || game.over || !document.body.dataset.ready) return;
  if ((game.moves.length % 2) + 1 !== game.human) return;
  if (game.moves.filter((m) => m === c).length >= 6) return;
  game.moves = [...game.moves, c];
  const pos = await refresh(true);
  if (pos.status !== 0) return finish(pos);
  await aiTurn();
}

async function newGame() {
  game.moves = [];
  game.over = false;
  game.human = $('first').value === 'ai' ? 2 : 1;
  delete document.body.dataset.result;
  $('ai-summary').textContent = 'The AI\'s thinking shows here after its first move.';
  $('ai-cols').innerHTML = '';
  playBoard.lock(false);
  await refresh(false);
  if (game.human === 2) await aiTurn();
  else $('turn').innerHTML = '<span class="r">Your turn</span>: tap a column.';
}

async function undo() {
  if (game.busy || !game.moves.length) return;
  let n = game.over ? ((game.moves.length % 2 === 0) === (game.human === 2) ? 1 : 2) : 2;
  game.moves = game.moves.slice(0, Math.max(game.human === 2 ? 1 : 0, game.moves.length - n));
  game.over = false;
  delete document.body.dataset.result;
  playBoard.lock(false);
  await refresh(false);
  $('turn').innerHTML = `<span class="${game.human === 1 ? 'r' : 'y'}">Your turn</span>: tap a column.`;
}

async function hint() {
  if (game.busy || game.over) return;
  game.busy = true;
  $('turn').textContent = 'Looking 6 moves ahead for you…';
  const res = await ask({ op: 'move', moves: game.moves, level: 'hard', eval: 'learned', seed: 1, exact: true });
  game.busy = false;
  playBoard.draw(game.moves, { hint: res.column });
  $('turn').innerHTML = `Hint: column <b>${res.column}</b>. ${verdictText(res.verdict, 'You')}.`;
}

// ---------- AI vs AI ----------
const tally = { learned: 0, hand: 0, draw: 0, games: 0 };
let duelBoard, duelBusy = false;

async function duelGame() {
  const depth = Number($('duel-depth').value);
  const learnedIsRed = tally.games % 2 === 0;
  let moves = [];
  for (let i = 0; i < 4; i++) {
    const legal = [1, 2, 3, 4, 5, 6, 7].filter((c) => moves.filter((m) => m === c).length < 6);
    moves.push(legal[Math.floor(Math.random() * legal.length)]);
  }
  $('duel-who').innerHTML = `<h3>This game</h3><p><b style="color:var(--red)">Red</b>: ${learnedIsRed ? 'learned model' : 'hand-written score'}<br><b style="color:var(--yellow)">Yellow</b>: ${learnedIsRed ? 'hand-written score' : 'learned model'}<br><span class="small muted">Both look ${depth} moves ahead. The first 4 moves are random.</span></p>`;
  duelBoard.draw(moves, { animateLast: true });
  let pos = await ask({ op: 'position', moves });
  while (pos.status === 0) {
    const redToMove = moves.length % 2 === 0;
    const ev = (redToMove === learnedIsRed) ? 'learned' : 'hand';
    $('duel-turn').innerHTML = `<span class="${redToMove ? 'r' : 'y'}">${ev === 'learned' ? 'Learned model' : 'Hand-written score'}</span> to move…`;
    const res = await ask({ op: 'move', moves, level: 'medium', depth, eval: ev, seed: 1 });
    moves = res.position.moves;
    pos = res.position;
    duelBoard.draw(moves, { line: pos.line, animateLast: true });
    await sleep(160);
  }
  tally.games++;
  let msg;
  if (pos.status === 3) { tally.draw++; msg = 'A draw.'; } else {
    const learnedWon = (pos.status === 1) === learnedIsRed;
    tally[learnedWon ? 'learned' : 'hand']++;
    msg = `${learnedWon ? 'The learned model' : 'The hand-written score'} wins (${pos.status === 1 ? 'red' : 'yellow'}).`;
  }
  $('duel-turn').textContent = msg;
  $('duel-tally').textContent = `So far: learned ${tally.learned} · hand-written ${tally.hand} · draws ${tally.draw}`;
  document.body.dataset.duels = String(tally.games);
}

async function runDuels(n) {
  if (duelBusy || !document.body.dataset.ready) return;
  duelBusy = true;
  $('duel-go').disabled = $('duel-five').disabled = true;
  try { for (let i = 0; i < n; i++) await duelGame(); } finally {
    duelBusy = false;
    $('duel-go').disabled = $('duel-five').disabled = false;
  }
}

// ---------- How it works ----------
async function race() {
  const depth = Number($('race-depth').value);
  $('race').disabled = true;
  $('race-out').innerHTML = '<p class="muted small">Searching three ways…</p>';
  const res = await ask({ op: 'race', moves: game.moves, depth });
  const rows = [['Plain minimax', res.minimax], ['Alpha-beta, left to right', res.alphabeta], ['Alpha-beta, centre first', res.ordered]];
  const max = Math.max(...rows.map(([, r]) => r.nodes));
  $('race-out').innerHTML = rows.map(([name, r], i) => `<div class="row"><span>${name}<br><span class="small muted">plays column ${r.column}</span></span><div class="track"><div class="fill ${i === 2 ? 'best' : ''}" style="width:${Math.max(1, 100 * r.nodes / max).toFixed(1)}%"></div><span class="num">${fmt(r.nodes)} positions</span></div></div>`).join('')
    + `<p class="small muted">All three pick the same move with the same score. Centre-first alpha-beta looked at ${(100 * res.ordered.nodes / res.minimax.nodes).toFixed(1)}% of the positions plain minimax needed (Lua took ${fmt(res.ms)} ms for all three).</p>`;
  $('race').disabled = false;
  document.body.dataset.race = '1';
}

function resultsHtml(R) {
  const p = R.prediction;
  const duel = R.duels.map((d) => `<tr><td>${d.depth}</td><td class="n">${d.learned_wins}</td><td class="n">${d.draws}</td><td class="n">${d.hand_wins}</td><td class="n"><b>${d.learned_score.toFixed(1)}%</b></td></tr>`).join('');
  const prune = R.pruning.map((x) => `<tr><td>${x.depth}</td><td class="n">${x.minimax ? fmt(x.minimax) : '–'}</td><td class="n">${fmt(x.alphabeta_left_to_right)}</td><td class="n">${fmt(x.alphabeta_centre_first)}</td></tr>`).join('');
  const w = R.model.weights.map((x) => `<tr><td>${x.feature}</td><td class="n">${x.weight.toFixed(3)}</td></tr>`).join('');
  const vr = R.vs_random.map((v) => `<tr><td>${v.level}</td><td class="n">${v.depth}</td><td class="n">${Math.round(v.random * 100)}%</td><td class="n">${v.win_rate.toFixed(1)}%</td></tr>`).join('');
  return `<h3>Measured honestly</h3>
  <p>Learned model vs hand-written score, <b>same search, same depth</b>, from ${R.config.openings} held-out random openings, each played once with each colour (${R.duels[0].games} games per depth). Score = wins + half the draws.</p>
  <table><tr><th>Look-ahead</th><th class="n">Learned wins</th><th class="n">Draws</th><th class="n">Hand-written wins</th><th class="n">Learned score</th></tr>${duel}</table>
  <p>Who goes on to win, predicted from ${fmt(p.positions)} positions of ${fmt(p.games)} held-out self-play games:</p>
  <table><tr><th>Predictor</th><th class="n">Log loss (bits)</th><th class="n">Accuracy</th></tr>
  <tr><td>Always the average</td><td class="n">${p.constant.log_loss.toFixed(3)}</td><td class="n">${p.constant.accuracy.toFixed(1)}%</td></tr>
  <tr><td>Hand-written score (calibrated)</td><td class="n">${p.hand.log_loss.toFixed(3)}</td><td class="n">${p.hand.accuracy.toFixed(1)}%</td></tr>
  <tr class="best"><td>Learned model</td><td class="n">${p.learned.log_loss.toFixed(3)}</td><td class="n">${p.learned.accuracy.toFixed(1)}%</td></tr></table>
  <p>Positions visited to choose one move (mean over ${R.config.prune_positions} positions):</p>
  <table><tr><th>Depth</th><th class="n">Minimax</th><th class="n">Alpha-beta</th><th class="n">Alpha-beta, centre first</th></tr>${prune}</table>
  <p>The difficulty levels against a player who picks random columns (${R.vs_random[0].games} games each):</p>
  <table><tr><th>Level</th><th class="n">Depth</th><th class="n">Random moves</th><th class="n">Wins</th></tr>${vr}</table>
  <p>The learned weights (logit of "red wins"; bias ${R.model.bias.toFixed(3)}):</p>
  <table><tr><th>Feature</th><th class="n">Weight</th></tr>${w}</table>
  <p class="small muted">Training labels come from games between noisy bots, not from perfect play, and the duels are against one hand-written baseline. Full method and limitations: <a href="https://github.com/imraghava/ml-projects/tree/main/21-connect-four">the README</a>.</p>`;
}

// ---------- start ----------
document.querySelectorAll('nav button').forEach((b) => b.addEventListener('click', () => {
  document.querySelectorAll('nav button').forEach((x) => x.setAttribute('aria-selected', String(x === b)));
  document.querySelectorAll('.tab').forEach((t) => { t.hidden = t.id !== `tab-${b.dataset.tab}`; });
}));

async function start() {
  playBoard = makeBoard($('board'), humanMove);
  duelBoard = makeBoard($('duel-board'));
  duelBoard.lock(true);
  playBoard.draw([]);
  duelBoard.draw([]);
  try {
    const info = await ask(null, 'boot');
    for (const l of info.levels) {
      const o = document.createElement('option');
      o.value = l.id;
      o.dataset.depth = l.depth;
      o.textContent = `${l.name} · ${l.depth} move${l.depth > 1 ? 's' : ''} ahead${l.random ? ` · ${Math.round(l.random * 100)}% random` : ''}`;
      if (l.id === 'medium') o.selected = true;
      $('level').appendChild(o);
    }
    $('status').textContent = `${info.lua.replace('Lua', 'Lua')} (Fengari) ready in ${fmt(info.ms)} ms. Everything runs on your device.`;
    $('status').className = 'ok';
    document.body.dataset.ready = '1';
    await newGame();
  } catch (err) {
    $('status').textContent = `Could not start Lua: ${err.message}`;
    $('status').className = 'err';
    return;
  }
  fetch('results.json').then((r) => r.json()).then((R) => { $('how-results').innerHTML = resultsHtml(R); }).catch(() => {});
  $('new').addEventListener('click', newGame);
  $('undo').addEventListener('click', undo);
  $('hint').addEventListener('click', hint);
  $('first').addEventListener('change', newGame);
  $('duel-go').addEventListener('click', () => runDuels(1));
  $('duel-five').addEventListener('click', () => runDuels(5));
  $('race').addEventListener('click', race);
}
start();
if ('serviceWorker' in navigator && location.protocol !== 'file:') navigator.serviceWorker.register('sw.js').catch(() => {});
