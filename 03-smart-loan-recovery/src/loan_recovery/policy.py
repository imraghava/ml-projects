"""Cost-aware recovery policy.

For each borrower we pick the collection action that maximises expected net value:

    E[value | action] = P(default) * balance * recovery_rate(action) - cost(action)

``P(default)`` comes from the calibrated model, so the decision is only as good
as the calibration; that is why calibration is evaluated alongside AUC.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Action:
    name: str
    cost: float
    base_recovery: float


def actions_from_config(cfg: dict) -> list[Action]:
    return [Action(name, float(v["cost"]), float(v["base_recovery"])) for name, v in cfg.items()]


def expected_values(p_default: np.ndarray, balance: np.ndarray, actions: list[Action]) -> np.ndarray:
    """Matrix (n_borrowers x n_actions) of expected net value for each action."""
    p = np.asarray(p_default, dtype=float)[:, None]
    b = np.asarray(balance, dtype=float)[:, None]
    rec = np.array([a.base_recovery for a in actions])[None, :]
    cost = np.array([a.cost for a in actions])[None, :]
    return p * b * rec - cost


def choose_actions(p_default: np.ndarray, balance: np.ndarray, actions: list[Action]) -> np.ndarray:
    """Return the name of the value-maximising action for every borrower."""
    ev = expected_values(p_default, balance, actions)
    names = np.array([a.name for a in actions])
    return names[ev.argmax(axis=1)]


def realised_value(chosen: np.ndarray, defaulted: np.ndarray, balance: np.ndarray, actions: list[Action]) -> float:
    """Net value actually achieved on labelled data: recoveries on defaulters minus all action costs."""
    lookup = {a.name: a for a in actions}
    rec = np.array([lookup[c].base_recovery for c in chosen])
    cost = np.array([lookup[c].cost for c in chosen])
    return float(np.sum(defaulted * balance * rec) - np.sum(cost))


def rule_based_actions(days_past_due: np.ndarray) -> np.ndarray:
    """Typical pre-ML collections playbook, driven only by days past due."""
    dpd = np.asarray(days_past_due)
    return np.select(
        [dpd >= 120, dpd >= 60, dpd >= 30, dpd > 0],
        ["legal_notice", "field_visit", "agent_call", "auto_reminder"],
        default="no_action",
    )


def compare_strategies(
    p_default: np.ndarray, test: pd.DataFrame, actions: list[Action], target: str = "defaulted"
) -> pd.DataFrame:
    """Benchmark the model-driven policy against common alternatives."""
    y = test[target].to_numpy()
    bal = test["outstanding_balance"].to_numpy()
    n = len(test)
    strategies = {
        "Model-driven (expected value)": choose_actions(p_default, bal, actions),
        "Rule-based (days past due)": rule_based_actions(test["days_past_due"].to_numpy()),
        "Everyone gets an agent call": np.full(n, "agent_call"),
        "Everyone gets an auto reminder": np.full(n, "auto_reminder"),
        "Oracle (perfect foresight)": choose_actions(y.astype(float), bal, actions),
    }
    rows = []
    for name, chosen in strategies.items():
        lookup = {a.name: a for a in actions}
        rows.append(
            {
                "strategy": name,
                "net_value": realised_value(chosen, y, bal, actions),
                "total_cost": float(sum(lookup[c].cost for c in chosen)),
                "share_contacted": float(np.mean(chosen != "no_action")),
            }
        )
    return pd.DataFrame(rows)
