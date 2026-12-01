"""Helpers for the mutation-sample experiment (RQ1/RQ2): nested-model repeated CV."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import RepeatedStratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from . import config as C
from .data import load_apachejit
from .evaluation import all_metrics
from .models import make_model

N_REPEATS, N_SPLITS = 20, 5
# Compact mutation subset for the multivariate model (avoids collinearity on a small sample).
MUT_MODEL_FEATURES = ["mut_score_change", "mut_cov_change", "mut_on_change_survived",
                      "mut_score_near", "mut_score_class", "mut_has_evidence"]


def signed_log(X):
    X = np.asarray(X, dtype=float)
    return np.sign(X) * np.log1p(np.abs(X))


def lr_pipe() -> Pipeline:
    return Pipeline([("log", FunctionTransformer(signed_log)), ("sc", StandardScaler()),
                     ("lr", LogisticRegression(C=0.5, max_iter=2000))])


def base_probability(sample: pd.DataFrame, model: str) -> np.ndarray:
    """Change-metric model trained on all ApacheJIT commits that predate the sample."""
    df = load_apachejit()
    hist = df[df.author_date < sample.author_date.min()]
    m = make_model(model).fit(hist[C.CHANGE_FEATURES], hist["buggy"])
    feats = df.drop_duplicates("commit_id").set_index("commit_id").loc[sample.commit_id, C.CHANGE_FEATURES]
    return m.predict_proba(feats)[:, 1]


def to_logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


MIN_PER_CLASS = 3   # smallest minority class for which stratified CV is meaningful at all


def n_splits_for(y: np.ndarray) -> int:
    """Use 5 folds when possible, fewer when the minority class is tiny."""
    return int(min(N_SPLITS, y.sum(), (1 - y).sum()))


def enough_data(y: np.ndarray) -> bool:
    return int(y.sum()) >= MIN_PER_CLASS and int((1 - y).sum()) >= MIN_PER_CLASS


def cv_eval(X_sets: dict, y: np.ndarray, seed: int = C.RANDOM_STATE):
    """Repeated stratified k-fold with identical folds for every feature set.

    The calibrated variants fit Platt/isotonic with an inner stratified CV on the training fold;
    the inner fold count is reduced (down to 2) when the training fold holds few positives.
    """
    if not enough_data(y):
        raise ValueError(f"need >= {MIN_PER_CLASS} commits per class, have {int(y.sum())} buggy / "
                         f"{int((1 - y).sum())} clean")
    k_out = n_splits_for(y)
    rskf = RepeatedStratifiedKFold(n_splits=k_out, n_repeats=N_REPEATS, random_state=seed)
    folds = list(rskf.split(np.zeros(len(y)), y))
    rows, oof_store = [], {}
    for name, X in X_sets.items():
        for cal in ("none", "platt", "isotonic"):
            oof = np.zeros((N_REPEATS, len(y)))
            for k, (tr, te) in enumerate(folds):
                inner = int(min(3, y[tr].sum(), (1 - y[tr]).sum()))
                if cal == "none" or inner < 2:
                    m = lr_pipe().fit(X[tr], y[tr])
                else:
                    method = "sigmoid" if cal == "platt" else "isotonic"
                    m = CalibratedClassifierCV(lr_pipe(), method=method, cv=inner).fit(X[tr], y[tr])
                oof[k // k_out, te] = m.predict_proba(X[te])[:, 1]
            for r in range(N_REPEATS):
                rows.append({"model": name, "calibration": cal, "repeat": r, **all_metrics(y, oof[r])})
            oof_store[(name, cal)] = oof
    return pd.DataFrame(rows), oof_store
