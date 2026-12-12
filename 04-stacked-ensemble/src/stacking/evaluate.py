"""Champion vs. challenger: paired repeated cross-validation, held-out test and business value."""

from __future__ import annotations

import json
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from loan_recovery.data import FEATURES, TARGET  # noqa: E402
from loan_recovery.policy import Action, compare_strategies  # noqa: E402
from scipy import stats  # noqa: E402
from sklearn.base import clone  # noqa: E402
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score  # noqa: E402
from sklearn.model_selection import RepeatedStratifiedKFold, train_test_split  # noqa: E402

from .data import SCENARIOS  # noqa: E402
from .models import all_models  # noqa: E402

CHAMPION, CHALLENGER = "Logistic regression", "Stacked ensemble"
# Same collection costs as project 03's configs/default.yaml
ACTIONS = [
    Action("no_action", 0, 0.05),
    Action("auto_reminder", 2, 0.18),
    Action("agent_call", 45, 0.38),
    Action("field_visit", 180, 0.52),
    Action("legal_notice", 650, 0.61),
]


def metrics(y, p) -> dict:
    return {
        "pr_auc": float(average_precision_score(y, p)),
        "roc_auc": float(roc_auc_score(y, p)),
        "brier": float(brier_score_loss(y, p)),
    }


def corrected_ttest(diffs: np.ndarray, n_train: int, n_test: int) -> tuple[float, float]:
    """Nadeau & Bengio corrected resampled t-test.

    CV folds overlap, so a plain paired t-test is overconfident. The variance
    correction (1/k + n_test/n_train) accounts for that overlap.
    """
    k = len(diffs)
    var = np.var(diffs, ddof=1) * (1 / k + n_test / n_train)
    t = float(np.mean(diffs) / np.sqrt(var)) if var > 0 else 0.0
    p = float(2 * stats.t.sf(abs(t), df=k - 1))
    return t, p


def run(
    out_dir: str | Path = "reports", n_rows: int = 20_000, folds: int = 5, repeats: int = 2, seed: int = 42
) -> dict:
    out = Path(out_dir)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    results = {}
    for i, (name, make) in enumerate(SCENARIOS.items()):
        slug = "p03" if i == 0 else "nonlinear"
        results[name] = run_scenario(make(n_rows, seed), out, slug, folds, repeats if i == 0 else 1, seed)
    (out / "metrics.json").write_text(json.dumps(results, indent=2))
    return results


def run_scenario(df, out: Path, slug: str, folds: int, repeats: int, seed: int) -> dict:
    train, test = train_test_split(df, test_size=0.25, stratify=df[TARGET], random_state=seed)
    X, y = train[FEATURES], train[TARGET].to_numpy()
    models = all_models(seed)

    # 1) Paired repeated CV on the training set only.
    cv = RepeatedStratifiedKFold(n_splits=folds, n_repeats=repeats, random_state=seed)
    per_fold = {name: [] for name in models}
    for tr, va in cv.split(X, y):
        for name, model in models.items():
            m = clone(model).fit(X.iloc[tr], y[tr])
            per_fold[name].append(metrics(y[va], m.predict_proba(X.iloc[va])[:, 1]))
    cv_summary = {
        name: {k: round(float(np.mean([f[k] for f in rows])), 4) for k in ("pr_auc", "roc_auc", "brier")}
        for name, rows in per_fold.items()
    }
    diffs = np.array([c["pr_auc"] - b["pr_auc"] for c, b in zip(per_fold[CHALLENGER], per_fold[CHAMPION], strict=True)])
    n_val = len(y) // folds
    t, p = corrected_ttest(diffs, len(y) - n_val, n_val)
    paired = {
        "metric": "pr_auc",
        "mean_gain": round(float(diffs.mean()), 4),
        "wins": int((diffs > 0).sum()),
        "folds": len(diffs),
        "corrected_t": round(t, 3),
        "p_value": round(p, 4),
    }

    # 2) Held-out test set, used once.
    test_scores, probs, fit_seconds = {}, {}, {}
    for name, model in models.items():
        t0 = time.perf_counter()
        fitted = clone(model).fit(X, y)
        fit_seconds[name] = round(time.perf_counter() - t0, 1)
        probs[name] = fitted.predict_proba(test[FEATURES])[:, 1]
        test_scores[name] = {k: round(v, 4) for k, v in metrics(test[TARGET], probs[name]).items()}
        if name == CHALLENGER:
            meta = fitted.final_estimator_.named_steps["lr"].coef_[0]
            meta_weights = dict(zip(fitted.named_estimators_.keys(), [round(float(w), 3) for w in meta], strict=True))

    # 3) Business value through project 03's expected-value recovery policy.
    value = {}
    for name in (CHAMPION, CHALLENGER):
        table = compare_strategies(probs[name], test, ACTIONS)
        value[name] = round(float(table.loc[table.strategy.str.startswith("Model"), "net_value"].item()), 2)

    base = [n for n in models if n != CHALLENGER]
    corr = np.corrcoef([probs[n] for n in base])
    promote = paired["mean_gain"] > 0 and paired["p_value"] < 0.05 and value[CHALLENGER] > value[CHAMPION]
    summary = {
        "data": {
            "rows": len(df),
            "train": len(train),
            "test": len(test),
            "default_rate": round(float(df[TARGET].mean()), 4),
        },
        "cv": {"folds": folds, "repeats": repeats, "mean": cv_summary, "paired_vs_champion": paired},
        "test": test_scores,
        "fit_seconds": fit_seconds,
        "policy_net_value": value,
        "meta_weights": meta_weights,
        "base_prediction_correlation": {
            f"{a} ~ {b}": round(float(corr[i, j]), 3) for i, a in enumerate(base) for j, b in enumerate(base) if i < j
        },
        "decision": "promote challenger" if promote else "keep champion",
    }
    plot_folds(per_fold, out / "figures" / f"paired_folds_{slug}.png", paired)
    plot_test(test_scores, out / "figures" / f"test_scores_{slug}.png", len(test))
    return summary


COLORS = {
    "Logistic regression": "#2563eb",
    "XGBoost": "#f59e0b",
    "Random forest": "#8a8f98",
    "Stacked ensemble": "#16a34a",
}


def plot_folds(per_fold: dict, path: Path, paired: dict) -> None:
    champ = [f["pr_auc"] for f in per_fold[CHAMPION]]
    chal = [f["pr_auc"] for f in per_fold[CHALLENGER]]
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    for a, b in zip(champ, chal, strict=True):
        ax.plot([0, 1], [a, b], color="#16a34a" if b > a else "#ef4444", alpha=0.7, lw=1.5)
    ax.scatter([0] * len(champ), champ, color=COLORS[CHAMPION], zorder=3, s=30)
    ax.scatter([1] * len(chal), chal, color=COLORS[CHALLENGER], zorder=3, s=30)
    ax.set_xticks([0, 1], ["Champion\n(logistic regression)", "Challenger\n(stacked ensemble)"])
    ax.set_xlim(-0.4, 1.4)
    ax.set_ylabel("PR-AUC on validation fold")
    ax.set_title(
        f"Paired folds: challenger wins {paired['wins']}/{paired['folds']}, p = {paired['p_value']:.3f}",
        loc="left",
        fontweight="bold",
        fontsize=11,
    )
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_test(scores: dict, path: Path, n_test: int) -> None:
    names = list(scores)
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    for ax, key, label in (
        (axes[0], "pr_auc", "PR-AUC (higher is better)"),
        (axes[1], "brier", "Brier score (lower is better)"),
    ):
        vals = [scores[n][key] for n in names]
        bars = ax.barh(names[::-1], vals[::-1], color=[COLORS[n] for n in names[::-1]])
        for b, v in zip(bars, vals[::-1], strict=True):
            ax.text(b.get_width(), b.get_y() + b.get_height() / 2, f" {v:.4f}", va="center", fontsize=9)
        lo, hi = min(vals), max(vals)
        ax.set_xlim(lo - (hi - lo) * 1.5 - 1e-3, hi + (hi - lo) * 1.2 + 1e-3)
        ax.set_title(label, loc="left", fontweight="bold", fontsize=11)
        ax.spines[["top", "right"]].set_visible(False)
    axes[1].set_yticks([])
    fig.suptitle(f"Held-out test set ({n_test:,} loans)", x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
