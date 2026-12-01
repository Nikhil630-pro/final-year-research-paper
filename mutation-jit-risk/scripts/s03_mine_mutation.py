"""Phase 1-2 feasibility + Phase 6-8 mutation features: run PIT over a commit sample.

Sample: every ApacheJIT commit of apache/zookeeper authored after the project's migration
to Maven (ZOOKEEPER-3029, 2018-12-20), processed in time order. The script is resumable -
already-processed commits in the output CSV are skipped - so it can run for hours in the
background and be stopped/restarted at any time.

Usage:  python scripts/s03_mine_mutation.py [--limit N] [--project apache/zookeeper]
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
import time
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mjit import config as C  # noqa: E402
from mjit.data import load_apachejit  # noqa: E402
from mjit.dependency import dependency_features  # noqa: E402
from mjit.gitutil import clone  # noqa: E402
from mjit.mutation import run_commit  # noqa: E402

OUT = C.DATA_PROCESSED / "mutation_runs.csv"   # overridden by --worker
FIELDS = (["commit_id", "project", "buggy", "author_date", "status", "module", "n_target_classes",
           "n_target_tests", "build_s", "pit_s", "dep_s", "n_mutants", "message", "host",
           "pit_budget_s"]
          + C.DEPENDENCY_FEATURES + C.MUTATION_FEATURES)


def sample(project: str):
    df = load_apachejit(exclude=False)
    s = df[df.project == project]
    if project == "apache/zookeeper":
        s = s[s.author_date >= C.ZOOKEEPER_MAVEN_EPOCH]
    return s.sort_values("author_date")


def done_ids(rewrite: bool = True) -> set[str]:
    """Commits finished in ANY mutation_runs*.csv (so parallel miners never duplicate work)."""
    seen = set()
    for other in C.DATA_PROCESSED.glob("mutation_runs*.csv"):
        if other != OUT:
            with open(other, newline="", encoding="utf-8") as fh:
                seen |= {r["commit_id"] for r in csv.DictReader(fh) if r["status"] != "error"}
    return seen | _own_done_ids(rewrite)


def _own_done_ids(rewrite: bool = True) -> set[str]:
    if not OUT.exists():
        return set()
    with open(OUT, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    keep = [r for r in rows if r["status"] != "error"]   # 'error' rows are retried
    if rewrite and len(keep) != len(rows):
        with open(OUT, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=FIELDS)
            w.writeheader()
            w.writerows({k: r.get(k, "") for k in FIELDS} for r in keep)
    return {r["commit_id"] for r in keep}


CLAIMS = C.WORK / "claims"


def claim(commit_id: str) -> bool:
    """Atomically reserve a commit so that two parallel workers never mine the same one.

    Claim files of commits that never finished (worker was stopped) are reclaimed after 1 h.
    """
    CLAIMS.mkdir(parents=True, exist_ok=True)
    f = CLAIMS / commit_id
    if f.exists() and time.time() - f.stat().st_mtime > 3600:
        f.unlink(missing_ok=True)
    try:
        with open(f, "x") as fh:
            fh.write(str(os.getpid()))
        return True
    except FileExistsError:
        return False


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", default="apache/zookeeper")
    ap.add_argument("--limit", type=int, default=0, help="stop after N new commits (0 = all)")
    ap.add_argument("--buggy-first", action="store_true",
                    help="process bug-inducing commits first (useful for a parallel second miner)")
    ap.add_argument("--worker", default="", help="suffix for a separate clone + output CSV")
    ap.add_argument("--reverse", action="store_true",
                    help="newest commits first (lets a second worker meet the first in the middle)")
    ap.add_argument("--max-minutes", type=float, default=0,
                    help="stop cleanly before starting a new commit after N minutes (CI job limit)")
    ap.add_argument("--shard", default="", help="i/n: only process commits whose index %% n == i")
    ap.add_argument("--retry-timeouts", action="store_true",
                    help="second pass: re-mine every commit whose latest status is timeout "
                         "(use with a larger MJIT_PIT_TIMEOUT); new rows supersede the old ones")
    a = ap.parse_args()
    global OUT
    if a.worker:
        OUT = C.DATA_PROCESSED / f"mutation_runs_{a.worker}.csv"
    C.ensure_dirs()
    repo = C.REPOS / (a.project.split("/")[1] + (f"_{a.worker}" if a.worker else ""))
    clone(f"https://github.com/{a.project}.git", repo)

    todo = sample(a.project)
    if a.buggy_first:
        todo = todo.sort_values(["buggy", "author_date"], ascending=[False, True])
    if a.reverse:
        todo = todo.iloc[::-1]
    if a.retry_timeouts:
        from mjit.data import load_mutation_runs
        runs = load_mutation_runs()
        todo = todo[todo.commit_id.isin(set(runs[runs.status == "timeout"].commit_id))]
        print(f"retry pass: {len(todo)} timed-out commits, budget {C.PIT_TIMEOUT_S} s", flush=True)
    if a.shard:
        i, k = (int(x) for x in a.shard.split("/"))
        todo = todo.iloc[[j for j in range(len(todo)) if j % k == i]]
    seen = _own_done_ids() if a.retry_timeouts else done_ids()
    started = time.time()
    new_file = not OUT.exists()
    n = 0
    with open(OUT, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        for _, row in todo.iterrows():
            if row.commit_id in seen:
                continue
            if a.max_minutes and (time.time() - started) / 60 > a.max_minutes:
                print("time budget reached, stopping cleanly", flush=True)
                break
            t0 = time.perf_counter()
            dep = dependency_features(repo, row.commit_id)
            dep_s = time.perf_counter() - t0
            if (not a.retry_timeouts and row.commit_id in done_ids(rewrite=False)) \
                    or not claim(row.commit_id):
                continue                       # done or being processed by another worker
            try:
                rec = run_commit(repo, row.commit_id, C.PIT_RUNS / row.commit_id[:12])
            except Exception as e:  # keep mining; record the failure
                from mjit.mutation import EMPTY_FEATURES, RunRecord
                rec = RunRecord(row.commit_id, status="error", message=str(e)[:300],
                                features=dict(EMPTY_FEATURES))
            d = asdict(rec)
            feats = d.pop("features")
            out = {**d, **dep, **feats, "project": a.project, "buggy": int(row.buggy),
                   "author_date": int(row.author_date), "dep_s": round(dep_s, 3), "host": C.HOST,
                   "pit_budget_s": C.PIT_TIMEOUT_S}
            w.writerow({k: out.get(k, "") for k in FIELDS})
            fh.flush()
            n += 1
            print(f"[{n}] {row.commit_id[:10]} buggy={int(row.buggy)} {rec.status:12s} "
                  f"build={rec.build_s:6.1f}s pit={rec.pit_s:6.1f}s mutants={rec.n_mutants}", flush=True)
            if a.limit and n >= a.limit:
                break


if __name__ == "__main__":
    main()
