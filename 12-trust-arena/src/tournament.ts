import { playMatch, seeded, type Strategy } from "./game";

export interface TournamentOptions {
  rounds?: number;
  noise?: number;
  repeats?: number;
  seed?: number;
}

export interface TournamentResult {
  ids: string[];
  /** matrix[i][j]: average points per round that strategy i earns against strategy j. */
  matrix: number[][];
  /** Strategies ranked by average points per round across every opponent, itself included. */
  ranking: { id: string; name: string; emoji: string; points: number }[];
}

/**
 * Axelrod-style round robin: every strategy plays every other (and a copy of itself)
 * for `rounds` rounds, `repeats` times, and earns its average points per round.
 */
export function runTournament(strategies: Strategy[], opts: TournamentOptions = {}): TournamentResult {
  const { rounds = 200, noise = 0, repeats = 5, seed = 42 } = opts;
  const rng = seeded(seed);
  const n = strategies.length;
  const matrix = Array.from({ length: n }, () => new Array<number>(n).fill(0));
  for (let i = 0; i < n; i++) {
    for (let j = i; j < n; j++) {
      let si = 0;
      let sj = 0;
      for (let r = 0; r < repeats; r++) {
        const m = playMatch(strategies[i], strategies[j], rounds, noise, rng);
        si += m.scoreA;
        sj += m.scoreB;
      }
      matrix[i][j] = si / (rounds * repeats);
      matrix[j][i] = sj / (rounds * repeats);
      if (i === j) matrix[i][i] = (si + sj) / (2 * rounds * repeats);
    }
  }
  const ranking = strategies
    .map((s, i) => ({ id: s.id, name: s.name, emoji: s.emoji, points: matrix[i].reduce((a, b) => a + b, 0) / n }))
    .sort((a, b) => b.points - a.points);
  return { ids: strategies.map((s) => s.id), matrix, ranking };
}

/**
 * Evolution: a population starts with equal shares of each strategy. Every generation, a strategy's
 * share grows in proportion to how well it scores against the current population (replicator dynamics).
 * Returns the shares after each generation, starting with the initial ones.
 */
export function evolve(matrix: number[][], generations = 100, initial?: number[]): number[][] {
  const n = matrix.length;
  let shares = initial ?? new Array<number>(n).fill(1 / n);
  const history = [shares];
  for (let g = 0; g < generations; g++) {
    const fitness = matrix.map((row) => row.reduce((acc, v, j) => acc + v * shares[j], 0));
    const mean = fitness.reduce((acc, f, i) => acc + f * shares[i], 0);
    shares = shares.map((s, i) => (mean > 0 ? (s * fitness[i]) / mean : s));
    history.push(shares);
  }
  return history;
}
