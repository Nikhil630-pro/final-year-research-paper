"""Phase 6-10: does mutation evidence improve accuracy (RQ1) and calibration (RQ2)?

Design (nested feature sets, identical folds):
  * A change-metric model is trained on ALL ApacheJIT commits (hadoop excluded) authored
    strictly before the first commit of the mutation sample; its logit is the change signal.
  * Within the mutation sample, logistic regressions with repeated stratified 5-fold CV
    (20 repeats, same folds for every model):
        change            : logit(p_change)
        change+dep        : + dependency (CHID-style) features
        change+dep+mut    : + mutation features
    each also with Platt / isotonic calibration fitted by inner 3-fold CV on the training fold.
  * Paired Wilcoxon signed-rank over repeats + Cliff's delta; Mann-Whitney U per feature.
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import mannwhitneyu  # noqa: E402

from mjit import config as C  # noqa: E402
from mjit.data import load_mutation_runs  # noqa: E402
from mjit.calibration import reliability_table  # noqa: E402
from mjit.evaluation import all_metrics, cliffs_delta, delta_magnitude, paired_wilcoxon  # noqa: E402
from mjit.experiment import (MIN_PER_CLASS, MUT_MODEL_FEATURES, N_REPEATS,  # noqa: E402
                             base_probability, cv_eval, enough_data, to_logit)

warnings.filterwarnings("ignore")


def load_sample() -> pd.DataFrame:
    runs = load_mutation_runs()
    return runs[runs.status == "ok"].sort_values("author_date").reset_index(drop=True)


def univariate(s: pd.DataFrame, y: np.ndarray) -> pd.DataFrame:
    rows = []
    for f in C.MUTATION_FEATURES + C.DEPENDENCY_FEATURES:
        a, b = s.loc[y == 1, f].astype(float), s.loc[y == 0, f].astype(float)
        p = mannwhitneyu(a, b).pvalue if pd.concat([a, b]).nunique() > 1 else 1.0
        d = cliffs_delta(a.to_numpy(), b.to_numpy())
        rows.append({"feature": f, "median_buggy": a.median(), "median_clean": b.median(),
                     "mean_buggy": a.mean(), "mean_clean": b.mean(), "mwu_p": p,
                     "cliffs_delta": d, "magnitude": delta_magnitude(d)})
    return pd.DataFrame(rows)


def plot_reliability(y, oof, path):
    fig, ax = plt.subplots(figsize=(4.6, 4.2))
    ax.plot([0, 1], [0, 1], "k--", lw=1, label="perfect")
    for key in [("change+dep", "none"), ("change+dep+mut", "none"), ("change+dep+mut", "platt")]:
        rows = [r for r in reliability_table(np.tile(y, N_REPEATS), oof[key].ravel(), 5) if r[1]]
        ax.plot([r[2] for r in rows], [r[3] for r in rows], marker="o", ms=3, label=" / ".join(key))
    ax.set_xlabel("Predicted probability (bin mean)")
    ax.set_ylabel("Observed bug-inducing rate")
    ax.set_title("Mutation sample (ZooKeeper), out-of-fold", fontsize=9)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main() -> None:
    C.ensure_dirs()
    s = load_sample()
    y = s["buggy"].to_numpy()
    print(f"mutation sample: n={len(s)}  buggy={y.sum()}  rate={y.mean():.3f}")
    uni = univariate(s, y)
    uni.to_csv(C.TABLES / "t3_univariate.csv", index=False)
    print(uni.round(3).to_string(index=False))

    if not enough_data(y):
        print(f"Too few commits for cross-validation (need >= {MIN_PER_CLASS} per class); "
              "univariate table written, multivariate comparison skipped. Mine more commits.")
        for stale in ("t4_mutation_cv_raw", "t4_mutation_cv_summary", "t4a_change_model_on_sample",
                      "t5_mutation_tests"):
            (C.TABLES / f"{stale}.csv").unlink(missing_ok=True)
        return

    all_res, transfer = [], []
    for base in ("lr", "rf"):
        p0 = base_probability(s, base)
        transfer.append({"base": base, **all_metrics(y, p0)})
        X1 = to_logit(p0).reshape(-1, 1)
        X2 = np.column_stack([X1, s[C.DEPENDENCY_FEATURES].to_numpy(float)])
        X3 = np.column_stack([X2, s[MUT_MODEL_FEATURES].to_numpy(float)])
        res, oof = cv_eval({"change": X1, "change+dep": X2, "change+dep+mut": X3}, y)
        res.insert(0, "base", base)
        all_res.append(res)
        if base == "lr":
            plot_reliability(y, oof, C.FIGURES / "f2_reliability_mutation_sample.png")
    pd.DataFrame(transfer).to_csv(C.TABLES / "t4a_change_model_on_sample.csv", index=False)
    print("\nchange model applied to sample without refit:\n",
          pd.DataFrame(transfer)[["base", "auc", "pr_auc", "ece", "brier", "mean_p", "base_rate"]].round(3))

    res = pd.concat(all_res)
    res.to_csv(C.TABLES / "t4_mutation_cv_raw.csv", index=False)
    metrics = ["auc", "pr_auc", "f1", "mcc", "ece", "mce", "brier"]
    summ = res.groupby(["base", "model", "calibration"])[metrics].mean().round(3)
    summ.to_csv(C.TABLES / "t4_mutation_cv_summary.csv")
    print("\n", summ.to_string())

    tests = []
    for base in ("lr", "rf"):
        for cal in ("none", "platt", "isotonic"):
            q = res[(res.base == base) & (res.calibration == cal)]
            for metric in ("auc", "pr_auc", "ece", "brier"):
                a = q[q.model == "change+dep"].sort_values("repeat")[metric].to_numpy()
                b = q[q.model == "change+dep+mut"].sort_values("repeat")[metric].to_numpy()
                d = cliffs_delta(b, a)
                tests.append({"base": base, "calibration": cal, "metric": metric,
                              "without_mut": a.mean(), "with_mut": b.mean(), "diff": b.mean() - a.mean(),
                              "wilcoxon_p": paired_wilcoxon(a, b), "cliffs_delta": d,
                              "magnitude": delta_magnitude(d)})
    tests = pd.DataFrame(tests)
    tests.to_csv(C.TABLES / "t5_mutation_tests.csv", index=False)
    print("\n", tests.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
