"""Data loading and synthetic portfolio generation.

The synthetic generator produces a consumer-lending portfolio with a realistic
schema and non-linear default behaviour (interactions, thresholds and noise),
so that model choice actually matters. Swap in a real portfolio by setting
``data.path`` in the config to a CSV with the same columns.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

TARGET = "defaulted"
ID_COL = "loan_id"

NUMERIC_FEATURES = [
    "loan_amount",
    "outstanding_balance",
    "interest_rate",
    "term_months",
    "annual_income",
    "debt_to_income",
    "credit_score",
    "employment_years",
    "missed_payments_12m",
    "days_past_due",
    "collateral_value",
    "num_open_accounts",
    "months_on_book",
]
CATEGORICAL_FEATURES = ["loan_type", "employment_type", "region", "channel"]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

LOAN_TYPES = ["personal", "auto", "home_improvement", "education", "business"]
EMPLOYMENT_TYPES = ["salaried", "self_employed", "contract", "unemployed"]
REGIONS = ["north", "south", "east", "west", "central"]
CHANNELS = ["branch", "online", "broker"]


def generate_portfolio(n_rows: int = 20_000, seed: int = 42) -> pd.DataFrame:
    """Generate a synthetic loan portfolio with a binary default label."""
    rng = np.random.default_rng(seed)

    loan_type = rng.choice(LOAN_TYPES, n_rows, p=[0.35, 0.25, 0.15, 0.15, 0.10])
    employment_type = rng.choice(EMPLOYMENT_TYPES, n_rows, p=[0.62, 0.18, 0.15, 0.05])
    region = rng.choice(REGIONS, n_rows)
    channel = rng.choice(CHANNELS, n_rows, p=[0.40, 0.45, 0.15])

    annual_income = np.round(rng.lognormal(mean=11.0, sigma=0.45, size=n_rows), -2)
    annual_income[employment_type == "unemployed"] *= 0.35
    credit_score = np.clip(rng.normal(680, 70, n_rows), 300, 850).round()
    loan_amount = np.round(np.clip(annual_income * rng.uniform(0.1, 0.9, n_rows), 1_000, 250_000), -2)
    term_months = rng.choice([12, 24, 36, 48, 60, 84], n_rows)
    months_on_book = np.minimum(rng.integers(1, 84, n_rows), term_months)
    amortised = 1 - months_on_book / term_months
    outstanding_balance = np.round(loan_amount * np.clip(amortised + rng.normal(0, 0.05, n_rows), 0.02, 1), 2)
    interest_rate = np.round(np.clip(0.30 - (credit_score - 300) / 2_750 + rng.normal(0, 0.015, n_rows), 0.03, 0.32), 4)
    debt_to_income = np.round(np.clip(rng.beta(2.2, 5.0, n_rows) + loan_amount / annual_income * 0.15, 0, 1.2), 3)
    employment_years = np.round(np.clip(rng.gamma(2.0, 3.0, n_rows), 0, 40), 1)
    employment_years[employment_type == "unemployed"] = 0
    num_open_accounts = rng.poisson(4, n_rows)

    collateral_ratio = np.where(
        np.isin(loan_type, ["auto", "home_improvement"]),
        rng.uniform(0.6, 1.3, n_rows),
        np.where(loan_type == "business", rng.uniform(0.0, 0.8, n_rows), 0.0),
    )
    collateral_value = np.round(outstanding_balance * collateral_ratio, 2)

    # Latent credit stress drives both delinquency signals and default.
    stress = (
        -0.012 * (credit_score - 680)
        + 2.4 * (debt_to_income - 0.35)
        + 0.9 * (employment_type == "unemployed")
        + 0.35 * (employment_type == "contract")
        + 0.25 * (channel == "broker")
        - 0.04 * np.minimum(employment_years, 15)
        + rng.normal(0, 0.6, n_rows)
    )
    missed_payments_12m = np.clip(rng.poisson(np.exp(0.6 * stress - 0.3)), 0, 12)
    days_past_due = np.where(
        missed_payments_12m == 0,
        0,
        np.clip(missed_payments_12m * 30 * rng.uniform(0.5, 1.2, n_rows), 0, 360),
    ).round()

    # Non-linear default process: threshold on DPD, interaction of DTI x rate,
    # collateral protection, and a "stressed segment" effect.
    logit = (
        -3.1
        + 1.1 * stress
        + 1.4 * (days_past_due >= 90)
        + 0.6 * (days_past_due >= 30)
        + 3.0 * np.maximum(debt_to_income - 0.45, 0) * (interest_rate > 0.15)
        - 1.2 * np.minimum(collateral_ratio, 1.0)
        + 0.5 * ((loan_type == "education") & (employment_years < 2))
        + 0.4 * (region == "south") * (employment_type == "self_employed")
    )
    p_default = 1 / (1 + np.exp(-logit))
    defaulted = rng.binomial(1, p_default)

    df = pd.DataFrame(
        {
            ID_COL: [f"L{idx:06d}" for idx in range(n_rows)],
            "loan_amount": loan_amount,
            "outstanding_balance": outstanding_balance,
            "interest_rate": interest_rate,
            "term_months": term_months,
            "annual_income": annual_income,
            "debt_to_income": debt_to_income,
            "credit_score": credit_score,
            "employment_years": employment_years,
            "missed_payments_12m": missed_payments_12m,
            "days_past_due": days_past_due,
            "collateral_value": collateral_value,
            "num_open_accounts": num_open_accounts,
            "months_on_book": months_on_book,
            "loan_type": loan_type,
            "employment_type": employment_type,
            "region": region,
            "channel": channel,
            TARGET: defaulted,
        }
    )
    return df


def validate_schema(df: pd.DataFrame) -> None:
    """Fail fast if the input frame is missing required columns or has bad values."""
    missing = [c for c in [*FEATURES, TARGET] if c not in df.columns]
    if missing:
        raise ValueError(f"Input data is missing columns: {missing}")
    if not set(df[TARGET].unique()) <= {0, 1}:
        raise ValueError(f"'{TARGET}' must be binary 0/1")
    if (df["outstanding_balance"] < 0).any():
        raise ValueError("outstanding_balance cannot be negative")


def load_data(path: str | Path | None, n_rows: int, seed: int) -> pd.DataFrame:
    """Load a portfolio CSV, or generate a synthetic one when no path is given."""
    df = pd.read_csv(path) if path else generate_portfolio(n_rows=n_rows, seed=seed)
    validate_schema(df)
    return df
