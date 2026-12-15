import { choose, flip, score, seeded, type Move, type Rng, type Strategy } from "./game";

/**
 * A reinforcement-learning AI that starts knowing nothing and learns when trust pays, by trial and error.
 *
 * It remembers only the last round: what it did and what the opponent did (4 situations, plus "first round").
 * For each situation it learns a value for cooperating and for defecting (a Q-table), updated with
 * Q(s, a) ← Q(s, a) + α · (reward + γ · max Q(s', ·) − Q(s, a)).
 * γ (gamma) is how much it cares about future rounds; that is what makes trust worth learning.
 */

export type State = "start" | "CC" | "CD" | "DC" | "DD";
export const STATES: State[] = ["start", "CC", "CD", "DC", "DD"];
export const stateOf = (mine: readonly Move[], theirs: readonly Move[]): State =>
  mine.length === 0 ? "start" : (`${mine[mine.length - 1]}${theirs[theirs.length - 1]}` as State);

export type QTable = Record<State, { C: number; D: number }>;
export const emptyTable = (): QTable =>
  Object.fromEntries(STATES.map((s) => [s, { C: 0, D: 0 }])) as QTable;

export interface TrainOptions {
  episodes?: number;
  rounds?: number;
  alpha?: number;
  gamma?: number;
  epsilonStart?: number;
  epsilonEnd?: number;
  noise?: number;
  seed?: number;
  /** Called every `reportEvery` episodes with the average points per round over that block. */
  onProgress?: (episode: number, pointsPerRound: number, table: QTable) => void;
  reportEvery?: number;
}

export interface TrainResult {
  table: QTable;
  /** How often each situation came up while learning; choices for unseen situations mean nothing. */
  visits: Record<State, number>;
  /** Average points per round in each block of `reportEvery` episodes: the learning curve. */
  curve: number[];
}

const greedy = (q: { C: number; D: number }): Move => (q.C >= q.D ? "C" : "D");

/** Trains against one or more opponents (picked at random each episode). */
export function train(opponents: Strategy[], opts: TrainOptions = {}): TrainResult {
  const {
    episodes = 3000, rounds = 30, alpha = 0.1, gamma = 0.9, epsilonStart = 0.3, epsilonEnd = 0.01,
    noise = 0, seed = 7, onProgress, reportEvery = 100,
  } = opts;
  const rng = seeded(seed);
  const table = emptyTable();
  const visits = Object.fromEntries(STATES.map((s) => [s, 0])) as Record<State, number>;
  const curve: number[] = [];
  let block = 0;
  for (let e = 0; e < episodes; e++) {
    const epsilon = epsilonStart + (epsilonEnd - epsilonStart) * (e / Math.max(1, episodes - 1));
    const opponent = opponents[Math.floor(rng() * opponents.length)];
    const mine: Move[] = [];
    const theirs: Move[] = [];
    let total = 0;
    for (let r = 0; r < rounds; r++) {
      const s = stateOf(mine, theirs);
      visits[s]++;
      let a: Move = rng() < epsilon ? (rng() < 0.5 ? "C" : "D") : greedy(table[s]);
      let b = choose(opponent, theirs, mine, rng);
      const intended = a;
      if (noise > 0 && rng() < noise) a = flip(a);
      if (noise > 0 && rng() < noise) b = flip(b);
      mine.push(a);
      theirs.push(b);
      const reward = score(a, b);
      total += reward;
      const next = table[stateOf(mine, theirs)];
      const target = reward + (r === rounds - 1 ? 0 : gamma * Math.max(next.C, next.D));
      table[s][intended] += alpha * (target - table[s][intended]);
    }
    block += total / rounds;
    if ((e + 1) % reportEvery === 0) {
      curve.push(block / reportEvery);
      onProgress?.(e + 1, block / reportEvery, table);
      block = 0;
    }
  }
  return { table, visits, curve };
}

/** The trained AI as a strategy: in each situation it plays the move it learned is worth more. */
export function agent(table: QTable, name = "AI (Q-learning)"): Strategy {
  return {
    id: "ai",
    name,
    emoji: "🤖",
    description: "Learned by trial and error which move pays in each situation.",
    cooperate: (mine, theirs) => (greedy(table[stateOf(mine, theirs)]) === "C" ? 1 : 0),
  };
}

/** The learned policy in words, e.g. { start: "C", CC: "C", CD: "D", ... }. */
export const policy = (table: QTable): Record<State, Move> =>
  Object.fromEntries(STATES.map((s) => [s, greedy(table[s])])) as Record<State, Move>;

export type { Rng };
