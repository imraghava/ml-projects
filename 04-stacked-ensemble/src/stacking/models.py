"""Base learners, the stacked challenger and the project 03 champion."""

from __future__ import annotations

from loan_recovery.features import build_preprocessor
from sklearn.ensemble import RandomForestClassifier, StackingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier


def logistic(seed: int = 0) -> Pipeline:
    """Project 03's champion: domain features + scaled logistic regression."""
    return Pipeline(
        [
            ("prep", build_preprocessor(scale_numeric=True)),
            ("clf", LogisticRegression(max_iter=2000, random_state=seed)),
        ]
    )


def xgboost(seed: int = 0) -> Pipeline:
    clf = XGBClassifier(
        n_estimators=400,
        max_depth=4,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        min_child_weight=5,
        tree_method="hist",
        random_state=seed,
        n_jobs=2,
    )
    return Pipeline([("prep", build_preprocessor(scale_numeric=False)), ("clf", clf)])


def random_forest(seed: int = 0) -> Pipeline:
    clf = RandomForestClassifier(n_estimators=300, min_samples_leaf=20, max_features=0.4, n_jobs=2, random_state=seed)
    return Pipeline([("prep", build_preprocessor(scale_numeric=False)), ("clf", clf)])


BASE_LEARNERS = {"Logistic regression": logistic, "XGBoost": xgboost, "Random forest": random_forest}


def stacked(seed: int = 0) -> StackingClassifier:
    """Base learners' out-of-fold probabilities feed a logistic-regression meta-learner.

    cv=5 means the meta-learner is trained only on predictions each base model made
    for rows it did not see, which is what stops the stack from overfitting.
    """
    return StackingClassifier(
        estimators=[(name.lower().replace(" ", "_"), make(seed)) for name, make in BASE_LEARNERS.items()],
        final_estimator=Pipeline([("scale", StandardScaler()), ("lr", LogisticRegression(max_iter=2000))]),
        cv=5,
        stack_method="predict_proba",
        n_jobs=1,
    )


def all_models(seed: int = 0) -> dict:
    return {**{name: make(seed) for name, make in BASE_LEARNERS.items()}, "Stacked ensemble": stacked(seed)}
