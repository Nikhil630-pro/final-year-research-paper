"""Small git helpers (subprocess based, no shell) used by the dependency and mutation miners."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def git(repo: Path, *args: str, check: bool = True) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {r.stderr.strip()}")
    return r.stdout


def clone(url: str, dest: Path) -> None:
    if not (dest / ".git").exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "--quiet", url, str(dest)], check=True)


def changed_files(repo: Path, commit: str) -> list[str]:
    out = git(repo, "diff-tree", "--no-commit-id", "--root", "-r", "--name-only",
              "--diff-filter=AMR", commit)
    return [l.strip() for l in out.splitlines() if l.strip()]


def parse_changed_lines(diff_text: str) -> dict[str, set[int]]:
    """Map new-side file path -> set of new-side line numbers that were added/modified.

    For pure deletions the line at the deletion point is recorded, so that mutants placed
    where code was removed still count as 'on change'.
    """
    res: dict[str, set[int]] = {}
    cur = None
    for line in diff_text.splitlines():
        if line.startswith("+++ "):
            path = line[4:].strip()
            cur = None if path == "/dev/null" else path[2:] if path.startswith("b/") else path
            if cur is not None:
                res.setdefault(cur, set())
            continue
        m = HUNK.match(line)
        if m and cur is not None:
            start = int(m.group(3))
            count = int(m.group(4)) if m.group(4) is not None else 1
            if count == 0:
                res[cur].update({max(start, 1), start + 1})
            else:
                res[cur].update(range(start, start + count))
    return res


def changed_lines(repo: Path, commit: str) -> dict[str, set[int]]:
    parents = git(repo, "rev-list", "--parents", "-n", "1", commit).split()
    base = parents[1] if len(parents) > 1 else "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
    return parse_changed_lines(git(repo, "diff", "-U0", "--no-color", "-M", base, commit))
