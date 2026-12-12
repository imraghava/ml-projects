"""Retraining pipeline steps. Plain functions: Airflow orchestrates them, tests call them directly.

extract → validate → detect drift → (retrain → evaluate → promote | skip) → report
"""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from loan_recovery.data import CATEGORICAL_FEATURES, FEATURES, NUMERIC_FEATURES, TARGET, generate_portfolio
from loan_recovery.policy import Action, compare_strategies
from loan_recovery.train import build_baseline
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

ACTIONS = [
    Action("no_action", 0, 0.05),
    Action("auto_reminder", 2, 0.18),
    Action("agent_call", 45, 0.38),
    Action("field_visit", 180, 0.52),
    Action("legal_notice", 650, 0.61),
]

# ------------------------------------------------------------------ simulated data source
SHOCK_START, SHOCK_RAMP = 6, 6  # an economic shock starts in month 6 and fully develops over 6 months


def shock_level(month: int) -> float:
    return float(np.clip((month - SHOCK_START + 1) / SHOCK_RAMP, 0, 1))


def extract_month(month: int, rows: int = 4000) -> pd.DataFrame:
    """One month of new, labelled loans. From SHOCK_START the economy deteriorates.

    Covariate drift: credit scores fall and debt-to-income rises.
    Concept drift: highly leveraged, expensive loans start defaulting far more than history suggests.
    """
    df = generate_portfolio(rows, seed=1000 + month)
    s = shock_level(month)
    rng = np.random.default_rng(2000 + month)
    df["credit_score"] = (df["credit_score"] - 45 * s).clip(300, 850).round()
    df["debt_to_income"] = (df["debt_to_income"] * (1 + 0.35 * s)).clip(0, 1.5).round(3)
    stressed = (df["debt_to_income"] > 0.40) & (df["interest_rate"] > 0.12)
    p_extra = s * (0.08 + 0.30 * stressed)
    df[TARGET] = np.maximum(df[TARGET], rng.binomial(1, p_extra))
    df["month"] = month
    return df


# ------------------------------------------------------------------ data validation
@dataclass
class ValidationReport:
    passed: bool
    problems: list[str]


def validate(df: pd.DataFrame, reference: pd.DataFrame) -> ValidationReport:
    problems = []
    missing = [c for c in [*FEATURES, TARGET] if c not in df.columns]
    if missing:
        return ValidationReport(False, [f"missing columns: {missing}"])
    if len(df) < 500:
        problems.append(f"too few rows: {len(df)}")
    nulls = df[FEATURES].isna().mean()
    problems += [f"{c}: {v:.1%} nulls" for c, v in nulls.items() if v > 0.01]
    for c in CATEGORICAL_FEATURES:
        unseen = set(df[c].unique()) - set(reference[c].unique())
        if unseen:
            problems.append(f"{c}: unseen categories {sorted(unseen)}")
    if not df[TARGET].isin([0, 1]).all():
        problems.append("target is not binary")
    if (df["outstanding_balance"] < 0).any() or not df["credit_score"].between(300, 850).all():
        problems.append("values out of valid range")
    return ValidationReport(not problems, problems)


# ------------------------------------------------------------------ drift
def psi(expected: np.ndarray, actual: np.ndarray, bins: int = 10) -> float:
    """Population Stability Index on reference-decile bins. < 0.1 stable, 0.1–0.25 moderate, > 0.25 major."""
    edges = np.unique(np.quantile(expected, np.linspace(0, 1, bins + 1)))
    if len(edges) < 3:
        return 0.0
    edges[0], edges[-1] = -np.inf, np.inf
    e = np.histogram(expected, edges)[0] / len(expected)
    a = np.histogram(actual, edges)[0] / len(actual)
    e, a = np.clip(e, 1e-4, None), np.clip(a, 1e-4, None)
    return float(np.sum((a - e) * np.log(a / e)))


def drift_report(reference: pd.DataFrame, current: pd.DataFrame) -> dict[str, float]:
    return {c: round(psi(reference[c].to_numpy(float), current[c].to_numpy(float)), 4) for c in NUMERIC_FEATURES}


# ------------------------------------------------------------------ model registry
class Registry:
    """A tiny file-based model registry: versions/<n>/model.joblib + history.json + a 'current' pointer."""

    def __init__(self, root: str | Path):
        self.root = Path(root)
        (self.root / "versions").mkdir(parents=True, exist_ok=True)
        self.history_path = self.root / "history.json"

    @property
    def history(self) -> list[dict]:
        return json.loads(self.history_path.read_text()) if self.history_path.exists() else []

    def current(self) -> tuple[object, dict]:
        entry = next(e for e in reversed(self.history) if e["status"] == "production")
        return joblib.load(self.root / "versions" / str(entry["version"]) / "model.joblib"), entry

    def register(self, model, info: dict, production: bool) -> dict:
        history = self.history
        version = len(history) + 1
        vdir = self.root / "versions" / str(version)
        vdir.mkdir(parents=True, exist_ok=True)
        joblib.dump(model, vdir / "model.joblib")
        if production:
            for e in history:
                if e["status"] == "production":
                    e["status"] = "archived"
        entry = {
            "version": version,
            "status": "production" if production else "rejected",
            "registered_at": datetime.now(UTC).isoformat(timespec="seconds"),
            **info,
        }
        history.append(entry)
        self.history_path.write_text(json.dumps(history, indent=2))
        return entry

    def reset(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)
        (self.root / "versions").mkdir(parents=True, exist_ok=True)


# ------------------------------------------------------------------ train / evaluate / decide
def train(df: pd.DataFrame, seed: int = 0):
    return build_baseline(seed).fit(df[FEATURES], df[TARGET])


def score(model, df: pd.DataFrame) -> dict:
    """Quality on labelled data, plus net dollars recovered by project 03's collection policy."""
    p = model.predict_proba(df[FEATURES])[:, 1]
    table = compare_strategies(p, df, ACTIONS)
    value = float(table.loc[table.strategy.str.startswith("Model"), "net_value"].item())
    return {
        "roc_auc": round(float(roc_auc_score(df[TARGET], p)), 4),
        "pr_auc": round(float(average_precision_score(df[TARGET], p)), 4),
        "brier": round(float(brier_score_loss(df[TARGET], p)), 4),
        "predicted_rate": round(float(p.mean()), 4),
        "actual_rate": round(float(df[TARGET].mean()), 4),
        "net_value": round(value, 2),
    }


@dataclass
class Policy:
    psi_threshold: float = 0.10  # retrain if any feature's PSI exceeds this…
    calibration_gap: float = 0.03  # …or predicted and actual default rates differ by more than 3 points…
    roc_auc_drop: float = 0.03  # …or ranking quality falls this far below its deployment baseline
    min_brier_gain: float = 0.001  # promote only if the challenger's Brier score is lower by at least this
    window_months: int = 2  # train challengers on the most recent N months


def should_retrain(drift: dict[str, float], live: dict, baseline_roc_auc: float, policy: Policy) -> tuple[bool, str]:
    worst = max(drift, key=drift.get)
    gap = live["actual_rate"] - live["predicted_rate"]
    if drift[worst] > policy.psi_threshold:
        return True, f"drift: PSI({worst}) = {drift[worst]:.2f} > {policy.psi_threshold}"
    if abs(gap) > policy.calibration_gap:
        return True, (f"calibration: actual {live['actual_rate']:.1%} vs predicted {live['predicted_rate']:.1%}")
    if live["roc_auc"] < baseline_roc_auc - policy.roc_auc_drop:
        return True, f"performance: ROC-AUC {live['roc_auc']:.3f} < baseline {baseline_roc_auc:.3f}"
    return False, f"stable: max PSI {drift[worst]:.2f}, calibration gap {gap:+.1%}"


def promote(champion: dict, challenger: dict, policy: Policy) -> bool:
    """Brier rewards both ranking and calibration; never accept a ranking regression to get it."""
    return (
        challenger["brier"] <= champion["brier"] - policy.min_brier_gain
        and challenger["roc_auc"] >= champion["roc_auc"] - 0.005
    )
