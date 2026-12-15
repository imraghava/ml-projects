import "./style.css";
import { choose, playMatch, score, seeded, type Move, type Strategy } from "./game";
import { STRATEGIES } from "./strategies";
import { evolve, runTournament } from "./tournament";
import { agent, policy, train, type QTable, type State } from "./qlearning";
import { detect } from "./detector";

// ---------- tiny DOM helpers (text always goes in as textContent) ----------
type Child = Node | string | null | undefined | false;
function el(tag: string, props: Record<string, string | ((e: Event) => void) | undefined> = {}, ...children: (Child | Child[])[]): HTMLElement {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v === undefined) continue;
    if (typeof v === "function") node.addEventListener(k.slice(2), v);
    else if (k === "class") node.className = v;
    else if (k === "text") node.textContent = v;
    else node.setAttribute(k, v);
  }
  for (const c of children.flat()) if (c) node.append(c);
  return node;
}
const $ = (id: string) => document.getElementById(id)!;
const pct = (x: number) => `${Math.round(x * 100)}%`;
const COLORS = ["#b5401f", "#2f7d5b", "#d98b3a", "#5b6fb5", "#8a4fa0", "#3a9bb0", "#4a3f39", "#c9a227", "#e06d8f"];
const SVGNS = "http://www.w3.org/2000/svg";
function svg(tag: string, attrs: Record<string, string | number>): SVGElement {
  const n = document.createElementNS(SVGNS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
  return n;
}

function bars(rows: { label: string; value: number; display: string; you?: boolean }[], max: number): HTMLElement {
  return el("div", { class: "bars" }, rows.map((r) =>
    el("div", { class: r.you ? "bar you" : "bar" },
      el("span", { text: r.label }),
      el("div", { class: "track" }, el("div", { class: "fill", style: `width:${Math.max(2, (r.value / max) * 100)}%` })),
      el("span", { class: "v", text: r.display }))));
}

// ---------- tabs ----------
function show(tab: string) {
  for (const b of document.querySelectorAll<HTMLButtonElement>(".tabs button")) b.setAttribute("aria-selected", String(b.dataset.tab === tab));
  for (const p of document.querySelectorAll<HTMLElement>(".panel")) p.hidden = p.id !== tab;
}
for (const b of document.querySelectorAll<HTMLButtonElement>(".tabs button")) b.addEventListener("click", () => show(b.dataset.tab!));

// ---------- the AI that joins tournaments (trained once, against all eight strategies) ----------
let mixedAi: Strategy | null = null;
const getAi = () => (mixedAi ??= agent(train(STRATEGIES, { episodes: 6000, seed: 11 }).table));

// ================= PLAY =================
const ROUNDS = 10;
let opponent: Strategy;
let mine: Move[] = [];
let theirs: Move[] = [];
// ?seed=123 makes the mystery opponent repeatable (used to record the demo).
const seedParam = new URLSearchParams(location.search).get("seed");
let rng = seeded(seedParam ? Number(seedParam) : Date.now() >>> 0);

function payoffGrid(): HTMLElement {
  const cell = (me: Move, them: Move) => el("div", {}, el("b", { text: `You ${score(me, them)}` }), ` · them ${score(them, me)}`);
  return el("div", { class: "payoff" },
    el("div", { class: "h" }), el("div", { class: "h", text: "They trust" }), el("div", { class: "h", text: "They betray" }),
    el("div", { class: "h", text: "You trust" }), cell("C", "C"), cell("C", "D"),
    el("div", { class: "h", text: "You betray" }), cell("D", "C"), cell("D", "D"));
}

function newMatch() {
  const pool = STRATEGIES;
  opponent = pool[Math.floor(rng() * pool.length)];
  mine = [];
  theirs = [];
  renderPlay();
}

function playRound(m: Move) {
  if (mine.length >= ROUNDS) return;
  const t = choose(opponent, theirs, mine, rng);
  mine.push(m);
  theirs.push(t);
  renderPlay();
}

function total(a: Move[], b: Move[]) {
  return a.reduce((s, m, i) => s + score(m, b[i]), 0);
}

function renderPlay() {
  const done = mine.length >= ROUNDS;
  const history = el("div", { class: "history" },
    el("span", { class: "lbl", text: "You" }),
    Array.from({ length: ROUNDS }, (_, i) => el("span", { class: `chip ${mine[i] ?? ""}`, text: mine[i] ? (mine[i] === "C" ? "🤝" : "🗡️") : String(i + 1) })),
    el("span", { class: "lbl", text: "Them" }),
    Array.from({ length: ROUNDS }, (_, i) => el("span", { class: `chip ${theirs[i] ?? ""}`, text: theirs[i] ? (theirs[i] === "C" ? "🤝" : "🗡️") : "?" })));

  const last = mine.length ? `Round ${mine.length}: you ${mine.at(-1) === "C" ? "trusted" : "betrayed"}, they ${theirs.at(-1) === "C" ? "trusted" : "betrayed"}. ` +
    `You +${score(mine.at(-1)!, theirs.at(-1)!)}, them +${score(theirs.at(-1)!, mine.at(-1)!)}.` : "A mystery opponent is waiting. Make your first move.";

  const game = el("div", { class: "card" },
    el("div", { class: "row spread" }, el("h2", { text: done ? "Match over" : `Round ${mine.length + 1} of ${ROUNDS}` }), el("button", { class: "ghost", text: "↻ New opponent", onclick: newMatch })),
    el("p", { class: "muted", text: last }),
    el("div", { class: "scoreboard" },
      el("div", { class: "score" }, el("b", { text: String(total(mine, theirs)) }), el("span", { text: "your points" })),
      el("div", { class: "score" }, el("b", { text: String(total(theirs, mine)) }), el("span", { text: "mystery opponent" }))),
    history,
    done ? null : el("div", { class: "choices" },
      el("button", { class: "trust", text: "🤝 Trust", onclick: () => playRound("C") }),
      el("button", { class: "betray", text: "🗡️ Betray", onclick: () => playRound("D") })));

  const parts: HTMLElement[] = [
    el("div", { class: "card" },
      el("h2", { text: "The trust game" }),
      el("p", { class: "muted", text: `Each round, you and a mystery opponent choose at the same time: trust or betray. Betraying someone who trusts you pays the most once, but if you both betray, you both lose out. You'll play ${ROUNDS} rounds, so your opponent remembers what you did.` }),
      payoffGrid()),
    game,
  ];

  if (done) {
    const you = total(mine, theirs);
    const ranked = detect(mine, theirs, STRATEGIES);
    const others = STRATEGIES.map((s, i) => ({ s, pts: playMatch(s, opponent, ROUNDS, 0, seeded(1000 + i)).scoreA }));
    const rows = [...others.map((o) => ({ label: `${o.s.emoji} ${o.s.name}`, value: o.pts, display: String(o.pts) })),
      { label: "⭐ You", value: you, display: String(you), you: true }].sort((a, b) => b.value - a.value);
    parts.push(el("div", { class: "card reveal" },
      el("h2", { text: `Your opponent was ${opponent.emoji} ${opponent.name}` }),
      el("p", { class: "muted", text: opponent.description })));
    parts.push(el("div", { class: "card" },
      el("h3", { text: "🔎 The AI's read on you: you play like…" }),
      el("p", { class: "muted", text: "Bayesian inference: for each classic strategy, how likely were your exact moves if you were that strategy?" }),
      bars(ranked.slice(0, 4).map((r) => ({ label: `${r.strategy.emoji} ${r.strategy.name}`, value: r.probability, display: pct(r.probability) })), 1)));
    parts.push(el("div", { class: "card" },
      el("h3", { text: `How would each strategy have done against ${opponent.name}?` }),
      bars(rows, Math.max(...rows.map((r) => r.value), 1)),
      el("p", { class: "muted", text: "Same opponent, same 10 rounds. Strategies that use chance may score differently each time." })));
  }
  $("play").replaceChildren(...parts);
}

// ================= TOURNAMENT =================
function renderTournament() {
  const noiseInput = el("input", { type: "range", min: "0", max: "20", value: "0", step: "1", id: "t-noise" }) as HTMLInputElement;
  const noiseLabel = el("span", { text: "0%" });
  noiseInput.addEventListener("input", () => (noiseLabel.textContent = `${noiseInput.value}%`));
  const out = el("div", { class: "card" }, el("p", { class: "muted", text: "Press Run to start the tournament." }));
  const run = () => {
    const noise = Number(noiseInput.value) / 100;
    const field = [...STRATEGIES, getAi()];
    const t = runTournament(field, { noise, rounds: 200, repeats: 10, seed: 42 });
    const winner = t.ranking[0];
    out.replaceChildren(
      el("h3", { text: `🏆 Winner: ${winner.emoji} ${winner.name}` }),
      el("p", { class: "muted", text: `Average points per round against every opponent (including a copy of itself), 200 rounds per match${noise ? `, with ${pct(noise)} of moves flipped by mistake` : ""}.` }),
      bars(t.ranking.map((r) => ({ label: `${r.emoji} ${r.name}`, value: r.points, display: r.points.toFixed(2) })), 5),
      el("div", { class: "insight", text: noise === 0
        ? "With no mistakes, strategies that are nice (never betray first) and retaliate, like Grudger and Tit for Tat, finish on top, just as in Robert Axelrod's 1980 tournaments. Now add some mistakes."
        : "Mistakes break chains of trust: one accidental betrayal can set two retaliators off on an endless feud. In a one-off tournament, the betrayer can even come out ahead. Check the Evolution tab to see who survives over time." }));
  };
  $("tournament").replaceChildren(
    el("div", { class: "card" },
      el("h2", { text: "Axelrod's tournament, in your browser" }),
      el("p", { class: "muted", text: "In 1980, political scientist Robert Axelrod invited experts to submit strategies for this game and let them all play each other. The winner was the simplest one: Tit for Tat. Here, 8 classic strategies and our learning AI play everyone, 200 rounds a match." }),
      el("div", { class: "row" }, el("label", { class: "slider" }, "Mistakes:", noiseInput, noiseLabel), el("button", { class: "primary", text: "▶ Run tournament", onclick: run }))),
    out);
}

// ================= EVOLUTION =================
function stacked(history: number[][], names: string[]): HTMLElement {
  const W = 900, H = 320, n = names.length, G = history.length - 1;
  const root = svg("svg", { viewBox: `0 0 ${W} ${H + 24}`, role: "img", "aria-label": "Population shares over generations" });
  const x = (g: number) => (g / G) * W;
  const base = new Array<number>(G + 1).fill(0);
  for (let i = 0; i < n; i++) {
    const top = history.map((s, g) => base[g] + s[i]);
    const pts = [...top.map((v, g) => `${x(g)},${H - v * H}`), ...base.map((v, g) => `${x(g)},${H - v * H}`).reverse()].join(" ");
    root.append(svg("polygon", { points: pts, fill: COLORS[i % COLORS.length], opacity: 0.92 }));
    top.forEach((v, g) => (base[g] = v));
  }
  for (const g of [0, Math.round(G / 2), G]) {
    const anchor = g === 0 ? "start" : g === G ? "end" : "middle";
    const t = svg("text", { x: x(g), y: H + 18, "text-anchor": anchor, "font-size": 13, fill: "#7a6d64" });
    t.textContent = `generation ${g}`;
    root.append(t);
  }
  const wrap = el("div", {});
  wrap.append(root);
  return wrap;
}

function renderEvolution() {
  const noiseInput = el("input", { type: "range", min: "0", max: "20", value: "5", step: "1" }) as HTMLInputElement;
  const noiseLabel = el("span", { text: "5%" });
  noiseInput.addEventListener("input", () => (noiseLabel.textContent = `${noiseInput.value}%`));
  const out = el("div", { class: "card" }, el("p", { class: "muted", text: "Press Evolve to watch 200 generations." }));
  const run = () => {
    const noise = Number(noiseInput.value) / 100;
    const field = [...STRATEGIES, getAi()];
    const t = runTournament(field, { noise, rounds: 200, repeats: 10, seed: 42 });
    const history = evolve(t.matrix, 200);
    const final = history.at(-1)!;
    const order = field.map((s, i) => ({ s, share: final[i], color: COLORS[i % COLORS.length] })).sort((a, b) => b.share - a.share);
    out.replaceChildren(
      el("h3", { text: `🧬 After 200 generations: ${order[0].s.emoji} ${order[0].s.name} makes up ${pct(order[0].share)}` }),
      stacked(history, field.map((s) => s.name)),
      el("div", { class: "legend" }, field.map((s, i) => el("span", {}, el("i", { style: `background:${COLORS[i % COLORS.length]}` }), `${s.emoji} ${s.name}`))),
      bars(order.slice(0, 5).map((o) => ({ label: `${o.s.emoji} ${o.s.name}`, value: o.share, display: pct(o.share) })), 1),
      el("div", { class: "insight", text: noise >= 0.03
        ? "With mistakes, forgiveness wins: Generous Tit for Tat takes over, because it can repair a misunderstanding instead of feuding forever. Betrayers thrive only while there are trusting players to exploit, then die out."
        : "Without mistakes, the nice retaliators share the world peacefully. Betrayers fade as the trusting players they exploit disappear. Try 5% mistakes." }));
  };
  $("evolution").replaceChildren(
    el("div", { class: "card" },
      el("h2", { text: "Who survives?" }),
      el("p", { class: "muted", text: "Start with an equal population of every strategy. Each generation, strategies that score well against the current population grow, and those that score badly shrink. This is how trust can evolve among selfish players." }),
      el("div", { class: "row" }, el("label", { class: "slider" }, "Mistakes:", noiseInput, noiseLabel), el("button", { class: "primary", text: "▶ Evolve", onclick: run }))),
    out);
}

// ================= AI LEARNS =================
const SITUATIONS: [State, string][] = [
  ["start", "First round"],
  ["CC", "We both trusted"],
  ["CD", "I trusted, they betrayed me"],
  ["DC", "I betrayed, they trusted me"],
  ["DD", "We both betrayed"],
];

const LESSONS: Record<string, string> = {
  tft: "Against Tit for Tat, the AI discovers that trust pays: betraying wins once, then gets punished every round after.",
  gtft: "Generous Tit for Tat forgives, so the AI learns to take advantage of that now and then.",
  tf2t: "Tit for Two Tats is too forgiving: the AI learns to betray it and still keep it cooperating.",
  pavlov: "Win-Stay, Lose-Shift can be steered: the AI finds a pattern that pays slightly better than plain trust.",
  grudger: "Against Grudger, one betrayal ruins everything, so the AI learns never to betray first.",
  allc: "Someone who always trusts, whatever happens, gets exploited: the AI learns to betray every round.",
  alld: "Against a constant betrayer, trust never pays: the AI learns to protect itself.",
  random: "Against pure chance there's nothing to build on, so the AI learns that betraying is safest.",
};

function lineChart(curve: number[], upTo: number): HTMLElement {
  const W = 900, H = 260, pad = 36;
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Points per round while learning" });
  for (const v of [0, 1, 2, 3, 4, 5]) {
    const y = H - pad - (v / 5) * (H - 2 * pad);
    root.append(svg("line", { x1: pad, x2: W - 10, y1: y, y2: y, stroke: "#ece3da" }));
    const t = svg("text", { x: pad - 8, y: y + 4, "text-anchor": "end", "font-size": 12, fill: "#7a6d64" });
    t.textContent = String(v);
    root.append(t);
  }
  const shown = curve.slice(0, upTo);
  const x = (i: number) => pad + (i / Math.max(1, curve.length - 1)) * (W - pad - 10);
  const y = (v: number) => H - pad - (v / 5) * (H - 2 * pad);
  if (shown.length > 1) root.append(svg("polyline", { points: shown.map((v, i) => `${x(i)},${y(v)}`).join(" "), fill: "none", stroke: "#b5401f", "stroke-width": 3, "stroke-linejoin": "round" }));
  const label = svg("text", { x: W / 2, y: H - 6, "text-anchor": "middle", "font-size": 12, fill: "#7a6d64" });
  label.textContent = "practice games →   (points per round, 5 = best possible)";
  root.append(label);
  const wrap = el("div", {});
  wrap.append(root);
  return wrap;
}

function renderLearn() {
  const select = el("select", { id: "learn-opponent" }, STRATEGIES.map((s) => el("option", { value: s.id, text: `${s.emoji} ${s.name}` }))) as HTMLSelectElement;
  const out = el("div", { class: "card" }, el("p", { class: "muted", text: "Pick an opponent and press Train." }));
  const button = el("button", { class: "primary", text: "▶ Train the AI" }) as HTMLButtonElement;
  button.addEventListener("click", () => {
    const opp = STRATEGIES.find((s) => s.id === select.value)!;
    const result = train([opp], { episodes: 3000, seed: 3 });
    const p = policy(result.table);
    const avg = (s: Strategy) => playMatch(s, opp, 30, 0, seeded(5)).scoreA / 30;
    const trained = avg(agent(result.table));
    button.disabled = true;
    let frame = 0;
    const chartHolder = el("div", {});
    const tick = () => {
      frame = Math.min(result.curve.length, frame + 1);
      chartHolder.replaceChildren(lineChart(result.curve, frame));
      if (frame < result.curve.length) requestAnimationFrame(tick);
      else button.disabled = false;
    };
    out.replaceChildren(
      el("h3", { text: `🤖 The AI practised 3,000 games against ${opp.emoji} ${opp.name}` }),
      chartHolder,
      el("p", { class: "muted", text: `It started at ${result.curve[0].toFixed(2)} points per round and ended at ${result.curve.at(-1)!.toFixed(2)}. Playing for real, it now earns ${trained.toFixed(2)}; always trusting would earn ${avg(STRATEGIES.find((s) => s.id === "allc")!).toFixed(2)} and always betraying ${avg(STRATEGIES.find((s) => s.id === "alld")!).toFixed(2)}.` }),
      el("h3", { text: "What it learned to do" }),
      policyTable(result.table, p, result.visits),
      el("div", { class: "insight", text: LESSONS[opp.id] }));
    requestAnimationFrame(tick);
  });
  $("learn").replaceChildren(
    el("div", { class: "card" },
      el("h2", { text: "Watch an AI learn when to trust" }),
      el("p", { class: "muted", text: "This AI starts knowing nothing. It plays thousands of practice games and learns from the points it gets (reinforcement learning, Q-learning). It only remembers the last round, and it cares about future rounds, which is what makes trust worth learning." }),
      el("div", { class: "row" }, el("label", { class: "slider" }, "Opponent:", select), button)),
    out);
}

function policyTable(_t: QTable, p: Record<State, Move>, visits: Record<State, number>): HTMLElement {
  return el("table", { class: "policy" }, el("tbody", {}, SITUATIONS.map(([s, label]) =>
    el("tr", {}, el("td", { text: label }), el("td", {},
      visits[s] === 0 ? el("span", { class: "tag never", text: "never happens" })
        : el("span", { class: `tag ${p[s]}`, text: p[s] === "C" ? "🤝 trust" : "🗡️ betray" }))))));
}

// ================= ABOUT =================
function renderAbout() {
  $("about").replaceChildren(
    el("div", { class: "card" },
      el("h2", { text: "Why trust is a game" }),
      el("p", { class: "muted", text: "In a one-off deal, betraying always pays more, whatever the other person does. That's the prisoner's dilemma. But when you'll meet again, what you do today shapes how you're treated tomorrow, and trust becomes the smart move. That's the idea of repeated games, number 20 on the \"Game Theory: human behaviour, decoded\" list: meeting again makes honesty pay off." })),
    el("div", { class: "card" },
      el("h3", { text: "The strategies" }),
      el("div", { class: "bars" }, STRATEGIES.map((s) => el("p", { class: "muted" }, el("b", { text: `${s.emoji} ${s.name}: ` }), s.description)))),
    el("div", { class: "card" },
      el("h3", { text: "The AI inside" }),
      el("p", { class: "muted", text: "🔎 Strategy detector: Bayesian inference. For each strategy it computes how likely your moves were, allowing a 5% chance of slips, and turns that into probabilities. 🤖 Learning AI: Q-learning, a reinforcement-learning method that learns the value of trusting or betraying in each situation from the points it earns. Everything runs in your browser; nothing is sent anywhere." })));
}

// ---------- start ----------
newMatch();
renderTournament();
renderEvolution();
renderLearn();
renderAbout();
const initial = new URLSearchParams(location.search).get("tab");
if (initial) show(initial);
