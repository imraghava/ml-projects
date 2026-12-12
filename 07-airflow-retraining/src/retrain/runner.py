"""Stateful pipeline steps over a working directory. Used by the Airflow DAG and by the simulation.

<home>/
  reference.csv          data the production model was trained on (drift baseline)
  batches/month_XX.csv   monthly extracts
  registry/              versions/<n>/model.joblib + history.json
  runs.jsonl             one line per monthly run
"""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import pandas as pd
from loan_recovery.data import TARGET
from sklearn.model_selection import train_test_split

from .pipeline import (
    Policy,
    Registry,
    drift_report,
    extract_month,
    promote,
    score,
    should_retrain,
    train,
    validate,
)


def _paths(home: str | Path) -> dict[str, Path]:
    h = Path(home)
    (h / "batches").mkdir(parents=True, exist_ok=True)
    return {"home": h, "reference": h / "reference.csv", "batches": h / "batches", "runs": h / "runs.jsonl"}


def bootstrap(home: str | Path, seed: int = 42) -> dict:
    """Train and register the first production model if the registry is empty."""
    p = _paths(home)
    reg = Registry(p["home"] / "registry")
    if any(e["status"] == "production" for e in reg.history):
        return {"bootstrapped": False}
    df = extract_month(0, rows=12_000)
    tr, ho = train_test_split(df, test_size=0.25, stratify=df[TARGET], random_state=seed)
    model = train(tr, seed)
    baseline = score(model, ho)
    entry = reg.register(
        model,
        {
            "trained_on_months": [0],
            "eval": baseline,
            "baseline_roc_auc": baseline["roc_auc"],
            "reason": "initial model",
        },
        production=True,
    )
    tr.to_csv(p["reference"], index=False)
    return {"bootstrapped": True, "version": entry["version"], "baseline": baseline}


def extract(home: str | Path, month: int) -> str:
    p = _paths(home)
    path = p["batches"] / f"month_{month:02d}.csv"
    extract_month(month).to_csv(path, index=False)
    return str(path)


def _batch(home, month) -> pd.DataFrame:
    return pd.read_csv(_paths(home)["batches"] / f"month_{month:02d}.csv")


def validate_step(home: str | Path, month: int) -> dict:
    report = validate(_batch(home, month), pd.read_csv(_paths(home)["reference"]))
    if not report.passed:
        raise ValueError(f"data validation failed for month {month}: {report.problems}")
    return asdict(report)


def monitor(home: str | Path, month: int, policy: Policy | None = None) -> dict:
    policy = policy or Policy()
    p = _paths(home)
    batch, reference = _batch(home, month), pd.read_csv(p["reference"])
    model, entry = Registry(p["home"] / "registry").current()
    drift = drift_report(reference, batch)
    live = score(model, batch)
    retrain_needed, reason = should_retrain(drift, live, entry["baseline_roc_auc"], policy)
    return {
        "month": month,
        "production_version": entry["version"],
        "drift": drift,
        "live": live,
        "baseline_roc_auc": entry["baseline_roc_auc"],
        "retrain": retrain_needed,
        "reason": reason,
    }


def retrain_step(home: str | Path, month: int, reason: str, policy: Policy | None = None, seed: int = 0) -> dict:
    """Train a challenger on the recent window, compare on held-out rows of the newest month, maybe promote."""
    policy = policy or Policy()
    p = _paths(home)
    reg = Registry(p["home"] / "registry")
    champion, _ = reg.current()
    newest = _batch(home, month)
    fit_new, eval_new = train_test_split(newest, test_size=0.3, stratify=newest[TARGET], random_state=seed)
    batches = _paths(home)["batches"]
    older_months = [
        m for m in range(max(1, month - policy.window_months + 1), month) if (batches / f"month_{m:02d}.csv").exists()
    ]  # tolerate gaps (e.g. a skipped month)
    window = pd.concat([*(_batch(home, m) for m in older_months), fit_new], ignore_index=True)
    challenger = train(window, seed)
    s_champ, s_chal = score(champion, eval_new), score(challenger, eval_new)
    promoted = promote(s_champ, s_chal, policy)
    months = [*older_months, month]
    entry = reg.register(
        challenger,
        {
            "trained_on_months": months,
            "eval": s_chal,
            "champion_eval": s_champ,
            "baseline_roc_auc": s_chal["roc_auc"],
            "reason": reason,
        },
        production=promoted,
    )
    if promoted:
        window.to_csv(p["reference"], index=False)  # new drift baseline = what the new model learned from
    return {
        "promoted": promoted,
        "version": entry["version"],
        "champion": s_champ,
        "challenger": s_chal,
        "trained_on_months": months,
    }


def report(home: str | Path, month: int, monitoring: dict, retrain: dict | None) -> dict:
    p = _paths(home)
    worst = max(monitoring["drift"], key=monitoring["drift"].get)
    row = {
        "month": month,
        "production_version": monitoring["production_version"],
        "max_psi": monitoring["drift"][worst],
        "max_psi_feature": worst,
        "live": monitoring["live"],
        "decision": ("skip" if retrain is None else "promoted" if retrain["promoted"] else "rejected"),
        "reason": monitoring["reason"],
        "retrain": retrain,
    }
    with p["runs"].open("a") as fh:
        fh.write(json.dumps(row) + "\n")
    return row
