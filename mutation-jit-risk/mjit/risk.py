"""Pre-trained, calibrated change-risk model used by the web app.

The model is the study's best baseline (random forest on the 12 change metrics) trained on all
ApacheJIT commits (hadoop excluded) up to the calibration year, then Platt-calibrated on that
year, exactly as in RQ0. It is cached on disk so the web app starts instantly.
"""
from __future__ import annotations

import pickle
from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import config as C
from .calibration import Calibrator
from .data import load_apachejit
from .models import make_model

MODEL_PATH = C.ROOT / "data" / "processed" / "risk_model.pkl"


@dataclass
class RiskModel:
    model: object
    calibrator: Calibrator
    thresholds: dict          # risk-band cut-offs on calibrated probability
    train_rows: int

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        raw = self.model.predict_proba(X[C.CHANGE_FEATURES])[:, 1]
        return self.calibrator.transform(raw)

    def band(self, p: float) -> str:
        if p >= self.thresholds["high"]:
            return "High"
        if p >= self.thresholds["medium"]:
            return "Medium"
        return "Low"


def train() -> RiskModel:
    df = load_apachejit()
    train_df = df[df.year <= C.CALIB_YEAR - 1]
    calib_df = df[df.year == C.CALIB_YEAR]
    m = make_model("rf", n_estimators=200).fit(train_df[C.CHANGE_FEATURES], train_df["buggy"])
    cal = Calibrator("platt").fit(m.predict_proba(calib_df[C.CHANGE_FEATURES])[:, 1], calib_df["buggy"])
    # bands: top ~20% of calibration-year commits are "High", next 30% "Medium"
    p = cal.transform(m.predict_proba(calib_df[C.CHANGE_FEATURES])[:, 1])
    thr = {"high": float(np.quantile(p, 0.80)), "medium": float(np.quantile(p, 0.50))}
    rm = RiskModel(m, cal, thr, len(train_df))
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(MODEL_PATH, "wb") as fh:
        pickle.dump(rm, fh)
    return rm


def load() -> RiskModel:
    if MODEL_PATH.exists():
        with open(MODEL_PATH, "rb") as fh:
            return pickle.load(fh)
    return train()
