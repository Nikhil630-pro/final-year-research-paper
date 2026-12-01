"""Accuracy metrics, calibration metrics and statistical tests."""
from __future__ import annotations

import numpy as np
from scipy.stats import wilcoxon
from sklearn.metrics import (average_precision_score, f1_score, matthews_corrcoef,
                             roc_auc_score)

from . import calibration as cal


def all_metrics(y, p, threshold: float = 0.5, n_bins: int = 10) -> dict:
    y = np.asarray(y, dtype=int)
    p = np.asarray(p, dtype=float)
    pred = (p >= threshold).astype(int)
    two = len(np.unique(y)) == 2
    return {
        "auc": roc_auc_score(y, p) if two else np.nan,
        "pr_auc": average_precision_score(y, p) if two else np.nan,
        "f1": f1_score(y, pred, zero_division=0),
        "mcc": matthews_corrcoef(y, pred) if two else np.nan,
        "ece": cal.ece(y, p, n_bins),
        "mce": cal.mce(y, p, n_bins),
        "brier": cal.brier(y, p),
        "base_rate": float(y.mean()),
        "mean_p": float(p.mean()),
    }


def cliffs_delta(a, b) -> float:
    """Cliff's delta effect size: P(a>b) - P(a<b)."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    gt = (a[:, None] > b[None, :]).sum()
    lt = (a[:, None] < b[None, :]).sum()
    return float((gt - lt) / (len(a) * len(b)))


def delta_magnitude(d: float) -> str:
    d = abs(d)
    if d < 0.147:
        return "negligible"
    if d < 0.33:
        return "small"
    if d < 0.474:
        return "medium"
    return "large"


def paired_wilcoxon(a, b) -> float:
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    if np.allclose(a, b):
        return 1.0
    return float(wilcoxon(a, b, zero_method="zsplit").pvalue)


def paired_bootstrap(y, p_a, p_b, metric, n_boot: int = 1000, seed: int = 0):
    """Bootstrap CI of metric(b) - metric(a) on the same test set; returns (diff, lo, hi, p)."""
    rng = np.random.default_rng(seed)
    y = np.asarray(y)
    p_a = np.asarray(p_a)
    p_b = np.asarray(p_b)
    base = metric(y, p_b) - metric(y, p_a)
    diffs = []
    n = len(y)
    for _ in range(n_boot):
        i = rng.integers(0, n, n)
        if len(np.unique(y[i])) < 2:
            continue
        diffs.append(metric(y[i], p_b[i]) - metric(y[i], p_a[i]))
    diffs = np.array(diffs)
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    pval = 2 * min((diffs <= 0).mean(), (diffs >= 0).mean())
    return float(base), float(lo), float(hi), float(min(pval, 1.0))
