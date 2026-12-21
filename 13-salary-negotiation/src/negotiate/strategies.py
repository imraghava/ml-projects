"""Simulated negotiators, used to measure what works.

Each strategy is a function that looks at the negotiation so far and returns
("accept", None) or ("ask", amount). At the final offer every strategy accepts
when the offer beats its fallback, and declines otherwise.
"""

from __future__ import annotations

import math
from collections.abc import Callable

from .coach import advise
from .employer import Negotiation

Move = tuple[str, int | None]
Strategy = Callable[[Negotiation], Move]


def _up(x: float, step: int) -> int:
    return int(math.ceil(x / step) * step)


def accept_first(neg: Negotiation) -> Move:
    """Say yes to the first number."""
    return ("accept", None)


def ask_ten_percent(neg: Negotiation) -> Move:
    """The common tip: ask for 10% more than the first offer, and hold."""
    return ("ask", _up(neg.offers[0] * 1.10, neg.scenario.step))


def split_difference(neg: Negotiation) -> Move:
    """Open 20% above their offer, then meet them halfway every round."""
    step = neg.scenario.step
    if not neg.asks:
        return ("ask", _up(neg.offers[0] * 1.20, step))
    return ("ask", _up((neg.asks[-1] + neg.current_offer) / 2, step))


def anchor_high(neg: Negotiation) -> Move:
    """Ask for 25% more and never budge."""
    return ("ask", _up(neg.offers[0] * 1.25, neg.scenario.step))


def coach(neg: Negotiation) -> Move:
    """Follow the Bayesian coach."""
    adv = advise(neg)
    if adv.ask <= neg.current_offer:
        return ("accept", None)
    return ("ask", adv.ask)


STRATEGIES: dict[str, tuple[str, Strategy]] = {
    "accept_first": ("Accept the first offer", accept_first),
    "ten_percent": ("Ask for 10% more", ask_ten_percent),
    "split": ("Split the difference", split_difference),
    "anchor_high": ("Anchor 25% high", anchor_high),
    "coach": ("Follow the Bayesian coach", coach),
}


def play(neg: Negotiation, strategy: Strategy) -> Negotiation:
    """Play a negotiation to the end with a strategy."""
    while not neg.done:
        if neg.is_final:
            if neg.current_offer >= neg.scenario.fallback:
                neg.accept()
            else:
                neg.decline()
            continue
        kind, amount = strategy(neg)
        if kind == "accept":
            neg.accept()
        else:
            neg.ask(amount)
    return neg
