"""Baseline model factories: logistic regression and a tree-based model (random forest)."""
from __future__ import annotations

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler
from sklearn.linear_model import LogisticRegression

from .config import RANDOM_STATE


def _log1p_nonneg(X):
    X = np.asarray(X, dtype=float)
    return np.sign(X) * np.log1p(np.abs(X))


def make_model(name: str, n_estimators: int = 300) -> Pipeline:
    """Return an unfitted sklearn pipeline.

    * ``lr``  - log1p -> standardise -> L2 logistic regression (the classic JIT baseline).
    * ``rf``  - random forest on raw metrics (trees are scale invariant).

    No class re-weighting is applied: re-weighting deliberately distorts probabilities,
    and this study measures calibration of the raw scores.
    """
    if name == "lr":
        return Pipeline([
            ("log", FunctionTransformer(_log1p_nonneg)),
            ("scale", StandardScaler()),
            ("clf", LogisticRegression(max_iter=2000, C=1.0)),
        ])
    if name == "rf":
        return Pipeline([
            ("clf", RandomForestClassifier(
                n_estimators=n_estimators, min_samples_leaf=5, n_jobs=-1,
                random_state=RANDOM_STATE)),
        ])
    raise ValueError(f"unknown model {name}")


MODEL_NAMES = {"lr": "Logistic regression", "rf": "Random forest"}
