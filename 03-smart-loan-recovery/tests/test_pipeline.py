import numpy as np
import pandas as pd
import pytest

from loan_recovery.data import FEATURES, TARGET, generate_portfolio, validate_schema
from loan_recovery.features import ENGINEERED_FEATURES, DomainFeatures, build_preprocessor
from loan_recovery.policy import (
    Action,
    choose_actions,
    expected_values,
    realised_value,
    rule_based_actions,
)

ACTIONS = [
    Action("no_action", 0, 0.05),
    Action("auto_reminder", 2, 0.18),
    Action("agent_call", 45, 0.38),
    Action("legal_notice", 650, 0.61),
]


@pytest.fixture(scope="module")
def portfolio() -> pd.DataFrame:
    return generate_portfolio(n_rows=2_000, seed=7)


def test_generator_is_deterministic():
    pd.testing.assert_frame_equal(generate_portfolio(300, seed=1), generate_portfolio(300, seed=1))


def test_generator_schema_and_default_rate(portfolio):
    validate_schema(portfolio)
    assert 0.05 < portfolio[TARGET].mean() < 0.40
    assert (portfolio["outstanding_balance"] <= portfolio["loan_amount"] * 1.2).all()


def test_validate_schema_rejects_missing_columns(portfolio):
    with pytest.raises(ValueError, match="missing columns"):
        validate_schema(portfolio.drop(columns=["credit_score"]))


def test_domain_features_have_no_nans(portfolio):
    out = DomainFeatures().transform(portfolio[FEATURES])
    assert set(ENGINEERED_FEATURES) <= set(out.columns)
    assert not out[ENGINEERED_FEATURES].isna().any().any()


def test_preprocessor_handles_unseen_category(portfolio):
    prep = build_preprocessor(scale_numeric=True).fit(portfolio[FEATURES])
    row = portfolio[FEATURES].head(1).copy()
    row["region"] = "offshore"
    assert np.isfinite(prep.transform(row)).all()


def test_low_risk_small_balance_gets_no_costly_action():
    chosen = choose_actions(np.array([0.01]), np.array([500.0]), ACTIONS)
    assert chosen[0] in {"no_action", "auto_reminder"}


def test_high_risk_large_balance_escalates():
    chosen = choose_actions(np.array([0.95]), np.array([80_000.0]), ACTIONS)
    assert chosen[0] == "legal_notice"


def test_chosen_action_maximises_expected_value():
    rng = np.random.default_rng(0)
    p, bal = rng.uniform(0, 1, 500), rng.uniform(100, 50_000, 500)
    ev = expected_values(p, bal, ACTIONS)
    chosen = choose_actions(p, bal, ACTIONS)
    idx = [[a.name for a in ACTIONS].index(c) for c in chosen]
    assert np.allclose(ev[np.arange(500), idx], ev.max(axis=1))


def test_realised_value_counts_costs_for_everyone():
    value = realised_value(np.array(["agent_call", "agent_call"]), np.array([0, 0]), np.array([1e4, 1e4]), ACTIONS)
    assert value == -90


def test_rule_based_tiers():
    assert list(rule_based_actions(np.array([0, 10, 45, 75, 200]))) == [
        "no_action",
        "auto_reminder",
        "agent_call",
        "field_visit",
        "legal_notice",
    ]
