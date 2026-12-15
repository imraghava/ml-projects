import type { Move, Strategy } from "./game";

const last = <T>(xs: readonly T[]): T | undefined => xs[xs.length - 1];

/** The eight classic strategies, most of them from Robert Axelrod's 1980 computer tournaments. */
export const STRATEGIES: Strategy[] = [
  {
    id: "tft",
    name: "Tit for Tat",
    emoji: "🪞",
    description: "Starts by trusting, then copies whatever you did last round.",
    cooperate: (_m, t) => (t.length === 0 || last(t) === "C" ? 1 : 0),
  },
  {
    id: "gtft",
    name: "Generous Tit for Tat",
    emoji: "🤝",
    description: "Like Tit for Tat, but forgives a betrayal one time in three.",
    cooperate: (_m, t) => (t.length === 0 || last(t) === "C" ? 1 : 1 / 3),
  },
  {
    id: "tf2t",
    name: "Tit for Two Tats",
    emoji: "🐢",
    description: "Only hits back after you betray it twice in a row.",
    cooperate: (_m, t) => (t.length >= 2 && t[t.length - 1] === "D" && t[t.length - 2] === "D" ? 0 : 1),
  },
  {
    id: "pavlov",
    name: "Win-Stay, Lose-Shift",
    emoji: "🔁",
    description: "Repeats its last move if it worked out, switches if it didn't.",
    cooperate: (m, t) => {
      if (m.length === 0) return 1;
      const again: Move = last(t) === "C" ? last(m)! : last(m) === "C" ? "D" : "C";
      return again === "C" ? 1 : 0;
    },
  },
  {
    id: "grudger",
    name: "Grudger",
    emoji: "🧊",
    description: "Trusts you until the first betrayal, then never again.",
    cooperate: (_m, t) => (t.includes("D") ? 0 : 1),
  },
  {
    id: "allc",
    name: "Always Trust",
    emoji: "😇",
    description: "Cooperates every single round, whatever you do.",
    cooperate: () => 1,
  },
  {
    id: "alld",
    name: "Always Betray",
    emoji: "😈",
    description: "Defects every single round, whatever you do.",
    cooperate: () => 0,
  },
  {
    id: "random",
    name: "Coin Flip",
    emoji: "🎲",
    description: "Picks at random, 50/50, every round.",
    cooperate: () => 0.5,
  },
];

export const byId = (id: string): Strategy => {
  const s = STRATEGIES.find((x) => x.id === id);
  if (!s) throw new Error(`unknown strategy ${id}`);
  return s;
};
