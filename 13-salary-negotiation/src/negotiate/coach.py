"""The Bayesian coach: estimates the employer's hidden limit from what it says and offers.

It keeps a belief (a probability) for every combination of

* the limit L (161 values across the scenario's range),
* the boss's style (tough, steady, flexible) and
* the boss's ceiling share k (5 values from 95.5% to 99.5%),

and updates it with Bayes' rule after every move:

    belief(L, style, k)  ∝  prior × P(what we saw | L, style, k)

What it learns from:

1. **The opening offer.** For a new job it is 82–92% of the limit, so a $100K opening means
   the limit is between about $109K and $122K.
2. **Each counter-offer.** How big the step is tells it the style and the ceiling.
3. **The words.** "That's above our budget" means L < your ask; "let me see what I can do"
   means L ≥ your ask. The bot doesn't lie, but the coach allows a 2% chance that it misread.
4. **Not walking away.** If you asked over the limit and the boss stayed, a small overshoot
   is more likely than a large one.

The coach then suggests the ask that gives you the most money *on average*, weighing what you
gain if the boss can pay it against the risk that it walks away.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .employer import (
    STYLES,
    Negotiation,
    concession,
    floor_to,
    walk_chance,
)
from .scenarios import Scenario

N_LIMITS = 161
K_GRID = (0.955, 0.965, 0.975, 0.985, 0.995)
MISREAD = 0.02


def _overlap(a0: float, a1: float, b0: float, b1: float) -> float:
    return max(0.0, min(a1, b1) - max(a0, b0))


@dataclass
class Belief:
    limits: list[float]
    weights: dict[tuple[int, str, float], float]  # (index of L, style, k) -> probability

    def limit_marginal(self) -> list[float]:
        m = [0.0] * len(self.limits)
        for (i, _s, _k), w in self.weights.items():
            m[i] += w
        return m

    def mean(self) -> float:
        return sum(p * x for p, x in zip(self.limit_marginal(), self.limits, strict=True))

    def quantile(self, q: float) -> float:
        acc = 0.0
        for p, x in zip(self.limit_marginal(), self.limits, strict=True):
            acc += p
            if acc >= q:
                return x
        return self.limits[-1]

    def prob_at_least(self, x: float) -> float:
        return sum(p for p, v in zip(self.limit_marginal(), self.limits, strict=True) if v >= x)

    def style_probs(self) -> dict[str, float]:
        out = {s: 0.0 for s in STYLES}
        for (_i, s, _k), w in self.weights.items():
            out[s] += w
        return out


def estimate(scenario: Scenario, offers: list[int], hints: list[tuple[int, str]]) -> Belief:
    """The posterior over the employer's limit after seeing `offers` and `hints`."""
    step = scenario.step
    lo, hi = scenario.low, scenario.high
    limits = [lo + (hi - lo) * i / (N_LIMITS - 1) for i in range(N_LIMITS)]
    opening = offers[0]
    logw: dict[tuple[int, str, float], float] = {}

    for i, L in enumerate(limits):
    
        p_open = _overlap(opening / L, (opening + step) / L, scenario.open_low, scenario.open_high) / (
            scenario.open_high - scenario.open_low)
        if p_open <= 0:
            continue
        base = math.log(p_open)
        # The words, and the fact that the boss did not walk away.
        for ask, hint in hints:
            if hint == "above":
                if L < ask:
                    base += math.log((1 - MISREAD) * max(1e-9, 1 - walk_chance(ask, L)))
                else:
                    base += math.log(MISREAD)
            else:
                base += math.log(1 - MISREAD if L >= ask else MISREAD)
        a_mid = opening + step / 2  # best guess of the exact opening before rounding
        sigma = 0.6 * step + 0.004 * L
        for style, beta in STYLES.items():
            for k in K_GRID:
                lw = base
                for t in range(1, len(offers)):
                    pred = a_mid + (k * L - a_mid) * concession(t, beta)
                    pred = max(opening, floor_to(pred, step))
                    z = (offers[t] - pred) / sigma
                    lw += -0.5 * z * z
                logw[(i, style, k)] = lw

    if not logw:  # the opening is outside the coach's model: fall back to the plain prior
        logw = {(i, s, k): 0.0 for i in range(N_LIMITS) for s in STYLES for k in K_GRID}
    top = max(logw.values())
    w = {key: math.exp(v - top) for key, v in logw.items()}
    total = sum(w.values())
    return Belief(limits, {key: v / total for key, v in w.items()})


@dataclass
class Advice:
    ask: int  # the suggested ask
    p_within: float  # chance the employer can pay it
    walk_risk: float  # chance this ask makes the employer walk away
    expected: float  # average outcome if you ask for it and hold


def _pairs(belief: Belief, scenario: Scenario) -> list[tuple[float, int, float]]:
    """(limit, the boss's final offer, probability), dropping negligible combinations."""
    agg: dict[tuple[int, float], float] = {}
    for (i, _s, k), w in belief.weights.items():
        if w > 1e-7:
            agg[(i, k)] = agg.get((i, k), 0.0) + w
    return [(belief.limits[i], floor_to(k * belief.limits[i], scenario.step), w) for (i, k), w in agg.items()]


def evaluate(belief: Belief, scenario: Scenario, ask: float, pairs=None) -> Advice:
    """Expected outcome of asking for `ask` and holding it."""
    pairs = pairs if pairs is not None else _pairs(belief, scenario)
    total = sum(w for _L, _c, w in pairs)
    p_within = walk = ev = 0.0
    for L, final, w in pairs:
        if ask <= L:
            p_within += w
            ev += w * ask
        else:
            p = walk_chance(ask, L)
            walk += w * p
            ev += w * ((1 - p) * final + p * scenario.fallback)
    return Advice(int(ask), min(1.0, p_within / total), min(1.0, walk / total), ev / total)


def advise(neg: Negotiation, belief: Belief | None = None) -> Advice:
    """The ask with the highest expected outcome, given everything seen so far."""
    sc = neg.scenario
    belief = belief or estimate(sc, neg.offers, neg.hints)
    pairs = _pairs(belief, sc)
    start = neg.current_offer + sc.step
    # never suggest re-asking for something the boss already said is above its budget
    cap = min([a - sc.step for a, h in neg.hints if h == "above"] + [int(sc.high * 1.1)])
    best = evaluate(belief, sc, neg.current_offer, pairs)
    for x in range(start, cap + 1, sc.step):
        adv = evaluate(belief, sc, x, pairs)
        if adv.expected > best.expected + 1e-6:
            best = adv
    return best
