"""CHID-style dependency / change-impact features.

The static impact set of a change is approximated by the set of Java files in the snapshot
that reference (by whole-word simple class name) any production class the change touches.
This is the reference-graph fan-in used by lightweight change-impact analysis tools; it is
cheap (one `git grep` per class) and needs no build.
"""
from __future__ import annotations

from pathlib import Path, PurePosixPath

from .gitutil import changed_files, git


def is_java(path: str) -> bool:
    return path.endswith(".java")


def is_test(path: str) -> bool:
    p = path.lower()
    return "/src/test/" in p or p.startswith("src/test/") or PurePosixPath(p).name.endswith("test.java")


def class_name(path: str) -> str:
    return PurePosixPath(path).stem


def package_of(path: str) -> str:
    parts = PurePosixPath(path).parts
    if "java" in parts:
        i = len(parts) - 1 - list(reversed(parts)).index("java")
        return ".".join(parts[i + 1:-1])
    return str(PurePosixPath(path).parent)


def fan_in(repo: Path, commit: str, cls: str, self_path: str) -> int:
    out = git(repo, "grep", "-l", "-w", "-F", cls, commit, "--", "*.java", check=False)
    files = {l.split(":", 1)[1] for l in out.splitlines() if ":" in l}
    files.discard(self_path)
    return len(files)


def fan_ins(repo: Path, commit: str, prod: list[str]) -> list[int]:
    """Fan-in of every changed class with ONE `git grep -o` pass (same result as fan_in per
    class, but O(1) git calls instead of O(classes) - matters for large commits)."""
    if not prod:
        return []
    names = sorted({class_name(f) for f in prod})
    args = ["grep", "-o", "-w", "-F"]
    for n in names:
        args += ["-e", n]
    out = git(repo, *args, commit, "--", "*.java", check=False)
    refs: dict[str, set[str]] = {n: set() for n in names}
    for line in out.splitlines():
        parts = line.split(":")          # <commit>:<path>:<matched name>
        if len(parts) >= 3 and parts[-1] in refs:
            refs[parts[-1]].add(":".join(parts[1:-1]))
    return [len(refs[class_name(f)] - {f}) for f in prod]


def dependency_features(repo: Path, commit: str) -> dict:
    files = [f for f in changed_files(repo, commit) if is_java(f)]
    prod = [f for f in files if not is_test(f)]
    tests = [f for f in files if is_test(f)]
    fanins = fan_ins(repo, commit, prod)
    return {
        "dep_java_files": len(prod),
        "dep_test_files": len(tests),
        "dep_test_ratio": len(tests) / len(files) if files else 0.0,
        "dep_fanin_sum": int(sum(fanins)),
        "dep_fanin_max": int(max(fanins)) if fanins else 0,
        "dep_packages": len({package_of(f) for f in prod}),
    }
