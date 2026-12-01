"""Phase 1-2: dataset profile of ApacheJIT (Table 1 of the paper)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mjit import config as C  # noqa: E402
from mjit.data import load_apachejit  # noqa: E402


def main() -> None:
    C.ensure_dirs()
    df = load_apachejit(exclude=False)
    t = (df.groupby("project")
           .agg(commits=("buggy", "size"), buggy=("buggy", "sum"), bug_rate=("buggy", "mean"),
                first_year=("year", "min"), last_year=("year", "max"))
           .reset_index())
    t["bug_rate"] = t["bug_rate"].round(3)
    t["excluded"] = t["project"].isin(C.EXCLUDED_PROJECTS)
    t.to_csv(C.TABLES / "t1_dataset.csv", index=False)
    print(t.to_string(index=False))
    print(f"\nTotal commits: {len(df)}  bug-inducing: {df.buggy.sum()} ({df.buggy.mean():.3f})")
    kept = df[~df.project.isin(C.EXCLUDED_PROJECTS)]
    for name, part in [("train<=%d" % C.TRAIN_END_YEAR, kept[kept.year <= C.TRAIN_END_YEAR]),
                       ("calib=%d" % C.CALIB_YEAR, kept[kept.year == C.CALIB_YEAR]),
                       ("test>=%d" % C.TEST_START_YEAR, kept[kept.year >= C.TEST_START_YEAR])]:
        print(f"{name:>10}: n={len(part):6d}  bug_rate={part.buggy.mean():.3f}")


if __name__ == "__main__":
    main()
