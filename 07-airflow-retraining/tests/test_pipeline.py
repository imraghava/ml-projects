import json

import numpy as np
import pytest

from retrain import runner
from retrain.pipeline import (
    Policy,
    Registry,
    extract_month,
    promote,
    psi,
    shock_level,
    should_retrain,
    train,
    validate,
)


def test_psi_is_zero_for_same_distribution_and_grows_with_shift():
    rng = np.random.default_rng(0)
    a = rng.normal(size=5000)
    assert psi(a, rng.normal(size=5000)) < 0.02
    assert psi(a, rng.normal(0.5, 1, 5000)) > 0.1
    assert psi(np.zeros(100), np.ones(100)) == 0.0  # degenerate reference: no bins, no false alarm


def test_shock_ramps_from_month_six():
    assert shock_level(5) == 0 and 0 < shock_level(6) < 1 and shock_level(11) == 1


def test_shock_lowers_scores_and_raises_defaults():
    calm, shocked = extract_month(3, 3000), extract_month(12, 3000)
    assert shocked["credit_score"].mean() < calm["credit_score"].mean() - 30
    assert shocked["defaulted"].mean() > calm["defaulted"].mean() + 0.1


def test_validation_flags_bad_data():
    ref = extract_month(0, 1000)
    bad = extract_month(1, 1000)
    bad.loc[:20, "credit_score"] = np.nan
    bad.loc[0, "region"] = "atlantis"
    report = validate(bad, ref)
    assert not report.passed and any("atlantis" in p for p in report.problems)
    assert validate(extract_month(1, 1000), ref).passed


def test_retrain_triggers():
    p = Policy()
    calm = {"roc_auc": 0.85, "actual_rate": 0.10, "predicted_rate": 0.10}
    assert not should_retrain({"credit_score": 0.01}, calm, 0.85, p)[0]
    assert should_retrain({"credit_score": 0.30}, calm, 0.85, p)[1].startswith("drift")
    assert should_retrain({"credit_score": 0.01}, {**calm, "actual_rate": 0.20}, 0.85, p)[1].startswith("calibration")
    assert should_retrain({"credit_score": 0.01}, {**calm, "roc_auc": 0.78}, 0.85, p)[1].startswith("performance")


def test_promotion_requires_better_brier_without_ranking_loss():
    p = Policy()
    champ = {"brier": 0.100, "roc_auc": 0.80}
    assert promote(champ, {"brier": 0.090, "roc_auc": 0.80}, p)
    assert not promote(champ, {"brier": 0.0995, "roc_auc": 0.80}, p)  # gain too small
    assert not promote(champ, {"brier": 0.090, "roc_auc": 0.75}, p)  # ranking got worse


def test_registry_keeps_one_production_model(tmp_path):
    reg = Registry(tmp_path)
    df = extract_month(0, 1500)
    m = train(df)
    reg.register(m, {"baseline_roc_auc": 0.8}, production=True)
    reg.register(m, {"baseline_roc_auc": 0.8}, production=False)
    reg.register(m, {"baseline_roc_auc": 0.8}, production=True)
    statuses = [e["status"] for e in reg.history]
    assert statuses == ["archived", "rejected", "production"]
    assert reg.current()[1]["version"] == 3


def test_runner_end_to_end(tmp_path):
    runner.bootstrap(tmp_path)
    for month in (1, 9):
        runner.extract(tmp_path, month)
        runner.validate_step(tmp_path, month)
        mon = runner.monitor(tmp_path, month)
        res = runner.retrain_step(tmp_path, month, mon["reason"]) if mon["retrain"] else None
        runner.report(tmp_path, month, mon, res)
    runs = [json.loads(line) for line in (tmp_path / "runs.jsonl").read_text().splitlines()]
    assert runs[0]["decision"] == "skip"
    assert runs[1]["decision"] in {"promoted", "rejected"}
    assert runs[1]["reason"].startswith(("drift", "calibration"))


def test_validate_step_raises_on_bad_batch(tmp_path):
    runner.bootstrap(tmp_path)
    path = runner.extract(tmp_path, 1)
    df = __import__("pandas").read_csv(path)
    df["credit_score"] = 999
    df.to_csv(path, index=False)
    with pytest.raises(ValueError, match="validation failed"):
        runner.validate_step(tmp_path, 1)
