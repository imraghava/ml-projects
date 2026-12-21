"""Experiments behind the README: which strategy earns the most, and how well the coach reads the boss."""

from __future__ import annotations

import statistics

from .coach import estimate
from .employer import ROUNDS, Negotiation
from .scenarios import SCENARIOS
from .strategies import STRATEGIES, play, split_difference


def compare_strategies(games_per_scenario: int = 250, seed0: int = 1000) -> list[dict]:
    """Every strategy plays the same bosses (same hidden numbers), so the comparison is fair."""
    rows = []
    for key, (label, strategy) in STRATEGIES.items():
        share, gain, walked, close = [], [], 0, 0
        n = 0
        for sc in SCENARIOS:
            for g in range(games_per_scenario):
                neg = play(Negotiation.start(sc, seed0 + g), strategy)
                s = neg.summary()
                share.append(s["salary"] / s["limit"])
                gain.append(s["salary"] - s["opening"])
                walked += neg.outcome == "walked"
                close += neg.outcome == "deal" and s["salary"] >= 0.97 * s["limit"]
                n += 1
        rows.append({
            "strategy": key,
            "label": label,
            "games": n,
            "share_of_limit": round(statistics.mean(share), 4),
            "avg_gain_vs_first_offer": round(statistics.mean(gain)),
            "walk_away_rate": round(walked / n, 4),
            "within_3pct_of_limit": round(close / n, 4),
        })
    return rows


def coach_accuracy(games_per_scenario: int = 250, seed0: int = 5000) -> dict:
    """How close the coach's estimate is, and whether its 80% range really holds the limit 80% of the time.

    The moves come from the "split the difference" player, which neither helps nor hurts the coach.
    The baseline is the rule of thumb "their budget is about 10% above the first offer".
    """
    by_round: dict[int, dict[str, list[float]]] = {}
    rule_err: list[float] = []
    for sc in SCENARIOS:
        for g in range(games_per_scenario):
            neg = Negotiation.start(sc, seed0 + g)
            L = neg.hidden.limit
            rule_err.append(abs(neg.offers[0] * 1.10 - L) / L)
            seen = 0
            while True:
                b = estimate(sc, neg.offers, neg.hints)
                d = by_round.setdefault(seen, {"err": [], "covered": [], "width": []})
                d["err"].append(abs(b.mean() - L) / L)
                lo, hi = b.quantile(0.10), b.quantile(0.90)
                d["covered"].append(1.0 if lo <= L <= hi else 0.0)
                d["width"].append((hi - lo) / L)
                if neg.done or neg.is_final:
                    break
                kind, amount = split_difference(neg)
                neg.ask(amount)
                if neg.done:
                    break
                seen = len(neg.offers) - 1
    rounds = []
    for r in sorted(by_round):
        d = by_round[r]
        rounds.append({
            "counter_offers_seen": r,
            "games": len(d["err"]),
            "mean_abs_error_pct": round(100 * statistics.mean(d["err"]), 2),
            "range80_coverage": round(statistics.mean(d["covered"]), 3),
            "range80_width_pct": round(100 * statistics.mean(d["width"]), 2),
        })
    return {
        "rule_of_thumb_error_pct": round(100 * statistics.mean(rule_err), 2),
        "rounds": rounds,
        "max_rounds": ROUNDS,
    }


def run(games_per_scenario: int = 250) -> dict:
    return {
        "scenarios": [s.id for s in SCENARIOS],
        "games_per_scenario": games_per_scenario,
        "strategies": compare_strategies(games_per_scenario),
        "coach": coach_accuracy(games_per_scenario),
    }


def to_markdown(res: dict) -> str:
    out = ["# Results", "",
           f"Created by `negotiate experiments`. {res['games_per_scenario']} bosses in each of "
           f"{len(res['scenarios'])} scenarios; every strategy faces the same bosses.", "",
           "## Which strategy earns the most?", "",
           "| Strategy | Share of the boss's limit you get | Average gain over the first offer "
           "| Boss walked away | Within 3% of the limit |",
           "|---|---|---|---|---|"]
    for r in sorted(res["strategies"], key=lambda r: -r["share_of_limit"]):
        out.append(f"| {r['label']} | {100 * r['share_of_limit']:.1f}% | ${r['avg_gain_vs_first_offer']:,} | "
                   f"{100 * r['walk_away_rate']:.1f}% | {100 * r['within_3pct_of_limit']:.1f}% |")
    c = res["coach"]
    out += ["", "## How well does the coach read the boss?", "",
            f"Rule of thumb (\"their budget is 10% above the first offer\"): average error "
            f"**{c['rule_of_thumb_error_pct']}%** of the limit.", "",
            "| Counter-offers seen | Games | Average error | 80% range holds the limit | 80% range width |",
            "|---|---|---|---|---|"]
    for r in c["rounds"]:
        out.append(f"| {r['counter_offers_seen']} | {r['games']} | {r['mean_abs_error_pct']}% | "
                   f"{100 * r['range80_coverage']:.1f}% | {r['range80_width_pct']}% |")
    return "\n".join(out) + "\n"
