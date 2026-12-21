"""The AI employer: a negotiating bot with a hidden walk-away number.

How the bot behaves (the coach knows these rules, but not the hidden numbers):

* Its **limit** is the most it can pay. It is drawn at random from the scenario's range
  and never shown to you until the end.
* It **opens low**: at 82% to 92% of its limit for a new job, 92% to 97% for a raise.
* Each round it **concedes** towards its own ceiling (95% to 100% of the limit) along a curve.
  A *tough* boss moves slowly at first, a *flexible* one moves fast.
* After 5 counter-offers it makes a **final offer** (take it or leave it).
* When you ask for something it can pay, it accepts as soon as its plan reaches your number,
  and in the last round it stretches to meet any ask within its limit.
* When you ask for **more than its limit**, it says so, and may **walk away**: 15% of the
  time when you are just over, rising to certain when you are 15% over.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from .scenarios import Scenario

ROUNDS = 5  # counter-offers before the final offer
CEIL_LOW, CEIL_HIGH = 0.95, 1.00  # the most it offers on its own, as a share of the limit
STYLES = {"tough": 0.4, "steady": 1.0, "flexible": 2.5}  # concession curve shapes
WALK_BASE, WALK_FULL = 0.15, 0.15  # walk chance just over the limit; certain at 15% over


def floor_to(x: float, step: int) -> int:
    return int(math.floor(x / step + 1e-9) * step)


def walk_chance(ask: float, limit: float) -> float:
    """Chance the employer ends talks when you ask for `ask` and its limit is `limit`."""
    if ask <= limit:
        return 0.0
    return min(1.0, WALK_BASE + (1 - WALK_BASE) * (ask - limit) / (WALK_FULL * limit))


def concession(t: int, beta: float) -> float:
    """Share of the gap (opening -> ceiling) conceded by counter-offer t of ROUNDS."""
    return (t / ROUNDS) ** (1.0 / beta)


@dataclass
class Hidden:
    limit: int
    opening_share: float
    ceiling_share: float
    style: str


@dataclass
class Event:
    who: str  # "employer" or "you"
    kind: str  # offer, counter, final, ask, accept, decline, deal, walk
    amount: int | None
    text: str
    hint: str | None = None  # "above" or "within": what the employer's words reveal


@dataclass
class Negotiation:
    scenario: Scenario
    hidden: Hidden
    seed: int = 0
    round: int = 0  # counter-offers made so far (0 = only the opening offer)
    offers: list[int] = field(default_factory=list)  # offers[t] = the employer's offer at round t
    asks: list[int] = field(default_factory=list)
    hints: list[tuple[int, str]] = field(default_factory=list)  # (your ask, "above" | "within")
    events: list[Event] = field(default_factory=list)
    outcome: str | None = None  # "deal", "walked", "declined"
    salary: int | None = None
    _opening_exact: float = 0.0
    _rng: random.Random = field(default_factory=random.Random, repr=False)

    # ----- setup -------------------------------------------------------------------------
    @classmethod
    def start(cls, scenario: Scenario, seed: int = 0, style: str | None = None,
              limit: int | None = None) -> Negotiation:
        rng = random.Random(seed)
        lim = limit if limit is not None else floor_to(rng.uniform(scenario.low, scenario.high), scenario.step)
        hidden = Hidden(
            limit=lim,
            opening_share=rng.uniform(scenario.open_low, scenario.open_high),
            ceiling_share=rng.uniform(CEIL_LOW, CEIL_HIGH),
            style=style or rng.choice(sorted(STYLES)),
        )
        neg = cls(scenario=scenario, hidden=hidden, seed=seed, _rng=rng)
        neg._opening_exact = hidden.opening_share * hidden.limit
        opening = floor_to(neg._opening_exact, scenario.step)
        neg.offers.append(opening)
        neg._say("employer", "offer", opening, _opening_line(scenario, opening, rng))
        return neg

    # ----- the plan ------------------------------------------------------------------------
    def ceiling(self) -> int:
        return floor_to(self.hidden.ceiling_share * self.hidden.limit, self.scenario.step)

    def planned(self, t: int) -> int:
        """The offer the employer plans to make at counter-offer t."""
        top = self.hidden.ceiling_share * self.hidden.limit
        v = self._opening_exact + (top - self._opening_exact) * concession(t, STYLES[self.hidden.style])
        return max(self.offers[0], floor_to(v, self.scenario.step))

    @property
    def current_offer(self) -> int:
        return self.offers[-1]

    @property
    def is_final(self) -> bool:
        return self.round >= ROUNDS

    @property
    def done(self) -> bool:
        return self.outcome is not None

    # ----- your moves ----------------------------------------------------------------------
    def accept(self) -> None:
        self._require_open()
        self._say("you", "accept", self.current_offer, f"I accept {money(self.current_offer)}.")
        self._close("deal", self.current_offer)

    def decline(self) -> None:
        """Turn down the final offer and keep your fallback."""
        self._require_open()
        self._say("you", "decline", None, "I'll have to pass.")
        self._close("declined", self.scenario.fallback)

    def ask(self, amount: int) -> None:
        self._require_open()
        if self.is_final:
            raise ValueError("This is the final offer: accept or decline it.")
        amount = int(round(amount / self.scenario.step) * self.scenario.step)
        if amount <= self.current_offer:
            self.accept()
            return
        self.asks.append(amount)
        self._say("you", "ask", amount, f"Could you do {money(amount)}?")
        nxt = self.round + 1
        lim, rng, sc = self.hidden.limit, self._rng, self.scenario

        if amount <= self.planned(nxt) or (amount <= lim and nxt == ROUNDS):
            self.round = nxt
            self._say("employer", "deal", amount, rng.choice(DEAL_LINES).format(amt=money(amount)))
            self._close("deal", amount)
            return

        if amount > lim and rng.random() < walk_chance(amount, lim):
            self._say("employer", "walk", None, rng.choice(WALK_LINES[sc.kind]), hint="above")
            self.hints.append((amount, "above"))
            self._close("walked", sc.fallback)
            return

        hint = "within" if amount <= lim else "above"
        self.hints.append((amount, hint))
        self.round = nxt
        offer = self.planned(nxt)
        self.offers.append(offer)
        if nxt == ROUNDS:
            text = rng.choice(FINAL_LINES).format(amt=money(offer))
            self._say("employer", "final", offer, text, hint=hint)
        else:
            lines = WITHIN_LINES if hint == "within" else ABOVE_LINES
            self._say("employer", "counter", offer, rng.choice(lines).format(amt=money(offer)), hint=hint)

    # ----- helpers -------------------------------------------------------------------------
    def _require_open(self) -> None:
        if self.done:
            raise ValueError("This negotiation is over.")

    def _close(self, outcome: str, salary: int) -> None:
        self.outcome, self.salary = outcome, salary

    def _say(self, who: str, kind: str, amount: int | None, text: str, hint: str | None = None) -> None:
        self.events.append(Event(who, kind, amount, text, hint))

    def summary(self) -> dict:
        """What is revealed at the end."""
        h = self.hidden
        return {
            "outcome": self.outcome,
            "salary": self.salary,
            "limit": h.limit,
            "style": h.style,
            "opening": self.offers[0],
            "ceiling": self.ceiling(),
            "left_on_table": (h.limit - self.salary) if self.outcome == "deal" else None,
            "gain_vs_opening": (self.salary - self.offers[0]) if self.salary is not None else None,
        }


def money(x: float) -> str:
    return f"${x:,.0f}"


def _opening_line(sc: Scenario, amount: int, rng: random.Random) -> str:
    if sc.kind == "raise":
        return rng.choice([
            "Thanks for bringing this up. You've done good work this year. I can move you to {amt}.",
            "I appreciate you asking. Based on this year, I can offer you {amt}.",
        ]).format(amt=money(amount))
    return rng.choice([
        "We'd love to have you join as a {role}. We're offering {amt} a year.",
        "Great news: the team wants you as our next {role}. The offer is {amt}.",
    ]).format(amt=money(amount), role=sc.role)


DEAL_LINES = [
    "Deal. {amt} it is. Welcome aboard!",
    "We can make {amt} work. Congratulations!",
    "Okay, {amt}. I'll send the paperwork today.",
]
WITHIN_LINES = [
    "Let me see what I can do... I can go to {amt}.",
    "That's a fair point. How about {amt}?",
    "I hear you. I can move to {amt}.",
]
ABOVE_LINES = [
    "That's more than we have for this role. The best I can do right now is {amt}.",
    "Honestly, that's above our budget. I could do {amt}.",
    "We can't get there. I can offer {amt}.",
]
FINAL_LINES = [
    "I've gone as far as I can. {amt} is our final offer.",
    "This is my last move: {amt}. Take it or leave it.",
]
WALK_LINES = {
    "offer": [
        "I'm sorry, that's well beyond what we can pay. We've decided to go with another candidate.",
        "We're too far apart. I think we'll have to part ways here.",
    ],
    "raise": [
        "That's not something I can do this year. Let's revisit it next review cycle.",
        "We're too far apart on this. Let's park it for now.",
    ],
}
