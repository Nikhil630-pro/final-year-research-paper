"""Mutation-evidence extraction with PIT for a single commit.

Pipeline per commit (all steps timed for the cost analysis):

1. ``git checkout -f <commit>`` and clean the working tree.
2. Build the Maven module holding the changed production classes (tests skipped).
3. Select tests: test classes changed by the commit + ``<Class>Test`` for every changed class.
4. Run PIT on the changed classes only (``skipFailingTests`` so a red baseline test does not
   abort the run - pre-existing failures are a known issue in historical snapshots).
5. Parse ``mutations.xml``; classify every mutant as *on change* (on an added/modified line),
   *near change* (within ``NEAR_WINDOW`` lines) or elsewhere in the changed class.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from . import config as C
from .dependency import is_java, is_test
from .gitutil import changed_lines, git

MAIN_ROOT = "/src/main/java/"
TEST_ROOT = "/src/test/java/"


@dataclass
class Mutant:
    path: str
    line: int
    status: str

    @property
    def covered(self) -> bool:
        return self.status != "NO_COVERAGE"

    @property
    def killed(self) -> bool:
        return self.status in ("KILLED", "TIMED_OUT", "MEMORY_ERROR")


@dataclass
class RunRecord:
    commit_id: str
    status: str = "ok"   # ok | no_prod_java | build_failed | no_tests | pit_failed | timeout
    module: str = ""
    n_target_classes: int = 0
    n_target_tests: int = 0
    build_s: float = 0.0
    pit_s: float = 0.0
    n_mutants: int = 0
    message: str = ""
    features: dict = field(default_factory=dict)


def fqcn(path: str, root: str) -> str:
    rel = path.split(root, 1)[1]
    return rel[:-len(".java")].replace("/", ".")


def module_of(path: str, root: str) -> str:
    return path.split(root, 1)[0]


def select_targets(repo: Path, commit: str, lines: dict[str, set[int]]):
    """Return (module, target classes, target tests) for the commit, or None."""
    prod = [p for p in lines if is_java(p) and MAIN_ROOT in "/" + p and not is_test(p)]
    if not prod:
        return None
    mods: dict[str, list[str]] = {}
    for p in prod:
        mods.setdefault(module_of("/" + p, MAIN_ROOT).lstrip("/"), []).append(p)
    module = max(mods, key=lambda m: len(mods[m]))   # one PIT run per commit
    classes = sorted({fqcn("/" + p, MAIN_ROOT) for p in mods[module]})

    listing = git(repo, "ls-tree", "-r", "--name-only", commit, "--", f"{module}/src/test/java")
    test_fq = {PurePosixPath(t).stem: fqcn("/" + t, TEST_ROOT)
               for t in listing.splitlines() if t.endswith(".java")}
    tests = {fqcn("/" + p, TEST_ROOT) for p in lines
             if p.startswith(module + "/") and TEST_ROOT in "/" + p and p.endswith("Test.java")}
    for c in classes:
        simple = c.rsplit(".", 1)[-1]
        for cand in (f"{simple}Test", f"Test{simple}"):
            if cand in test_fq:
                tests.add(test_fq[cand])
    return module, classes, sorted(tests)


def parse_pit_xml(xml_path: Path, class_to_path: dict[str, str]) -> list[Mutant]:
    muts = []
    for m in ET.parse(xml_path).getroot().iter("mutation"):
        cls = m.findtext("mutatedClass").split("$", 1)[0]
        path = class_to_path.get(cls)
        if path is not None:
            muts.append(Mutant(path, int(m.findtext("lineNumber")), m.get("status")))
    return muts


def mutation_features(muts: list[Mutant], lines: dict[str, set[int]],
                      window: int = C.NEAR_WINDOW) -> dict:
    on, near = [], []
    for mu in muts:
        changed = lines.get(mu.path, set())
        if mu.line in changed:
            on.append(mu)
        if any(abs(mu.line - l) <= window for l in changed):
            near.append(mu)

    def ratio(a, b):
        return a / b if b else 0.0

    k_on = sum(m.killed for m in on)
    c_on = sum(m.covered for m in on)
    return {
        "mut_on_change": len(on),
        "mut_on_change_killed": k_on,
        "mut_on_change_survived": sum(m.covered and not m.killed for m in on),
        "mut_on_change_nocov": len(on) - c_on,
        "mut_score_change": ratio(k_on, len(on)),
        "mut_cov_change": ratio(c_on, len(on)),
        "mut_near_change": len(near),
        "mut_score_near": ratio(sum(m.killed for m in near), len(near)),
        "mut_score_class": ratio(sum(m.killed for m in muts), len(muts)),
        "mut_has_evidence": int(len(near) > 0),
    }


EMPTY_FEATURES = {k: 0 for k in C.MUTATION_FEATURES}

_RED = re.compile(r"testClass=([\w.$]+), name=.*?did not\s+pass without mutation", re.S)


def failing_test_classes(log_text: str) -> set[str]:
    """Test classes PIT reported as failing on the unmutated code."""
    return {m.split("$", 1)[0] for m in _RED.findall(log_text)}

MVN_SKIPS = ["-Drat.skip=true", "-Dcheckstyle.skip=true", "-Dspotbugs.skip=true",
             "-Dmaven.javadoc.skip=true", "-Dfindbugs.skip=true", "-Denforcer.skip=true"]
if C.MAVEN_REPO_LOCAL:
    MVN_SKIPS.append(f"-Dmaven.repo.local={C.MAVEN_REPO_LOCAL}")


def _run(cmd: list[str], cwd: Path, timeout: int, log: Path) -> tuple[int, float]:
    env = dict(os.environ, JAVA_HOME=C.JAVA_HOME)
    env["PATH"] = str(Path(C.JAVA_HOME) / "bin") + os.pathsep + env.get("PATH", "")
    t0 = time.perf_counter()
    with open(log, "ab") as fh:
        # own process group on POSIX, so a time-out can kill Maven and every forked JVM
        extra = {} if os.name == "nt" else {"start_new_session": True}
        proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=fh, stderr=subprocess.STDOUT, **extra)
        try:
            rc = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            _kill_tree(proc)
            rc = -999
    return rc, time.perf_counter() - t0


def _kill_tree(proc: subprocess.Popen) -> None:
    """Kill Maven *and* the JVMs it forked (PIT minions, surefire)."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
    else:
        import signal
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    try:
        proc.wait(timeout=30)
    except subprocess.TimeoutExpired:
        pass


def run_commit(repo: Path, commit: str, out_dir: Path, offline: bool = C.MVN_OFFLINE) -> RunRecord:
    """Build + PIT one commit; returns a timed RunRecord with mutation features."""
    rec = RunRecord(commit, features=dict(EMPTY_FEATURES))
    out_dir.mkdir(parents=True, exist_ok=True)
    log = out_dir / "run.log"
    log.write_text("")
    git(repo, "checkout", "-q", "-f", commit)
    git(repo, "clean", "-q", "-fdx", check=False)   # best effort: Windows may lock jars briefly

    lines = changed_lines(repo, commit)
    sel = select_targets(repo, commit, lines)
    if sel is None:
        rec.status = "no_prod_java"
        return rec
    module, classes, tests = sel
    rec.module, rec.n_target_classes, rec.n_target_tests = module, len(classes), len(tests)
    if not tests:
        rec.status = "no_tests"
        return rec

    build = ["-q", "-pl", module, "-am", "-DskipTests", "install"] + MVN_SKIPS
    rc, rec.build_s = _run([C.MAVEN, "-B"] + (["-o"] if offline else []) + build, repo,
                           C.BUILD_TIMEOUT_S, log)
    if rc not in (0, -999) and offline:  # a new dependency may be needed: retry online once
        rc, t = _run([C.MAVEN, "-B"] + build, repo, C.BUILD_TIMEOUT_S, log)
        rec.build_s += t
    if rc != 0:
        rec.status = "timeout" if rc == -999 else "build_failed"
        return rec

    mod_dir = repo / module
    tmp = mod_dir / "target" / "pittmp"
    (mod_dir / "target" / "surefire").mkdir(parents=True, exist_ok=True)
    tmp.mkdir(parents=True, exist_ok=True)
    pit = [C.MAVEN, "-B"] + (["-o"] if offline else []) + [
           f"org.pitest:pitest-maven:{C.PIT_VERSION}:mutationCoverage",
           "-DtargetClasses=" + ",".join(c + "*" for c in classes),
           "-DtargetTests=" + ",".join(tests),
           "-DoutputFormats=XML", "-DtimestampedReports=false", "-DskipFailingTests=true",
           f"-Dthreads={C.PIT_THREADS}", f"-DtimeoutFactor={C.PIT_TIMEOUT_FACTOR}", f"-DtimeoutConstant={C.PIT_TIMEOUT_CONST_MS}",
           f"-DjvmArgs=-Dbuild.test.dir={tmp}"] + MVN_SKIPS
    rc, rec.pit_s = _run(pit, mod_dir, C.PIT_TIMEOUT_S, log)
    if rc not in (0, -999):
        # Historical snapshots often contain tests that are red before any mutation (flaky or
        # environment-dependent). PIT refuses to run then; exclude those test classes and retry once.
        red = failing_test_classes(log.read_text(errors="replace"))
        remaining = [t for t in tests if t not in red]
        if red and remaining:
            retry = [a for a in pit if not a.startswith("-DtargetTests=")]
            retry.append("-DtargetTests=" + ",".join(remaining))
            rc, t2 = _run(retry, mod_dir, max(C.PIT_TIMEOUT_S - int(rec.pit_s), 30), log)
            rec.pit_s += t2
            rec.n_target_tests = len(remaining)
    xml = mod_dir / "target" / "pit-reports" / "mutations.xml"
    if rc != 0 or not xml.exists():
        rec.status = "timeout" if rc == -999 else "pit_failed"
        tail = log.read_text(errors="replace").splitlines()[-300:]
        rec.message = next((l for l in tail if "Failed to execute" in l), "")[:300]
        return rec
    shutil.copy(xml, out_dir / "mutations.xml")
    class_to_path = {fqcn("/" + p, MAIN_ROOT): p for p in lines if MAIN_ROOT in "/" + p}
    muts = parse_pit_xml(xml, class_to_path)
    rec.n_mutants = len(muts)
    rec.features = mutation_features(muts, lines)
    return rec
