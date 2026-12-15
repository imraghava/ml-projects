import { describe, expect, it } from "vitest";
import { PAYOFF, playMatch, score, seeded, type Move } from "../src/game";
import { STRATEGIES, byId } from "../src/strategies";
import { evolve, runTournament } from "../src/tournament";
import { agent, policy, train } from "../src/qlearning";
import { detect } from "../src/detector";

const moves = (s: string) => s.split("") as Move[];

describe("the game", () => {
  it("uses the classic payoffs: temptation > reward > punishment > sucker", () => {
    expect(score("D", "C")).toBeGreaterThan(score("C", "C"));
    expect(score("C", "C")).toBeGreaterThan(score("D", "D"));
    expect(score("D", "D")).toBeGreaterThan(score("C", "D"));
    expect(PAYOFF.CD).toEqual([0, 5]);
  });

  it("is repeatable with the same seed", () => {
    const a = playMatch(byId("random"), byId("gtft"), 50, 0.05, seeded(1));
    const b = playMatch(byId("random"), byId("gtft"), 50, 0.05, seeded(1));
    expect(a).toEqual(b);
  });

  it("two Tit for Tats cooperate forever without mistakes", () => {
    const m = playMatch(byId("tft"), byId("tft"), 100, 0, seeded(2));
    expect(m.a.every((x) => x === "C")).toBe(true);
    expect(m.scoreA).toBe(300);
  });
});

describe("strategies behave as described", () => {
  const next = (id: string, mine: string, theirs: string) => byId(id).cooperate(moves(mine), moves(theirs));

  it("Tit for Tat copies the last move", () => {
    expect(next("tft", "", "")).toBe(1);
    expect(next("tft", "C", "D")).toBe(0);
    expect(next("tft", "CD", "DC")).toBe(1);
  });

  it("Grudger never forgives", () => expect(next("grudger", "CCCD", "CDCC")).toBe(0));
  it("Tit for Two Tats needs two betrayals", () => {
    expect(next("tf2t", "CC", "CD")).toBe(1);
    expect(next("tf2t", "CCC", "CDD")).toBe(0);
  });
  it("Win-Stay, Lose-Shift switches after a bad round", () => {
    expect(next("pavlov", "C", "D")).toBe(0);   // trusted and got betrayed: switch
    expect(next("pavlov", "D", "C")).toBe(0);   // betrayed a truster and won: stay
    expect(next("pavlov", "D", "D")).toBe(1);   // both betrayed: switch
  });
  it("Generous Tit for Tat forgives a third of the time", () => expect(next("gtft", "C", "D")).toBeCloseTo(1 / 3));
  it("has 8 strategies with unique ids", () => expect(new Set(STRATEGIES.map((s) => s.id)).size).toBe(8));
});

describe("tournament and evolution", () => {
  it("Always Betray beats Always Trust head to head", () => {
    const t = runTournament([byId("allc"), byId("alld")], { rounds: 10, repeats: 1 });
    expect(t.matrix[1][0]).toBe(5);
    expect(t.matrix[0][1]).toBe(0);
  });

  it("reciprocators beat Always Betray in a field of cooperators (no mistakes)", () => {
    const t = runTournament(STRATEGIES, { rounds: 200, repeats: 3 });
    const rank = (id: string) => t.ranking.findIndex((r) => r.id === id);
    expect(rank("tft")).toBeLessThan(rank("alld"));
    expect(rank("grudger")).toBeLessThan(rank("alld"));
  });

  it("evolution keeps shares summing to 1, and Always Betray dies out once its victims do", () => {
    const t = runTournament(STRATEGIES, { rounds: 200, repeats: 3 });
    const history = evolve(t.matrix, 200);
    for (const shares of history) expect(shares.reduce((a, b) => a + b, 0)).toBeCloseTo(1, 9);
    const final = history[history.length - 1];
    expect(final[t.ids.indexOf("alld")]).toBeLessThan(0.01);
  });
});

describe("the learning AI", () => {
  it("learns to exploit someone who always trusts", () => {
    const r = train([byId("allc")], { episodes: 1500, seed: 1 });
    expect(policy(r.table).start).toBe("D");
    expect(r.curve[r.curve.length - 1]).toBeGreaterThan(4.5);
  });

  it("learns that trust pays against Tit for Tat", () => {
    const r = train([byId("tft")], { episodes: 3000, seed: 3 });
    const m = playMatch(agent(r.table), byId("tft"), 100, 0, seeded(4));
    expect(m.scoreA / 100).toBeGreaterThan(2.9);
  });

  it("improves while it practises", () => {
    const r = train([byId("grudger")], { episodes: 3000, seed: 3 });
    expect(r.curve[r.curve.length - 1]).toBeGreaterThan(r.curve[0] + 1);
  });
});

describe("the strategy detector", () => {
  it("recognises Tit for Tat from its moves", () => {
    const opp = moves("CDDCCDCD");
    const mine: Move[] = ["C"];
    for (let i = 1; i < opp.length; i++) mine.push(opp[i - 1]);
    expect(detect(mine, opp, STRATEGIES)[0].strategy.id).toBe("tft");
  });

  it("recognises a betrayer", () => expect(detect(moves("DDDDDD"), moves("CCDCCD"), STRATEGIES)[0].strategy.id).toBe("alld"));

  it("returns probabilities that sum to 100%", () => {
    const sum = detect(moves("CDC"), moves("CCD"), STRATEGIES).reduce((a, r) => a + r.probability, 0);
    expect(sum).toBeCloseTo(1, 9);
  });
});
