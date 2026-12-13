import numpy as np
import pandas as pd
import pytest

from featsel import selectors as S
from featsel.data import N_CONST, N_FLAGS, N_NOISE, N_REDUNDANT, make_wide

TRUE_DRIVERS = {
    "debt_to_income",
    "credit_score",
    "missed_payments_12m",
    "collateral_coverage",
    "is_30_dpd",
    "is_90_dpd",
    "days_past_due",
    "interest_rate",
    "collateral_value",
    "employment_years",
}


@pytest.fixture(scope="module")
def wide():
    return make_wide(n_rows=4000, seed=3)


def test_wide_data_has_known_groups(wide):
    X, y, groups = wide
    assert len(groups["redundant"]) == N_REDUNDANT
    assert len(groups["junk"]) == N_NOISE + N_CONST + N_FLAGS
    assert X.shape[1] == sum(len(v) for v in groups.values())
    assert not X.isna().any().any() and set(y.unique()) == {0, 1}


def test_quasi_constant_drops_rare_flags(wide):
    X, _, _ = wide
    kept = set(S.quasi_constant(X))
    assert not any(c.startswith("rare_flag_") for c in kept)
    assert "credit_score" in kept


def test_correlation_filter_keeps_originals_and_drops_copies(wide):
    X, _, groups = wide
    kept = set(S.correlation_filter(X[groups["signal"] + groups["redundant"]]))
    assert "credit_score" in kept and "debt_to_income" in kept
    assert len(kept & set(groups["redundant"])) < N_REDUNDANT * 0.2


def test_l1_model_is_sparse():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(600, 40))
    y = (X[:, 0] + 0.5 * X[:, 1] + rng.normal(size=600) > 0).astype(int)
    coef = S.l1_model(0.05).fit(X, y).coef_[0]
    assert (np.abs(coef) > 1e-6).sum() < 10 and abs(coef[0]) > 0


def test_recommended_pipeline_keeps_signal_and_drops_junk(wide):
    X, y, groups = wide
    sel = S.recommended(X, y, C=0.02, seed=0)
    kept = set(sel.columns)
    assert kept, "selected nothing"
    assert not kept & set(groups["junk"])
    assert len(kept & TRUE_DRIVERS) >= 3


def test_selection_scores_align_with_columns(wide):
    X, y, _ = wide
    small = X.iloc[:, :60]
    sel = S.stability_selection(small, y, C=0.05, n_boot=5)
    assert isinstance(sel.scores, pd.Series) and list(sel.scores.index) == list(small.columns)
