// The trust game (the iterated prisoner's dilemma): each round, both players choose at the same
// time to Cooperate (trust) or Defect (betray). Betraying a truster pays best once, but if both
// betray, both do badly; cooperating together pays well every round.

export type Move = "C" | "D";

/** Points for (me, them). The classic values: Temptation 5 > Reward 3 > Punishment 1 > Sucker 0. */
export const PAYOFF: Record<`${Move}${Move}`, [number, number]> = {
  CC: [3, 3],
  CD: [0, 5],
  DC: [5, 0],
  DD: [1, 1],
};

export const score = (me: Move, them: Move): number => PAYOFF[`${me}${them}`][0];
export const flip = (m: Move): Move => (m === "C" ? "D" : "C");

/** A small, fast, seeded random generator (mulberry32), so every experiment can be repeated exactly. */
export type Rng = () => number;
export function seeded(seed: number): Rng {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** A strategy decides its next move from the history so far: its own moves and the opponent's. */
export interface Strategy {
  id: string;
  name: string;
  emoji: string;
  description: string;
  /** Probability of cooperating next, given the history. 1 or 0 for strategies that never use chance. */
  cooperate(mine: readonly Move[], theirs: readonly Move[]): number;
}

export const choose = (s: Strategy, mine: readonly Move[], theirs: readonly Move[], rng: Rng): Move =>
  rng() < s.cooperate(mine, theirs) ? "C" : "D";

export interface MatchResult {
  a: Move[];
  b: Move[];
  scoreA: number;
  scoreB: number;
}

/**
 * Plays `rounds` rounds. With `noise` > 0, each move is flipped by mistake with that probability,
 * like a misunderstood message: the real world is never perfectly clear.
 */
export function playMatch(sa: Strategy, sb: Strategy, rounds: number, noise: number, rng: Rng): MatchResult {
  const a: Move[] = [];
  const b: Move[] = [];
  let scoreA = 0;
  let scoreB = 0;
  for (let i = 0; i < rounds; i++) {
    let ma = choose(sa, a, b, rng);
    let mb = choose(sb, b, a, rng);
    if (noise > 0 && rng() < noise) ma = flip(ma);
    if (noise > 0 && rng() < noise) mb = flip(mb);
    a.push(ma);
    b.push(mb);
    scoreA += score(ma, mb);
    scoreB += score(mb, ma);
  }
  return { a, b, scoreA, scoreB };
}
