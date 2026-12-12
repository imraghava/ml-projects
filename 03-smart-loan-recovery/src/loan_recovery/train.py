"""End-to-end training: data -> models -> evaluation -> policy -> artefacts."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import yaml
from sklearn.calibration import CalibratedClassifierCV
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier

from . import evaluate
from .data import FEATURES, ID_COL, TARGET, load_data
from .features import build_preprocessor
from .policy import actions_from_config, choose_actions, compare_strategies

log = logging.getLogger(__name__)


def load_config(path: str | Path) -> dict:
    with open(path) as fh:
        return yaml.safe_load(fh)


def build_baseline(seed: int) -> Pipeline:
    return Pipeline(
        [
            ("prep", build_preprocessor(scale_numeric=True)),
            ("clf", LogisticRegression(max_iter=2_000, C=1.0, random_state=seed)),
        ]
    )


def build_xgboost(params: dict, seed: int, scale_pos_weight: float) -> Pipeline:
    clf = XGBClassifier(
        **params,
        objective="binary:logistic",
        eval_metric="auc",
        tree_method="hist",
        scale_pos_weight=scale_pos_weight,
        random_state=seed,
        n_jobs=2,
    )
    return Pipeline([("prep", build_preprocessor(scale_numeric=False)), ("clf", clf)])


def run(config_path: str | Path) -> dict:
    cfg = load_config(config_path)
    seed = cfg["seed"]
    out = Path(cfg["output_dir"])
    (out / "figures").mkdir(parents=True, exist_ok=True)

    df = load_data(cfg["data"]["path"] or None, cfg["data"]["n_rows"], seed)
    train, test = train_test_split(df, test_size=cfg["data"]["test_size"], stratify=df[TARGET], random_state=seed)
    X_train, y_train = train[FEATURES], train[TARGET]
    X_test, y_test = test[FEATURES], test[TARGET]
    log.info("Train %d rows, test %d rows, default rate %.1f%%", len(train), len(test), 100 * y_train.mean())

    spw = float((1 - y_train.mean()) / y_train.mean())
    candidates = {
        "Logistic regression": build_baseline(seed),
        "XGBoost (calibrated)": CalibratedClassifierCV(
            build_xgboost(cfg["model"]["xgboost"], seed, spw), method=cfg["model"]["calibration"], cv=5
        ),
    }

    # Champion selection on the training set only (5-fold CV, PR-AUC because
    # defaults are the minority class). The test set is touched once, at the end.
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
    cv_pr_auc = {
        name: round(float(cross_val_score(est, X_train, y_train, cv=folds, scoring="average_precision").mean()), 4)
        for name, est in candidates.items()
    }
    champion_name = max(cv_pr_auc, key=cv_pr_auc.get)
    log.info("CV PR-AUC: %s -> champion: %s", cv_pr_auc, champion_name)

    fitted_models = {name: est.fit(X_train, y_train) for name, est in candidates.items()}
    scores = {name: m.predict_proba(X_test)[:, 1] for name, m in fitted_models.items()}
    metrics = {name: evaluate.classification_metrics(y_test.to_numpy(), s) for name, s in scores.items()}

    actions = actions_from_config(cfg["actions"])
    p_test = scores[champion_name]
    strategies = compare_strategies(p_test, test, actions)
    model_value = strategies.loc[strategies.strategy.str.startswith("Model"), "net_value"].item()
    rule_value = strategies.loc[strategies.strategy.str.startswith("Rule"), "net_value"].item()
    oracle_value = strategies.loc[strategies.strategy.str.startswith("Oracle"), "net_value"].item()

    chosen = choose_actions(p_test, test["outstanding_balance"].to_numpy(), actions)
    action_mix = pd.Series(chosen).value_counts(normalize=True).round(4).to_dict()

    # Feature importance from the first calibrated fold's underlying XGBoost.
    fitted = fitted_models["XGBoost (calibrated)"].calibrated_classifiers_[0].estimator
    names = list(fitted.named_steps["prep"].named_steps["columns"].get_feature_names_out())
    importances = fitted.named_steps["clf"].feature_importances_

    evaluate.plot_roc(y_test, scores, out / "figures" / "roc_curve.png")
    evaluate.plot_calibration(y_test, scores, out / "figures" / "calibration.png")
    evaluate.plot_strategies(strategies, out / "figures" / "strategy_comparison.png")
    evaluate.plot_feature_importance(names, importances, out / "figures" / "feature_importance.png")

    summary = {
        "data": {
            "rows": len(df),
            "train_rows": len(train),
            "test_rows": len(test),
            "default_rate": round(float(df[TARGET].mean()), 4),
            "source": cfg["data"]["path"] or "synthetic",
        },
        "model_selection": {"cv_pr_auc": cv_pr_auc, "champion": champion_name},
        "test_metrics": metrics,
        "policy": {
            "model_net_value": round(model_value, 2),
            "rule_based_net_value": round(rule_value, 2),
            "uplift_vs_rules": round(model_value - rule_value, 2),
            "uplift_vs_rules_pct": round(100 * (model_value - rule_value) / abs(rule_value), 2),
            "share_of_oracle_captured_pct": round(100 * model_value / oracle_value, 2),
            "action_mix": action_mix,
        },
    }
    (out / "metrics.json").write_text(json.dumps(summary, indent=2))
    strategies.round(2).to_csv(out / "strategy_comparison.csv", index=False)
    pd.DataFrame({ID_COL: test[ID_COL], "p_default": np.round(p_test, 4), "action": chosen}).head(200).to_csv(
        out / "sample_decisions.csv", index=False
    )

    model_dir = Path("models")
    model_dir.mkdir(exist_ok=True)
    joblib.dump(
        {"model": fitted_models[champion_name], "model_name": champion_name, "actions": actions, "features": FEATURES},
        model_dir / "loan_recovery.joblib",
    )
    log.info("Saved model and reports. Net value uplift vs rules: %.1f%%", summary["policy"]["uplift_vs_rules_pct"])
    return summary
