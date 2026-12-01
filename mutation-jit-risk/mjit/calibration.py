"""Calibration metrics (ECE, MCE, Brier) and post-hoc calibrators (Platt, temperature, isotonic).

Implemented directly with NumPy/SciPy/scikit-learn. The proposal named `netcal`, but netcal
1.4 hard-depends on PyTorch; these formulas are the standard equal-width-bin definitions
used by netcal and by Shahini et al. (MSR 2025), so results are comparable.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize_scalar
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

EPS = 1e-12


def _bins(p: np.ndarray, n_bins: int) -> np.ndarray:
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    # rightmost edge inclusive
    return np.clip(np.digitize(p, edges[1:-1], right=False), 0, n_bins - 1)


def reliability_table(y: np.ndarray, p: np.ndarray, n_bins: int = 10):
    """Per-bin (count, mean confidence, observed frequency) for the positive class."""
    y = np.asarray(y, dtype=float)
    p = np.asarray(p, dtype=float)
    idx = _bins(p, n_bins)
    rows = []
    for b in range(n_bins):
        m = idx == b
        n = int(m.sum())
        rows.append((b, n, float(p[m].mean()) if n else np.nan, float(y[m].mean()) if n else np.nan))
    return rows


def ece(y, p, n_bins: int = 10) -> float:
    """Expected calibration error (positive-class, equal-width bins)."""
    n = len(y)
    return float(sum(c / n * abs(conf - acc) for _, c, conf, acc in reliability_table(y, p, n_bins) if c))


def mce(y, p, n_bins: int = 10) -> float:
    """Maximum calibration error."""
    gaps = [abs(conf - acc) for _, c, conf, acc in reliability_table(y, p, n_bins) if c]
    return float(max(gaps)) if gaps else 0.0


def brier(y, p) -> float:
    y = np.asarray(y, dtype=float)
    p = np.asarray(p, dtype=float)
    return float(np.mean((p - y) ** 2))


def _logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(np.asarray(p, dtype=float), 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


@dataclass
class Calibrator:
    """Fit on a held-out (later-in-time) calibration set, apply to the test set."""

    method: str  # "none" | "platt" | "temperature" | "isotonic"

    def fit(self, p, y) -> "Calibrator":
        y = np.asarray(y, dtype=int)
        z = _logit(p)
        if self.method == "platt":
            self._m = LogisticRegression(C=1e6, max_iter=1000).fit(z.reshape(-1, 1), y)
        elif self.method == "temperature":
            def nll(t):
                q = 1 / (1 + np.exp(-z / t))
                return -np.mean(y * np.log(q + EPS) + (1 - y) * np.log(1 - q + EPS))
            self.T = float(minimize_scalar(nll, bounds=(0.05, 20.0), method="bounded").x)
        elif self.method == "isotonic":
            self._m = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1).fit(p, y)
        elif self.method != "none":
            raise ValueError(self.method)
        return self

    def transform(self, p) -> np.ndarray:
        p = np.asarray(p, dtype=float)
        if self.method == "none":
            return p
        if self.method == "platt":
            return self._m.predict_proba(_logit(p).reshape(-1, 1))[:, 1]
        if self.method == "temperature":
            return 1 / (1 + np.exp(-_logit(p) / self.T))
        return self._m.predict(p)


CALIBRATION_METHODS = ["none", "platt", "temperature", "isotonic"]
