"""A wide, noisy version of the loan portfolio from project 03.

Starts from the realistic loan features, then adds 500 junk columns of the kinds
that show up in real feature stores:

* 300 pure-noise columns (random numbers that carry no signal)
* 60 near-constant columns (almost always 0, e.g. rarely-set flags)
* 90 redundant copies of real features (a real feature plus a little noise)
* 50 random binary flags

Because we generate the junk ourselves we know the ground truth, so every
selection method can be scored on whether it keeps the real signal and drops the rest.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from loan_recovery.data import CATEGORICAL_FEATURES, NUMERIC_FEATURES, TARGET, generate_portfolio
from loan_recovery.features import ENGINEERED_FEATURES, DomainFeatures

N_NOISE, N_CONST, N_REDUNDANT, N_FLAGS = 300, 60, 90, 50


def make_wide(n_rows: int = 12_000, seed: int = 42) -> tuple[pd.DataFrame, pd.Series, dict[str, list[str]]]:
    """Return (X, y, groups) where groups maps 'signal' / 'redundant' / 'junk' to column names."""
    rng = np.random.default_rng(seed)
    base = generate_portfolio(n_rows, seed)
    y = base[TARGET]
    feats = DomainFeatures().transform(base[NUMERIC_FEATURES + CATEGORICAL_FEATURES])
    numeric = NUMERIC_FEATURES + ENGINEERED_FEATURES
    X = pd.concat([feats[numeric], pd.get_dummies(feats[CATEGORICAL_FEATURES], dtype=float)], axis=1)
    signal = list(X.columns)

    extra = {}
    for i in range(N_NOISE):
        extra[f"noise_{i:03d}"] = rng.normal(size=n_rows)
    for i in range(N_CONST):
        col = np.zeros(n_rows)
        col[rng.choice(n_rows, size=max(1, n_rows // 400), replace=False)] = 1.0
        extra[f"rare_flag_{i:02d}"] = col
    redundant = []
    for i in range(N_REDUNDANT):
        src = numeric[i % len(numeric)]
        v = X[src].to_numpy(dtype=float)
        name = f"copy_{i:02d}_{src}"
        extra[name] = v + rng.normal(scale=0.15 * (v.std() + 1e-9), size=n_rows)
        redundant.append(name)
    for i in range(N_FLAGS):
        extra[f"flag_{i:02d}"] = rng.binomial(1, rng.uniform(0.05, 0.5), size=n_rows).astype(float)

    X = pd.concat([X, pd.DataFrame(extra, index=X.index)], axis=1)
    junk = [c for c in X.columns if c not in signal and c not in redundant]
    return X.astype(float), y, {"signal": signal, "redundant": redundant, "junk": junk}
