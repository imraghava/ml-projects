"""Run every selector, score it on held-out data and against the known ground truth."""

from __future__ import annotations

import json
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import average_precision_score, roc_auc_score  # noqa: E402
from sklearn.model_selection import train_test_split  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402
from xgboost import XGBClassifier  # noqa: E402

from . import selectors as S  # noqa: E402
from .data import make_wide  # noqa: E402

K_GRID = [5, 10, 15, 20, 30, 50, 100, 200, 400]


def fit_score(Xtr, ytr, Xte, yte, cols, seed=0) -> dict:
    out = {}
    lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000))
    xgb = XGBClassifier(
        n_estimators=300,
        max_depth=4,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        tree_method="hist",
        random_state=seed,
        n_jobs=2,
    )
    for name, model in (("logreg", lr), ("xgboost", xgb)):
        t = time.perf_counter()
        model.fit(Xtr[cols], ytr)
        fit_s = time.perf_counter() - t
        p = model.predict_proba(Xte[cols])[:, 1]
        out[name] = {
            "roc_auc": round(float(roc_auc_score(yte, p)), 4),
            "pr_auc": round(float(average_precision_score(yte, p)), 4),
            "fit_seconds": round(fit_s, 2),
        }
    return out


def ground_truth(cols: list[str], groups: dict) -> dict:
    s = set(cols)
    return {
        "kept": len(cols),
        "signal_kept": len(s & set(groups["signal"])),
        "redundant_kept": len(s & set(groups["redundant"])),
        "junk_kept": len(s & set(groups["junk"])),
    }


def run(out_dir: str | Path = "reports", n_rows: int = 12_000, seed: int = 42) -> dict:
    out = Path(out_dir)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    X, y, groups = make_wide(n_rows, seed)
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.25, stratify=y, random_state=seed)

    results, selections = {}, {}
    t = time.perf_counter()
    l1 = S.l1_logistic(Xtr, ytr)
    timings = {"L1 / Lasso logistic": time.perf_counter() - t}
    for fn in (S.filter_methods, S.tree_importance, S.permutation):
        t = time.perf_counter()
        sel = fn(Xtr, ytr)
        timings[sel.name] = time.perf_counter() - t
        selections[sel.name] = sel
    t = time.perf_counter()
    stab = S.stability_selection(Xtr, ytr, C=l1.C)
    timings[stab.name] = time.perf_counter() - t
    t = time.perf_counter()
    rec = S.recommended(Xtr, ytr, C=l1.C)
    timings[rec.name] = time.perf_counter() - t
    selections = {
        "All columns": S.Selection("All columns", list(X.columns)),
        **selections,
        l1.name: l1,
        stab.name: stab,
        rec.name: rec,
    }

    for name, sel in selections.items():
        results[name] = {
            **ground_truth(sel.columns, groups),
            **fit_score(Xtr, ytr, Xte, yte, sel.columns),
            "selection_seconds": round(timings.get(name, 0.0), 2),
        }

    # AUC as a function of how many top-ranked columns are kept, per ranking method.
    curves = {}
    for name in (l1.name, "XGBoost gain importance", stab.name):
        ranking = selections[name].scores.sort_values(ascending=False).index
        curves[name] = [(k, fit_score(Xtr, ytr, Xte, yte, list(ranking[:k]))["logreg"]["roc_auc"]) for k in K_GRID]

    summary = {
        "data": {
            "rows": len(X),
            "columns": X.shape[1],
            **{g: len(c) for g, c in groups.items()},
            "default_rate": round(float(y.mean()), 4),
        },
        "l1_C": l1.C,
        "methods": results,
        "auc_vs_k": curves,
        "recommended_columns": rec.columns,
    }
    (out / "metrics.json").write_text(json.dumps(summary, indent=2))
    plot_methods(results, out / "figures" / "methods.png", X.shape[1])
    plot_curves(curves, results["All columns"]["logreg"]["roc_auc"], out / "figures" / "auc_vs_k.png")
    return summary


COL_REC, COL_ALL, COL_OTHER = "#2563eb", "#8a8f98", "#93c5fd"


def plot_methods(results: dict, path: Path, total: int) -> None:
    names = list(results)
    kept = [results[n]["kept"] for n in names]
    junk = [results[n]["junk_kept"] + results[n]["redundant_kept"] for n in names]
    auc = [results[n]["logreg"]["roc_auc"] for n in names]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.6), gridspec_kw={"width_ratios": [1.15, 1]})
    y = np.arange(len(names))[::-1]
    colors = [COL_REC if n.startswith("Recommended") else COL_ALL if n == "All columns" else COL_OTHER for n in names]
    a1.barh(y, kept, color="#e5e7eb", label="useful columns kept")
    a1.barh(y, junk, color="#ef4444", label="junk + redundant kept")
    for yi, k in zip(y, kept, strict=True):
        a1.text(k + 6, yi, str(k), va="center", fontsize=9)
    a1.set_yticks(y, names)
    a1.set_xlabel(f"columns kept (of {total})")
    a1.set_title("How many columns each method keeps", loc="left", fontweight="bold")
    a1.legend(frameon=False, loc="lower right")
    a2.barh(y, auc, color=colors)
    for yi, v in zip(y, auc, strict=True):
        a2.text(v + 0.0015, yi, f"{v:.3f}", va="center", fontsize=9)
    a2.set_xlim(min(auc) - 0.02, max(auc) + 0.015)
    a2.set_yticks(y, [])
    a2.set_xlabel("test ROC-AUC (logistic regression)")
    a2.set_title("…and the accuracy that remains", loc="left", fontweight="bold")
    for a in (a1, a2):
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_curves(curves: dict, all_auc: float, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7.5, 4.4))
    styles = {
        "L1 / Lasso logistic": "#93c5fd",
        "XGBoost gain importance": "#f59e0b",
        "Stability selection (L1 bootstrap)": "#2563eb",
    }
    for name, pts in curves.items():
        ks, aucs = zip(*pts, strict=True)
        ax.plot(ks, aucs, marker="o", lw=2, color=styles.get(name), label=name)
    ax.axhline(all_auc, ls="--", color="#6b7280", lw=1, label=f"all columns ({all_auc:.3f})")
    ax.set_xscale("log")
    ax.set_xticks(K_GRID, [str(k) for k in K_GRID])
    ax.set_xlabel("top-k columns kept (log scale)")
    ax.set_ylabel("test ROC-AUC")
    ax.set_title("Accuracy vs. number of columns kept", loc="left", fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncols=2, fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
