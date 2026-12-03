"""Compute the 12 Kamei / ApacheJIT change metrics for any git repository.

ApacheJIT ships these metrics pre-computed; for a company's own repository they are derived here
from `git log --numstat`, so the risk model trained on ApacheJIT can score new commits.

Definitions follow ApacheJIT's construction (per-file values AVERAGED over the changed files for
ndev / nuc, natural-log entropy, subsystem experience from changes to the same files).
Validated against ApacheJIT's published values on all 839 ZooKeeper commits
(tests/validate_metrics.py): Spearman >= 0.95 for 9 metrics, 0.88 for ndev; asexp follows a
different (undocumented) definition in ApacheJIT. End to end, the pre-trained model scores the
same 839 commits with AUC 0.82 / ECE 0.05 on these git-derived metrics, versus AUC 0.91 /
ECE 0.10 on ApacheJIT's own values, so the web app's scores are usable on any git repository.
  la, ld   lines added / deleted            nf  files touched
  nd       directories touched              ns  subsystems (top-level dirs) touched
  ent      Shannon entropy (natural log) of the churn distribution over the changed files
  ndev     mean over files of the distinct developers who changed the file before
  age      mean days since each file was last changed
  nuc      mean over files of the earlier commits that touched the file
  aexp     author's number of earlier commits
  arexp    author's recent experience: sum over earlier commits of 1 / (age in years + 1)
  asexp    mean over files of the author's earlier commits to that file
"""
from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

import pandas as pd

from .gitutil import git

SEP = "\x1e"   # record separator between commits in the git log output


@dataclass
class Commit:
    sha: str
    author: str
    ts: int
    subject: str
    files: list[tuple[str, int, int]] = field(default_factory=list)   # (path, added, deleted)


def read_log(repo: Path, max_commits: int = 0) -> list[Commit]:
    """All non-merge commits, oldest first, with per-file added/deleted line counts."""
    args = ["log", "--no-merges", "--reverse", "--numstat", "--no-renames",
            f"--format={SEP}%H%x1f%ae%x1f%at%x1f%s"]
    out = git(repo, *args)
    commits = []
    for chunk in out.split(SEP)[1:]:
        lines = chunk.strip("\n").split("\n")
        head = lines[0].split("\x1f")
        if len(head) < 4:
            continue
        c = Commit(head[0], head[1].lower(), int(head[2]), head[3])
        for ln in lines[1:]:
            parts = ln.split("\t")
            if len(parts) != 3:
                continue
            a, d, path = parts
            # binary files report '-' for both counts
            c.files.append((path, int(a) if a.isdigit() else 0, int(d) if d.isdigit() else 0))
        if c.files:
            commits.append(c)
    if max_commits and len(commits) > max_commits:
        # keep history for the metrics, but only the last N commits are scored (see compute)
        pass
    return commits


def _subsystem(path: str) -> str:
    parts = PurePosixPath(path).parts
    return parts[0] if len(parts) > 1 else "(root)"


def _directory(path: str) -> str:
    return str(PurePosixPath(path).parent)


def compute(repo: Path, last_n: int = 300) -> pd.DataFrame:
    """Return one row per commit (the most recent `last_n`) with the 12 change metrics."""
    commits = read_log(repo)
    file_devs: dict[str, set[str]] = defaultdict(set)
    file_last_ts: dict[str, int] = {}
    file_changes: dict[str, set[str]] = defaultdict(set)
    author_commits: dict[str, list[tuple[int, set[str]]]] = defaultdict(list)
    author_file: dict[tuple[str, str], int] = defaultdict(int)

    first_scored = max(0, len(commits) - last_n)
    rows = []
    for idx, c in enumerate(commits):
        paths = [p for p, _, _ in c.files]
        if idx >= first_scored:
            la = sum(a for _, a, _ in c.files)
            ld = sum(d for _, _, d in c.files)
            nf = len(paths)
            churn = [a + d for _, a, d in c.files]
            total = sum(churn)
            ent = (-sum((x / total) * math.log(x / total) for x in churn if x > 0)
                   if total > 0 else 0.0)
            subs = {_subsystem(p) for p in paths}
            ages = [(c.ts - file_last_ts[p]) / 86400 for p in paths if p in file_last_ts]
            hist = author_commits[c.author]
            arexp = sum(1.0 / ((c.ts - t) / (365.25 * 86400) + 1) for t, _ in hist)

            def mean(vals):
                return sum(vals) / len(vals) if vals else 0.0
            rows.append({
                "commit_id": c.sha, "author": c.author, "author_date": c.ts,
                "subject": c.subject[:120],
                "la": la, "ld": ld, "nf": nf, "nd": len({_directory(p) for p in paths}),
                "ns": len(subs), "ent": ent,
                "ndev": mean([len(file_devs[p]) for p in paths]),
                "age": mean(ages),
                "nuc": mean([len(file_changes[p]) for p in paths]),
                "aexp": len(hist), "arexp": arexp,
                "asexp": mean([author_file[(c.author, p)] for p in paths]),
            })
        # update history AFTER computing metrics (only the past may be used)
        for p in paths:
            file_devs[p].add(c.author)
            file_last_ts[p] = c.ts
            file_changes[p].add(c.sha)
            author_file[(c.author, p)] += 1
        author_commits[c.author].append((c.ts, {_subsystem(p) for p in paths}))
    return pd.DataFrame(rows)
