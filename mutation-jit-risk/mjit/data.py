"""Loading ApacheJIT and producing time-ordered splits."""
from __future__ import annotations

import urllib.request

import numpy as np
import pandas as pd

from . import config as C


def download_apachejit(force: bool = False) -> None:
    C.ensure_dirs()
    if C.APACHEJIT_CSV.exists() and not force:
        return
    urllib.request.urlretrieve(C.APACHEJIT_URL, C.APACHEJIT_CSV)


def load_apachejit(exclude: bool = True) -> pd.DataFrame:
    """Load the full ApacheJIT table with a boolean->int label and sorted by time."""
    download_apachejit()
    df = pd.read_csv(C.APACHEJIT_CSV)
    df["buggy"] = df["buggy"].astype(int)
    df["fix"] = df["fix"].astype(int)
    if exclude:
        df = df[~df["project"].isin(C.EXCLUDED_PROJECTS)]
    return df.sort_values("author_date", kind="mergesort").reset_index(drop=True)


def time_split(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Train (<=TRAIN_END_YEAR), calibration (CALIB_YEAR), test (>=TEST_START_YEAR)."""
    train = df[df["year"] <= C.TRAIN_END_YEAR]
    calib = df[df["year"] == C.CALIB_YEAR]
    test = df[df["year"] >= C.TEST_START_YEAR]
    return train, calib, test


def load_mutation_runs() -> pd.DataFrame:
    """All mined commits from every mining worker (data/processed/mutation_runs*.csv)."""
    files = sorted(C.DATA_PROCESSED.glob("mutation_runs*.csv"))
    if not files:
        raise FileNotFoundError("run scripts/s03_mine_mutation.py first")
    # skip empty files (a cancelled shard can leave a header-less CSV)
    frames = [pd.read_csv(f) for f in files if f.stat().st_size > 0]
    runs = pd.concat(frames, ignore_index=True)
    runs = runs[runs.status != "error"]
    if "pit_budget_s" not in runs:
        runs["pit_budget_s"] = 300
    runs["pit_budget_s"] = runs["pit_budget_s"].fillna(300)
    # a second-pass (larger budget) row supersedes the first-pass row of the same commit
    runs = (runs.sort_values("pit_budget_s", kind="mergesort")
                .drop_duplicates("commit_id", keep="last"))
    return runs.sort_values("author_date").reset_index(drop=True)


def log_transform(X: pd.DataFrame) -> pd.DataFrame:
    """log1p of non-negative skewed metrics (standard practice in JIT defect prediction)."""
    out = X.copy()
    for c in out.columns:
        if (out[c] >= 0).all():
            out[c] = np.log1p(out[c])
    return out
