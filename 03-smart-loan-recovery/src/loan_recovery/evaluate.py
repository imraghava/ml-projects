"""Model metrics and report figures."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.calibration import calibration_curve  # noqa: E402
from sklearn.metrics import (  # noqa: E402
    average_precision_score,
    brier_score_loss,
    roc_auc_score,
    roc_curve,
)

COLORS = {"Logistic regression": "#8a8f98", "XGBoost (calibrated)": "#2563eb"}


def ks_statistic(y_true: np.ndarray, y_score: np.ndarray) -> float:
    """Kolmogorov–Smirnov separation, the standard credit-scoring metric."""
    fpr, tpr, _ = roc_curve(y_true, y_score)
    return float(np.max(tpr - fpr))


def classification_metrics(y_true: np.ndarray, y_score: np.ndarray) -> dict[str, float]:
    return {
        "roc_auc": round(float(roc_auc_score(y_true, y_score)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_score)), 4),
        "ks": round(ks_statistic(y_true, y_score), 4),
        "brier": round(float(brier_score_loss(y_true, y_score)), 4),
    }


def _style(ax, title: str, xlabel: str, ylabel: str) -> None:
    ax.set_title(title, fontsize=12, loc="left", fontweight="bold")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(alpha=0.25)


def plot_roc(y_true, scores: dict[str, np.ndarray], path: Path) -> None:
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    for name, s in scores.items():
        fpr, tpr, _ = roc_curve(y_true, s)
        ax.plot(fpr, tpr, lw=2, color=COLORS.get(name), label=f"{name} (AUC {roc_auc_score(y_true, s):.3f})")
    ax.plot([0, 1], [0, 1], ls="--", color="#c0c4cc", lw=1)
    _style(ax, "ROC curve — held-out test set", "False positive rate", "True positive rate")
    ax.legend(frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_calibration(y_true, scores: dict[str, np.ndarray], path: Path) -> None:
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    for name, s in scores.items():
        frac, mean = calibration_curve(y_true, s, n_bins=10, strategy="quantile")
        ax.plot(mean, frac, marker="o", lw=2, color=COLORS.get(name), label=name)
    ax.plot([0, 1], [0, 1], ls="--", color="#c0c4cc", lw=1, label="Perfect calibration")
    _style(ax, "Calibration — predicted vs. observed default rate", "Predicted probability", "Observed default rate")
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_strategies(table: pd.DataFrame, path: Path) -> None:
    t = table.sort_values("net_value")
    colors = [
        "#2563eb" if s.startswith("Model") else "#d1d5db" if s.startswith("Oracle") else "#8a8f98"
        for s in t["strategy"]
    ]
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    bars = ax.barh(t["strategy"], t["net_value"] / 1e6, color=colors)
    for bar, v in zip(bars, t["net_value"] / 1e6, strict=True):
        ax.text(bar.get_width(), bar.get_y() + bar.get_height() / 2, f"  ${v:,.2f}M", va="center", fontsize=9)
    _style(ax, "Net recovery value by collection strategy (test set)", "Net value (USD millions)", "")
    ax.grid(axis="y", visible=False)
    ax.set_xlim(right=t["net_value"].max() / 1e6 * 1.22)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_feature_importance(names: list[str], importances: np.ndarray, path: Path, top: int = 12) -> None:
    order = np.argsort(importances)[-top:]
    fig, ax = plt.subplots(figsize=(6, 4.5))
    ax.barh(np.array(names)[order], importances[order], color="#2563eb")
    _style(ax, "Top drivers of default (XGBoost gain)", "Relative importance", "")
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
