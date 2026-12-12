"""Feature engineering and preprocessing pipelines."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .data import CATEGORICAL_FEATURES, NUMERIC_FEATURES

ENGINEERED_FEATURES = [
    "loan_to_income",
    "balance_ratio",
    "collateral_coverage",
    "is_30_dpd",
    "is_90_dpd",
    "payment_burden",
]


class DomainFeatures(BaseEstimator, TransformerMixin):
    """Adds credit-risk ratios that analysts reason about directly.

    Stateless, so it is safe inside cross-validation and at inference time.
    """

    def fit(self, X: pd.DataFrame, y=None):
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        X = X.copy()
        income = X["annual_income"].clip(lower=1)
        balance = X["outstanding_balance"].clip(lower=1)
        X["loan_to_income"] = X["loan_amount"] / income
        X["balance_ratio"] = X["outstanding_balance"] / X["loan_amount"].clip(lower=1)
        X["collateral_coverage"] = (X["collateral_value"] / balance).clip(upper=2.0)
        X["is_30_dpd"] = (X["days_past_due"] >= 30).astype(int)
        X["is_90_dpd"] = (X["days_past_due"] >= 90).astype(int)
        monthly_rate = X["interest_rate"] / 12
        remaining = (X["term_months"] - X["months_on_book"]).clip(lower=1)
        instalment = balance * monthly_rate / (1 - (1 + monthly_rate) ** -remaining)
        X["payment_burden"] = np.clip(instalment * 12 / income, 0, 5)
        return X


def build_preprocessor(scale_numeric: bool) -> Pipeline:
    """Domain features -> one-hot categoricals (+ optional scaling for linear models)."""
    numeric = NUMERIC_FEATURES + ENGINEERED_FEATURES
    numeric_step = StandardScaler() if scale_numeric else "passthrough"
    columns = ColumnTransformer(
        [
            ("num", numeric_step, numeric),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_FEATURES),
        ],
        verbose_feature_names_out=False,
    )
    return Pipeline([("domain", DomainFeatures()), ("columns", columns)])
