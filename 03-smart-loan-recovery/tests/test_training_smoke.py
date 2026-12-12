"""Fast end-to-end smoke test: the full training run on a small portfolio."""

import json
from pathlib import Path

import yaml

from loan_recovery.train import run

CONFIG = Path(__file__).parents[1] / "configs" / "default.yaml"


def test_end_to_end_training(tmp_path, monkeypatch):
    cfg = yaml.safe_load(CONFIG.read_text())
    cfg["data"]["n_rows"] = 3_000
    cfg["model"]["xgboost"]["n_estimators"] = 60
    cfg["output_dir"] = str(tmp_path / "reports")
    cfg_path = tmp_path / "cfg.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg))
    monkeypatch.chdir(tmp_path)

    summary = run(cfg_path)

    champion = summary["model_selection"]["champion"]
    assert summary["test_metrics"][champion]["roc_auc"] > 0.75
    assert summary["policy"]["uplift_vs_rules"] > 0
    assert (tmp_path / "models" / "loan_recovery.joblib").exists()
    assert json.loads((tmp_path / "reports" / "metrics.json").read_text())["data"]["rows"] == 3_000
    for fig in ["roc_curve", "calibration", "strategy_comparison", "feature_importance"]:
        assert (tmp_path / "reports" / "figures" / f"{fig}.png").exists()
