import numpy as np
import pytest
from loan_recovery.data import FEATURES, TARGET

from stacking.data import portfolio_03, portfolio_nonlinear
from stacking.evaluate import corrected_ttest, run_scenario
from stacking.models import BASE_LEARNERS, stacked


def test_corrected_ttest_is_more_conservative_than_naive():
    rng = np.random.default_rng(0)
    diffs = rng.normal(0.01, 0.01, size=10)
    _, p_corrected = corrected_ttest(diffs, n_train=8000, n_test=2000)
    from scipy import stats

    p_naive = stats.ttest_1samp(diffs, 0).pvalue
    assert p_corrected > p_naive


def test_corrected_ttest_handles_zero_variance():
    t, p = corrected_ttest(np.zeros(5), 100, 25)
    assert t == 0.0 and p == 1.0


def test_nonlinear_portfolio_keeps_features_and_changes_labels():
    a, b = portfolio_03(3000, 1), portfolio_nonlinear(3000, 1)
    assert a[FEATURES].equals(b[FEATURES])
    assert not a[TARGET].equals(b[TARGET])
    assert 0.08 < b[TARGET].mean() < 0.30


def test_stack_fits_and_uses_every_base_learner():
    df = portfolio_03(1500, 2)
    model = stacked(0).fit(df[FEATURES], df[TARGET])
    proba = model.predict_proba(df[FEATURES].head(10))[:, 1]
    assert proba.shape == (10,) and ((proba >= 0) & (proba <= 1)).all()
    assert len(model.final_estimator_.named_steps["lr"].coef_[0]) == len(BASE_LEARNERS)


@pytest.mark.slow
def test_scenario_end_to_end(tmp_path):
    (tmp_path / "figures").mkdir()
    s = run_scenario(portfolio_nonlinear(2000, 3), tmp_path, "t", folds=3, repeats=1, seed=3)
    assert s["decision"] in {"promote challenger", "keep champion"}
    assert set(s["test"]) == {*BASE_LEARNERS, "Stacked ensemble"}
    assert (tmp_path / "figures" / "paired_folds_t.png").exists()
