// Runs every experiment behind the README and writes reports/results.json + reports/RESULTS.md.
//   npm run experiments

import { mkdirSync, writeFileSync } from "node:fs";
import { playMatch, seeded, type Strategy } from "../src/game";
import { STRATEGIES, byId } from "../src/strategies";
import { evolve, runTournament } from "../src/tournament";
import { agent, policy, train } from "../src/qlearning";
import { detect } from "../src/detector";

const pct = (x: number) => `${(x * 100).toFixed(1)}%`;
const md: string[] = ["# Trust Arena: results", "", "All numbers come from `npm run experiments` (seeded, so they repeat exactly).", ""];

// 1. The AI trained against a mix of all eight strategies joins the tournament.
const mixed = train(STRATEGIES, { episodes: 6000, seed: 11 });
const ai = agent(mixed.table);
const field: Strategy[] = [...STRATEGIES, ai];

// 2. Tournaments without and with mistakes.
const tournaments = Object.fromEntries([0, 0.05].map((noise) => [noise, runTournament(field, { noise, rounds: 200, repeats: 10 })]));
md.push("## Tournament: every strategy plays every other for 200 rounds (10 repeats)", "");
md.push("| Rank | No mistakes | Points/round | 5% of moves are mistakes | Points/round |", "|---:|---|---:|---|---:|");
for (let i = 0; i < field.length; i++) {
  const a = tournaments[0].ranking[i];
  const b = tournaments[0.05].ranking[i];
  md.push(`| ${i + 1} | ${a.emoji} ${a.name} | ${a.points.toFixed(2)} | ${b.emoji} ${b.name} | ${b.points.toFixed(2)} |`);
}

// 3. Evolution: start with equal shares, let the better-scoring strategies grow.
const evolution = Object.fromEntries([0, 0.05].map((noise) => {
  const history = evolve(tournaments[noise].matrix, 200);
  const final = history[history.length - 1];
  return [noise, field.map((s, i) => ({ name: s.name, share: final[i] })).sort((a, b) => b.share - a.share)];
}));
md.push("", "## Evolution: shares of the population after 200 generations", "");
md.push("| No mistakes | Share | 5% mistakes | Share |", "|---|---:|---|---:|");
for (let i = 0; i < 5; i++) {
  const a = evolution[0][i];
  const b = evolution[0.05][i];
  md.push(`| ${a.name} | ${pct(a.share)} | ${b.name} | ${pct(b.share)} |`);
}

// 4. The same AI, trained against one opponent at a time: what does it learn?
const perOpponent = STRATEGIES.map((opp) => {
  const r = train([opp], { episodes: 3000, seed: 3 });
  const p = policy(r.table);
  const rng = seeded(99);
  let pts = 0;
  for (let k = 0; k < 20; k++) pts += playMatch(agent(r.table), opp, 100, 0, rng).scoreA / 100;
  const learned = (["start", "CC", "CD", "DC", "DD"] as const).filter((s) => p[s] === "C").length;
  const seen = Object.fromEntries((["start", "CC", "CD", "DC", "DD"] as const).map((st) => [st, r.visits[st] > 0]));
  return { opponent: opp.name, emoji: opp.emoji, policy: p, seen, pointsPerRound: pts / 20, firstCurve: r.curve[0], lastCurve: r.curve[r.curve.length - 1], trusts: learned };
});
md.push("", "## What the AI learns against each opponent (3,000 practice games of 30 rounds)", "");
md.push("| Opponent | Learned to open with | After mutual trust (C,C) | After being betrayed (C,D) | Points/round at start → end of training |", "|---|---|---|---|---|");
for (const r of perOpponent) {
  const w = (st: "start" | "CC" | "CD") => (!r.seen[st] ? "(never happens)" : r.policy[st] === "C" ? "trust" : "betray");
  md.push(`| ${r.emoji} ${r.opponent} | ${w("start")} | ${w("CC")} | ${w("CD")} | ${r.firstCurve.toFixed(2)} → ${r.lastCurve.toFixed(2)} |`);
}

// 5. The detector: can it tell which strategy someone plays from 10 rounds?
const rng = seeded(5);
let correct = 0;
let tiedCorrect = 0;
let total = 0;
for (const player of STRATEGIES) {
  for (const opponent of STRATEGIES) {
    for (let k = 0; k < 5; k++) {
      const m = playMatch(player, opponent, 10, 0, rng);
      const ranked = detect(m.a, m.b, STRATEGIES);
      const best = ranked[0].probability;
      total++;
      if (ranked[0].strategy.id === player.id) correct++;
      if (ranked.some((r) => r.strategy.id === player.id && Math.abs(r.probability - best) < 1e-9)) tiedCorrect++;
    }
  }
}
md.push("", "## Strategy detector: 10 rounds of play, every strategy against every opponent (320 games)", "");
md.push(`- Named exactly right: **${pct(correct / total)}**`);
md.push(`- Right answer tied for most likely: **${pct(tiedCorrect / total)}**`);
md.push("- Ties are honest: against an opponent who always trusts, Tit for Tat, Grudger and Always Trust make identical moves, so no method can tell them apart.");

mkdirSync("reports", { recursive: true });
writeFileSync("reports/RESULTS.md", md.join("\n") + "\n");
writeFileSync("reports/results.json", JSON.stringify({
  tournaments: Object.fromEntries(Object.entries(tournaments).map(([k, t]) => [k, t.ranking])),
  evolution, perOpponent, aiPolicy: policy(mixed.table), detector: { correct: correct / total, tiedCorrect: tiedCorrect / total, games: total },
  sanity: { byIdWorks: byId("tft").name },
}, null, 2));
console.log(md.join("\n"));
