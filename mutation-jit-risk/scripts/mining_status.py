"""Print what is left to mine; used by CI to decide the next step.

Output (one line, key=value): remaining=<unmined commits> timeouts_unretried=<timed-out commits
that have not yet had a larger-budget retry> ok=<commits with mutation results> ok_buggy=<...>
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mjit import config as C  # noqa: E402
from mjit.data import load_apachejit, load_mutation_runs  # noqa: E402

RETRY_BUDGET_S = 900


def main() -> None:
    df = load_apachejit(exclude=False)
    pop = df[(df.project == "apache/zookeeper") & (df.author_date >= C.ZOOKEEPER_MAVEN_EPOCH)]
    runs = load_mutation_runs()
    remaining = len(set(pop.commit_id) - set(runs.commit_id))
    t = runs[(runs.status == "timeout") & (runs.pit_budget_s < RETRY_BUDGET_S)]
    ok = runs[runs.status == "ok"]
    print(f"remaining={remaining} timeouts_unretried={len(t)} ok={len(ok)} "
          f"ok_buggy={int(ok.buggy.sum())}")


if __name__ == "__main__":
    main()
