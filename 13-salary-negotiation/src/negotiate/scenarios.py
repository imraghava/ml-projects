"""Practice scenarios.

The salary ranges are illustrative round numbers for practice, not market data.
``fallback`` is what you end up with if talks fail: your current pay for a raise,
or the job you already have for a new offer. A boss opens at 82-92% of its limit for a
new job, and closer (92-97%) for a raise, so a raise never starts below your current pay.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Scenario:
    id: str
    kind: str  # "offer" or "raise"
    title: str
    role: str
    boss: str  # who you are talking to
    low: int  # the lowest the employer's hidden budget can be
    high: int  # the highest it can be
    fallback: int  # what you get if talks fail
    step: int = 1000  # offers are rounded to this
    open_low: float = 0.82  # the opening offer is open_low..open_high of the hidden limit
    open_high: float = 0.92


SCENARIOS: list[Scenario] = [
    Scenario("swe-offer", "offer", "New job offer", "Software Engineer", "Priya, the hiring manager",
             low=110_000, high=150_000, fallback=88_000),
    Scenario("analyst-raise", "raise", "Asking for a raise", "Data Analyst", "Mark, your manager",
             low=77_000, high=88_000, fallback=70_000, open_low=0.92, open_high=0.97),
    Scenario("nurse-offer", "offer", "New job offer", "Registered Nurse", "Dana, the nurse recruiter",
             low=78_000, high=98_000, fallback=62_000),
    Scenario("marketing-offer", "offer", "New job offer", "Marketing Manager", "Luis, the VP of Marketing",
             low=95_000, high=125_000, fallback=76_000),
]

BY_ID = {s.id: s for s in SCENARIOS}


def get(scenario_id: str) -> Scenario:
    return BY_ID[scenario_id]
