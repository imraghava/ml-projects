import type { Move, Strategy } from "./game";

/**
 * "Which strategy do you play like?" Bayesian inference over your moves.
 *
 * For each classic strategy, it asks: if you were that strategy, how likely were exactly these moves,
 * given what your opponent did? People make mistakes, so every strategy is allowed a small chance
 * (`slip`) of the other move. Starting from equal odds, Bayes' rule turns those likelihoods into
 * probabilities that add up to 100%.
 */
export function detect(
  mine: readonly Move[],
  theirs: readonly Move[],
  candidates: Strategy[],
  slip = 0.05,
): { strategy: Strategy; probability: number }[] {
  const logs = candidates.map((s) => {
    let lp = 0;
    for (let i = 0; i < mine.length; i++) {
      const pc = s.cooperate(mine.slice(0, i), theirs.slice(0, i));
      const p = (1 - slip) * (mine[i] === "C" ? pc : 1 - pc) + slip / 2;
      lp += Math.log(p);
    }
    return lp;
  });
  const top = Math.max(...logs);
  const weights = logs.map((l) => Math.exp(l - top));
  const sum = weights.reduce((a, b) => a + b, 0);
  return candidates
    .map((strategy, i) => ({ strategy, probability: weights[i] / sum }))
    .sort((a, b) => b.probability - a.probability);
}
