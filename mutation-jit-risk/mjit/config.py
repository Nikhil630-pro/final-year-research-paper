"""Central configuration: paths, feature lists, experiment constants.

All scripts import from here so that the whole study can be re-run from one place.
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
RESULTS = ROOT / "results"
FIGURES = RESULTS / "figures"
TABLES = RESULTS / "tables"
WORK = ROOT / "work"
REPOS = WORK / "repos"
PIT_RUNS = WORK / "pit_runs"

APACHEJIT_URL = (
    "https://raw.githubusercontent.com/hosseinkshvrz/apachejit/master/dataset/apachejit_total.csv"
)
APACHEJIT_CSV = DATA_RAW / "apachejit_total.csv"

RANDOM_STATE = 42

# --- Change metrics shipped with ApacheJIT (Kamei et al. style) ---------------------------
SIZE_FEATURES = ["la", "ld", "nf", "nd", "ns", "ent"]
HISTORY_FEATURES = ["ndev", "age", "nuc"]
EXPERIENCE_FEATURES = ["aexp", "arexp", "asexp"]
CHANGE_FEATURES = SIZE_FEATURES + HISTORY_FEATURES + EXPERIENCE_FEATURES

# --- Dependency (CHID-style impact) features computed by mjit.dependency ----------------
DEPENDENCY_FEATURES = [
    "dep_java_files",        # production .java files touched
    "dep_test_files",        # test .java files touched
    "dep_test_ratio",        # test files / all java files touched
    "dep_fanin_sum",         # files that reference any changed class (static impact set)
    "dep_fanin_max",         # largest single-class fan-in
    "dep_packages",          # distinct Java packages touched
]

# --- Mutation features computed by mjit.mutation ------------------------------------------
MUTATION_FEATURES = [
    "mut_on_change",          # mutants generated on changed (added/modified) lines
    "mut_on_change_killed",   # ... of which killed by existing tests
    "mut_on_change_survived", # ... covered but not killed
    "mut_on_change_nocov",    # ... not covered by any selected test
    "mut_score_change",       # killed / generated on changed lines (0 if none)
    "mut_cov_change",         # covered / generated on changed lines
    "mut_near_change",        # mutants within +-NEAR_WINDOW lines of a change
    "mut_score_near",         # kill ratio in that neighbourhood
    "mut_score_class",        # kill ratio over the whole changed classes
    "mut_has_evidence",       # 1 if at least one mutant could be placed on/near the change
]
NEAR_WINDOW = 5

# Projects excluded from the full-data experiment, with the reason recorded in the paper.
# apache/hadoop has 11,964 commits and 0 bug-inducing labels in ApacheJIT (bugs were
# attributed to the hadoop-hdfs / hadoop-mapreduce sub-repositories), so it carries no
# positive signal and would distort calibration.
EXCLUDED_PROJECTS = ["apache/hadoop"]

# Time-ordered split for the full ApacheJIT experiment (mirrors ApacheJIT's own split,
# whose test set is the last three years).
TRAIN_END_YEAR = 2015      # train: <= 2015
CALIB_YEAR = 2016          # calibration / validation set: 2016
TEST_START_YEAR = 2017     # test: 2017-2019

# --- Tooling for the mutation pipeline ------------------------------------------------------
MAVEN = os.environ.get("MJIT_MAVEN", r"C:\tools\apache-maven-3.9.9\bin\mvn.cmd")
JAVA_HOME = os.environ.get("MJIT_JAVA_HOME", r"C:\Program Files\Java\jdk1.8.0_202")
PIT_VERSION = "1.15.8"
# Optional private Maven repository per mining worker, so parallel workers never overwrite each
# other's installed SNAPSHOT jars.
MAVEN_REPO_LOCAL = os.environ.get("MJIT_M2", "")
# Run Maven offline first (fast on a warm local ~/.m2). CI machines start with an empty cache,
# so the GitHub Actions workflow sets MJIT_MVN_OFFLINE=0.
MVN_OFFLINE = os.environ.get("MJIT_MVN_OFFLINE", "1") == "1"
# Where the timing numbers come from (cost analysis must not mix machines silently).
HOST = "github-actions" if os.environ.get("GITHUB_ACTIONS") == "true" else "local-windows"
PIT_THREADS = int(os.environ.get("MJIT_PIT_THREADS", "8"))
BUILD_TIMEOUT_S = 600
# Per-commit PIT budget. A CI-friendly risk signal must be cheap; commits whose selected tests
# need longer are recorded as "timeout" and reported in the cost analysis (RQ3).
PIT_TIMEOUT_S = int(os.environ.get("MJIT_PIT_TIMEOUT", "300"))
# Per-test PIT timeout = factor * normal duration + constant (ms). Integration-style tests in
# ZooKeeper start servers, so a slow mutant must not stall the whole run.
PIT_TIMEOUT_FACTOR = 1.25
PIT_TIMEOUT_CONST_MS = 3000

# ZooKeeper only has a Maven build from this commit (ZOOKEEPER-3029, 2018-12-20) onward.
ZOOKEEPER_MAVEN_EPOCH = 1545287057


def ensure_dirs() -> None:
    for p in (DATA_RAW, DATA_PROCESSED, FIGURES, TABLES, REPOS, PIT_RUNS):
        p.mkdir(parents=True, exist_ok=True)
