"""Feature selection methods. Every selector only ever sees training data."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression, LogisticRegressionCV
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

try:  # scikit-learn >= 1.8 expresses L1 as l1_ratio=1; older versions use penalty="l1"
    _SK18 = tuple(int(v) for v in __import__("sklearn").__version__.split(".")[:2]) >= (1, 8)
except ValueError:
    _SK18 = True


def l1_model(C: float, seed: int = 0) -> LogisticRegression:
    kw = {"l1_ratio": 1.0} if _SK18 else {"penalty": "l1"}
    return LogisticRegression(C=C, solver="liblinear", max_iter=2000, random_state=seed, **kw)


def l1_model_cv(Cs, seed: int = 0) -> LogisticRegressionCV:
    kw = {"l1_ratios": (1.0,), "use_legacy_attributes": False} if _SK18 else {"penalty": "l1"}
    return LogisticRegressionCV(
        Cs=Cs, solver="liblinear", cv=5, scoring="roc_auc", random_state=seed, max_iter=2000, **kw
    )


@dataclass
class Selection:
    name: str
    columns: list[str]
    scores: pd.Series | None = None  # ranking score per column (higher = more useful), if the method has one


def _scaled(X: pd.DataFrame) -> np.ndarray:
    return StandardScaler().fit_transform(X)


def quasi_constant(X: pd.DataFrame, max_share: float = 0.99) -> list[str]:
    """Drop columns whose most common value covers more than max_share of rows."""
    top_share = X.apply(lambda s: s.value_counts(normalize=True, sort=True).iloc[0])
    return list(X.columns[top_share <= max_share])


def correlation_filter(X: pd.DataFrame, threshold: float = 0.9) -> list[str]:
    """Greedy: walk columns in order, drop any column correlated above threshold with one already kept."""
    corr = np.abs(np.corrcoef(X.to_numpy(), rowvar=False))
    keep: list[int] = []
    for j in range(X.shape[1]):
        if all(corr[j, k] <= threshold for k in keep):
            keep.append(j)
    return list(X.columns[keep])


def filter_methods(X: pd.DataFrame, y) -> Selection:
    cols = correlation_filter(X[quasi_constant(X)])
    return Selection("Filters (variance + correlation)", cols)


def l1_logistic(X: pd.DataFrame, y, seed: int = 0) -> Selection:
    model = l1_model_cv(np.logspace(-3, 0, 10), seed).fit(_scaled(X), y)
    coef = pd.Series(np.abs(np.ravel(model.coef_)), index=X.columns)
    sel = Selection("L1 / Lasso logistic", list(coef[coef > 1e-6].index), coef)
    sel.C = float(np.ravel(model.C_)[0])
    return sel


def tree_importance(X: pd.DataFrame, y, seed: int = 0) -> Selection:
    model = XGBClassifier(
        n_estimators=200,
        max_depth=4,
        learning_rate=0.08,
        subsample=0.8,
        colsample_bytree=0.5,
        tree_method="hist",
        random_state=seed,
        n_jobs=2,
    )
    model.fit(X, y)
    imp = pd.Series(model.get_booster().get_score(importance_type="gain"), dtype=float).reindex(X.columns).fillna(0)
    return Selection("XGBoost gain importance", list(imp[imp > imp.mean()].index), imp)


def permutation(X: pd.DataFrame, y, seed: int = 0) -> Selection:
    """Importance = AUC lost when a column is shuffled on held-out data; keep clear, positive drops."""
    Xa, Xb, ya, yb = train_test_split(X, y, test_size=0.3, stratify=y, random_state=seed)
    model = XGBClassifier(
        n_estimators=200,
        max_depth=4,
        learning_rate=0.08,
        subsample=0.8,
        colsample_bytree=0.5,
        tree_method="hist",
        random_state=seed,
        n_jobs=2,
    ).fit(Xa, ya)
    r = permutation_importance(model, Xb, yb, scoring="roc_auc", n_repeats=3, random_state=seed, n_jobs=1)
    mean = pd.Series(r.importances_mean, index=X.columns)
    std = pd.Series(r.importances_std, index=X.columns)
    keep = mean[(mean > 0.0005) & (mean > 2 * std)]
    return Selection("Permutation importance", list(keep.index), mean)


def stability_selection(
    X: pd.DataFrame, y, C: float = 0.05, n_boot: int = 30, threshold: float = 0.7, seed: int = 0
) -> Selection:
    """Fit L1 on many half-samples; keep columns selected in at least `threshold` of them.

    Plain L1 picks arbitrarily among correlated columns and drifts with the sample;
    selection frequency across resamples is far more stable.
    """
    rng = np.random.default_rng(seed)
    Xs, yv = _scaled(X), np.asarray(y)
    counts = np.zeros(X.shape[1])
    for _ in range(n_boot):
        idx = rng.choice(len(yv), size=len(yv) // 2, replace=False)
        m = l1_model(C, seed).fit(Xs[idx], yv[idx])
        counts += np.abs(m.coef_[0]) > 1e-6
    freq = pd.Series(counts / n_boot, index=X.columns)
    return Selection("Stability selection (L1 bootstrap)", list(freq[freq >= threshold].index), freq)


def recommended(X: pd.DataFrame, y, C: float, seed: int = 0) -> Selection:
    """Cheap filters first, then stability selection on what is left."""
    pre = correlation_filter(X[quasi_constant(X)])
    st = stability_selection(X[pre], y, C=C, seed=seed)
    return Selection("Recommended: filters → stability", st.columns, st.scores)
