"""Versioned model bundle: the trained pipeline plus everything needed to trust it.

A bundle is a folder:

    model.joblib     the fitted scikit-learn pipeline (project 03's champion)
    metadata.json    version, training data summary, metrics, library versions,
                     input schema and the SHA-256 of model.joblib

Loading verifies the checksum, so a corrupted or swapped model file is refused
instead of silently serving wrong predictions.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

import joblib
from loan_recovery.policy import Action

MODEL_FILE, META_FILE = "model.joblib", "metadata.json"
# Collection actions and costs from project 03's configs/default.yaml
ACTIONS = [
    Action("no_action", 0, 0.05),
    Action("auto_reminder", 2, 0.18),
    Action("agent_call", 45, 0.38),
    Action("field_visit", 180, 0.52),
    Action("legal_notice", 650, 0.61),
]


class BundleIntegrityError(RuntimeError):
    """The model file does not match the checksum recorded at build time."""


@dataclass
class Bundle:
    model: object
    metadata: dict
    actions: list[Action]

    @property
    def version(self) -> str:
        return self.metadata["model_version"]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _git_sha() -> str:
    if os.environ.get("GIT_SHA"):
        return os.environ["GIT_SHA"][:7]
    try:
        return subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def build(out_dir: str | Path, n_rows: int = 20_000, seed: int = 42, model_version: str = "1.0.0") -> dict:
    """Train project 03's champion, evaluate it on a held-out split and write a bundle.

    Training-only libraries are imported here, so the serving image can skip them (XGBoost etc.).
    """
    import numpy as np
    import sklearn
    from loan_recovery.data import CATEGORICAL_FEATURES, FEATURES, NUMERIC_FEATURES, TARGET, generate_portfolio
    from loan_recovery.train import build_baseline
    from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
    from sklearn.model_selection import train_test_split

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    df = generate_portfolio(n_rows, seed)
    train, test = train_test_split(df, test_size=0.25, stratify=df[TARGET], random_state=seed)
    model = build_baseline(seed).fit(train[FEATURES], train[TARGET])
    p = model.predict_proba(test[FEATURES])[:, 1]

    joblib.dump(model, out / MODEL_FILE)
    num = train[NUMERIC_FEATURES]
    metadata = {
        "model_name": "loan-default-champion",
        "model_version": model_version,
        "algorithm": "logistic regression + domain features (project 03 champion)",
        "built_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "git_sha": _git_sha(),
        "training_data": {"rows": len(train), "seed": seed, "default_rate": round(float(train[TARGET].mean()), 4)},
        "metrics_holdout": {
            "roc_auc": round(float(roc_auc_score(test[TARGET], p)), 4),
            "pr_auc": round(float(average_precision_score(test[TARGET], p)), 4),
            "brier": round(float(brier_score_loss(test[TARGET], p)), 4),
            "rows": len(test),
        },
        "input_schema": {
            "numeric": {c: {"min": float(num[c].min()), "max": float(num[c].max())} for c in NUMERIC_FEATURES},
            "categorical": {c: sorted(map(str, train[c].unique())) for c in CATEGORICAL_FEATURES},
        },
        "actions": [asdict(a) for a in ACTIONS],
        "runtime": {
            "python": platform.python_version(),
            "scikit-learn": sklearn.__version__,
            "numpy": np.__version__,
            "loan-recovery": version("loan-recovery"),
        },
        "sha256": sha256(out / MODEL_FILE),
    }
    (out / META_FILE).write_text(json.dumps(metadata, indent=2))
    return metadata


def load(bundle_dir: str | Path) -> Bundle:
    path = Path(bundle_dir)
    metadata = json.loads((path / META_FILE).read_text())
    actual = sha256(path / MODEL_FILE)
    if actual != metadata["sha256"]:
        raise BundleIntegrityError(
            f"model.joblib checksum {actual[:12]}… does not match metadata "
            f"{metadata['sha256'][:12]}…; refusing to serve"
        )
    return Bundle(joblib.load(path / MODEL_FILE), metadata, [Action(**a) for a in metadata["actions"]])
