"""Phase 3-5 (+9-10 calibration on the baseline): change-metric baselines on full ApacheJIT.

RQ0 - How accurate and how well calibrated are standard change-metric JIT models when
evaluated with a strict time-ordered split (train <= 2015, calibrate on 2016, test 2017-19)?
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from mjit import config as C  # noqa: E402
from mjit.calibration import CALIBRATION_METHODS, Calibrator, reliability_table  # noqa: E402
from mjit.data import load_apachejit, time_split  # noqa: E402
from mjit.evaluation import all_metrics  # noqa: E402
from mjit.models import MODEL_NAMES, make_model  # noqa: E402

FEATURE_SETS = {
    "size": C.SIZE_FEATURES,
    "size+history": C.SIZE_FEATURES + C.HISTORY_FEATURES,
    "change (all 12)": C.CHANGE_FEATURES,
}


def reliability_plot(curves: dict, path: Path, title: str) -> None:
    fig, ax = plt.subplots(figsize=(4.6, 4.2))
    ax.plot([0, 1], [0, 1], "k--", lw=1, label="perfect")
    for label, (y, p) in curves.items():
        rows = [r for r in reliability_table(y, p, 10) if r[1] > 0]
        ax.plot([r[2] for r in rows], [r[3] for r in rows], marker="o", ms=3, label=label)
    ax.set_xlabel("Predicted probability (bin mean)")
    ax.set_ylabel("Observed bug-inducing rate")
    ax.set_title(title, fontsize=9)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main() -> None:
    C.ensure_dirs()
    df = load_apachejit()
    train, calib, test = time_split(df)
    print(f"train={len(train)} calib={len(calib)} test={len(test)}")
    rows, curves = [], {}
    for fs_name, feats in FEATURE_SETS.items():
        for m in ("lr", "rf"):
            t0 = time.perf_counter()
            model = make_model(m).fit(train[feats], train["buggy"])
            fit_s = time.perf_counter() - t0
            p_cal = model.predict_proba(calib[feats])[:, 1]
            p_test = model.predict_proba(test[feats])[:, 1]
            for cm in CALIBRATION_METHODS:
                c = Calibrator(cm).fit(p_cal, calib["buggy"])
                p = c.transform(p_test)
                r = {"features": fs_name, "model": MODEL_NAMES[m], "calibration": cm,
                     "fit_s": round(fit_s, 2), **all_metrics(test["buggy"], p)}
                rows.append(r)
                if fs_name == "change (all 12)" and cm in ("none", "platt", "isotonic"):
                    curves[f"{m.upper()} {cm}"] = (test["buggy"].to_numpy(), p)
    res = pd.DataFrame(rows)
    res.to_csv(C.TABLES / "t2_baseline_full.csv", index=False)
    show = res[res.calibration == "none"][["features", "model", "auc", "pr_auc", "f1", "ece", "mce", "brier"]]
    print(show.round(3).to_string(index=False))
    print("\nCalibration effect (all 12 change features):")
    print(res[res.features == "change (all 12)"][["model", "calibration", "auc", "ece", "mce", "brier"]]
          .round(3).to_string(index=False))
    reliability_plot(curves, C.FIGURES / "f1_reliability_baseline_full.png",
                     "ApacheJIT 2017-19 test set, change metrics")


if __name__ == "__main__":
    main()
