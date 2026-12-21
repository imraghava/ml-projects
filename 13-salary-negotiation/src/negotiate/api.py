"""A small JSON API for the web app (called from JavaScript through Pyodide)."""

from __future__ import annotations

import json
from dataclasses import asdict

from . import scenarios
from .coach import Belief, _pairs, advise, estimate, evaluate
from .employer import ROUNDS, Negotiation
from .experiments import compare_strategies

_games: dict[int, Negotiation] = {}
_beliefs: dict[int, tuple[int, Belief, list]] = {}  # game id -> (moves seen, belief, pairs)
_next_id = [1]
HIST_BINS = 20


def list_scenarios() -> str:
    return json.dumps([asdict(s) for s in scenarios.SCENARIOS])


def new_game(scenario_id: str, seed: int) -> str:
    neg = Negotiation.start(scenarios.get(scenario_id), seed)
    gid = _next_id[0]
    _next_id[0] += 1
    _games[gid] = neg
    return json.dumps(_state(gid, neg))


def move(game_id: int, action: str, amount: int = 0) -> str:
    neg = _games[game_id]
    if action == "ask":
        neg.ask(int(amount))
    elif action == "accept":
        neg.accept()
    elif action == "decline":
        neg.decline()
    else:
        raise ValueError(f"unknown action {action!r}")
    return json.dumps(_state(game_id, neg))


def preview(game_id: int, amount: int) -> str:
    """What the coach thinks of an ask you are considering."""
    neg = _games[game_id]
    b, pairs = _belief(game_id, neg)
    a = evaluate(b, neg.scenario, amount, pairs)
    return json.dumps({"ask": amount, "p_within": a.p_within, "walk_risk": a.walk_risk, "expected": a.expected})


def lab(games_per_scenario: int, seed: int) -> str:
    return json.dumps(compare_strategies(games_per_scenario, seed0=seed))


def _belief(gid: int, neg: Negotiation) -> tuple[Belief, list]:
    seen = len(neg.events)
    cached = _beliefs.get(gid)
    if cached is None or cached[0] != seen:
        b = estimate(neg.scenario, neg.offers, neg.hints)
        cached = (seen, b, _pairs(b, neg.scenario))
        _beliefs[gid] = cached
    return cached[1], cached[2]


def _hist(b: Belief, low: int, high: int) -> list[dict]:
    width = (high - low) / HIST_BINS
    bins = [0.0] * HIST_BINS
    for p, x in zip(b.limit_marginal(), b.limits, strict=True):
        bins[min(HIST_BINS - 1, int((x - low) / width))] += p
    return [{"from": low + i * width, "to": low + (i + 1) * width, "p": p} for i, p in enumerate(bins)]


def _state(gid: int, neg: Negotiation) -> dict:
    sc = neg.scenario
    b, _ = _belief(gid, neg)
    coach = {
        "mean": b.mean(),
        "low": b.quantile(0.10),
        "high": b.quantile(0.90),
        "hist": _hist(b, sc.low, sc.high),
        "marginal": [[x, p] for x, p in zip(b.limits, b.limit_marginal(), strict=True) if p > 1e-5],
        "styles": b.style_probs(),
    }
    if not neg.done and not neg.is_final:
        adv = advise(neg, b)
        coach["advice"] = asdict(adv)
    elif not neg.done:
        coach["final_vs_fallback"] = neg.current_offer - sc.fallback
    return {
        "id": gid,
        "scenario": asdict(sc),
        "round": neg.round,
        "rounds": ROUNDS,
        "offer": neg.current_offer,
        "offers": neg.offers,
        "asks": neg.asks,
        "is_final": neg.is_final,
        "done": neg.done,
        "events": [asdict(e) for e in neg.events],
        "coach": coach,
        "summary": neg.summary() if neg.done else None,
    }
