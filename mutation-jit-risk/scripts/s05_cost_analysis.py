"""Phase 9-10 (RQ3): what does mutation evidence cost, and is it worth it?"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from mjit import config as C  # noqa: E402
from mjit.data import load_apachejit, load_mutation_runs  # noqa: E402



def main() -> None:
    runs = load_mutation_runs()
    n = len(runs)
    status = runs.status.value_counts().rename_axis("status").reset_index(name="commits")
    status["share"] = (status.commits / n).round(3)
    status.to_csv(C.TABLES / "t6_pipeline_status.csv", index=False)
    print(f"commits attempted: {n}\n{status.to_string(index=False)}")

    # Selection bias: does the pipeline succeed equally often for bug-inducing and clean commits?
    prod = runs[runs.status != "no_prod_java"]
    bias = (prod.assign(label=prod.buggy.map({1: "bug-inducing", 0: "clean"}))
                .groupby("label")
                .agg(commits=("status", "size"), ok=("status", lambda s: int((s == "ok").sum())),
                     timeout=("status", lambda s: int((s == "timeout").sum())),
                     median_tests=("n_target_tests", "median"), median_la=("commit_id", "size"))
                .reset_index())
    jit = load_apachejit(exclude=False).set_index("commit_id")
    la = prod.commit_id.map(jit["la"])
    bias["median_la"] = [float(la[prod.buggy == (1 if l == "bug-inducing" else 0)].median())
                         for l in bias.label]
    bias["ok_rate"] = (bias.ok / bias.commits).round(3)
    bias.to_csv(C.TABLES / "t9_selection_bias.csv", index=False)
    print("\nsuccess rate by label (production-Java commits):\n", bias.to_string(index=False))

    ok = runs[runs.status == "ok"].copy()
    ok["total_s"] = ok.build_s + ok.pit_s + ok.dep_s
    ok["mutants_per_s"] = ok.n_mutants / ok.pit_s.clip(lower=1e-6)
    cols = ["build_s", "pit_s", "dep_s", "total_s", "n_mutants", "mutants_per_s",
            "n_target_classes", "n_target_tests"]
    desc = ok[cols].describe(percentiles=[0.5, 0.9]).T[["mean", "50%", "90%", "max"]].round(2)
    desc.to_csv(C.TABLES / "t7_cost.csv")
    print("\nper-commit cost (successful runs):\n", desc.to_string())

    attempted = runs[runs.status != "no_prod_java"]
    wasted = attempted[attempted.status != "ok"]
    total_h = (runs.build_s.sum() + runs.pit_s.sum() + runs.dep_s.sum()) / 3600
    print(f"\ntotal wall-clock spent: {total_h:.2f} h; on failed runs: "
          f"{(wasted.build_s.sum() + wasted.pit_s.sum()) / 3600:.2f} h")
    print(f"evidence yield: {ok.mut_has_evidence.sum()} / {len(attempted)} commits with prod Java "
          f"changes got >=1 mutant on/near the change")
    summary = pd.DataFrame([{
        "commits_attempted": n, "with_prod_java": len(attempted), "pit_ok": len(ok),
        "with_evidence": int(ok.mut_has_evidence.sum()),
        "median_total_s": ok.total_s.median(), "mean_total_s": ok.total_s.mean(),
        "median_build_s": ok.build_s.median(), "median_pit_s": ok.pit_s.median(),
        "median_dep_s": ok.dep_s.median(), "total_hours": total_h,
    }]).round(3)
    summary.to_csv(C.TABLES / "t8_cost_summary.csv", index=False)

    # Timings come from two machines (local Windows PC, GitHub Actions Linux runner); report each.
    if "host" in ok:
        by_host = (ok.groupby("host")
                     .agg(commits=("commit_id", "size"), median_build_s=("build_s", "median"),
                          median_pit_s=("pit_s", "median"), median_total_s=("total_s", "median"))
                     .round(1).reset_index())
        by_host.to_csv(C.TABLES / "t8b_cost_by_host.csv", index=False)
        print("\ncost by machine:\n", by_host.to_string(index=False))

    fig, ax = plt.subplots(figsize=(5.5, 3.2))
    order = ok.sort_values("total_s")
    x = np.arange(len(order))
    ax.bar(x, order.build_s, label="build", color="#999999")
    ax.bar(x, order.pit_s, bottom=order.build_s, label="PIT", color="#d62728")
    ax.bar(x, order.dep_s, bottom=order.build_s + order.pit_s, label="dependency", color="#1f77b4")
    ax.set_xlabel("commits (sorted by total cost)")
    ax.set_ylabel("seconds")
    ax.set_title("Per-commit cost of mutation evidence", fontsize=9)
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(C.FIGURES / "f3_cost.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    main()
