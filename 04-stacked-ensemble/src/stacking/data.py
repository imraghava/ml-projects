"""Two portfolios: project 03's (mostly linear in its engineered features) and a non-linear variant."""

from __future__ import annotations

import numpy as np
import pandas as pd
from loan_recovery.data import TARGET, generate_portfolio


def portfolio_03(n_rows: int, seed: int) -> pd.DataFrame:
    return generate_portfolio(n_rows, seed)


def portfolio_nonlinear(n_rows: int, seed: int) -> pd.DataFrame:
    """Same borrowers, but default driven by thresholds and interactions a linear model can't express."""
    df = generate_portfolio(n_rows, seed)
    rng = np.random.default_rng(seed + 1)
    dti, score, rate = df["debt_to_income"], df["credit_score"], df["interest_rate"]
    lti = df["loan_amount"] / df["annual_income"].clip(lower=1)
    logit = (
        -4.2
        + 2.2 * ((dti > 0.45) & (rate > 0.16))  # interaction: stretched AND expensive
        + 1.6 * ((score < 620) ^ (df["employment_years"] < 2))  # XOR: one weakness hurts, two cancel
        + 1.4 * np.sin(lti * 6) ** 2  # non-monotonic in loan-to-income
        + 1.2 * (df["days_past_due"].between(30, 89))  # mid-delinquency band only
        + 1.0 * ((df["region"] == "south") & (df["channel"] == "broker"))
        - 1.5 * (df["collateral_value"] > df["outstanding_balance"])
    )
    df[TARGET] = rng.binomial(1, 1 / (1 + np.exp(-logit)))
    return df


SCENARIOS = {"Project 03 portfolio": portfolio_03, "Non-linear portfolio": portfolio_nonlinear}
