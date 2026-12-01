# Does Mutation Evidence Improve the Accuracy and Reliability of Change-Level Regression Risk Prediction?

Replication package for the final-year research project. It contains the code, data pipeline,
results and the generated paper and slides.

## Research questions

| RQ | Question | Script |
|----|----------|--------|
| RQ0 | How accurate and how well calibrated are change-metric JIT models under a strict time split? | `s02_baseline_full.py` |
| RQ1 | Do mutation features add accuracy (AUC, PR-AUC, F1) over change + dependency features? | `s04_mutation_experiment.py` |
| RQ2 | Do mutation features improve calibration (ECE, MCE, Brier), before and after Platt / temperature / isotonic calibration? | `s02`, `s04` |
| RQ3 | What does mutation evidence cost (build + PIT time, failure rate, evidence yield)? | `s05_cost_analysis.py` |

## Layout

```
mjit/                  library code
  config.py            paths, feature lists, split years, tool locations
  data.py              ApacheJIT download/load, time-ordered split
  models.py            logistic regression + random forest baselines
  calibration.py       ECE / MCE / Brier, Platt / temperature / isotonic calibrators
  evaluation.py        metrics, Wilcoxon, Cliff's delta, bootstrap
  gitutil.py           git helpers, unified-diff -> changed-line parser
  dependency.py        CHID-style impact features (fan-in via git grep)
  mutation.py          build + PIT per commit, mutant-to-change mapping, mutation features
  experiment.py        nested-model repeated CV used for RQ1/RQ2
scripts/               s01..s07 (one per project phase, see run_all.ps1)
tests/                 pytest unit tests (no Maven needed)
data/raw/              apachejit_total.csv (downloaded automatically)
data/processed/        mutation_runs.csv (one row per mined commit; resumable)
results/tables, results/figures
paper/                 generated paper (.docx) and slides (.pptx)
work/                  git clones and raw PIT reports (large, can be deleted)
```

## Setup

* Python 3.11+ (`pip install -r requirements.txt`)
* Git
* JDK 8 to build 2018-19 ZooKeeper (set `MJIT_JAVA_HOME`)
* Maven 3.9 (set `MJIT_MAVEN`). PIT 1.15.8 is downloaded by Maven on first use.

`netcal` (named in the proposal) needs PyTorch, so the same equal-width-bin ECE/MCE and
Platt/temperature scaling are implemented in `mjit/calibration.py` and covered by unit tests.

## Running

```powershell
./run_all.ps1                         # everything
python scripts/s03_mine_mutation.py --limit 20   # feasibility check: 20 commits
python -m pytest -q tests
```

`s03` is resumable: it appends to `data/processed/mutation_runs.csv` and skips commits already
mined, so it can be stopped and restarted. A second worker can run in parallel on its own clone
and Maven repository, processing bug-inducing commits first:

```powershell
Copy-Item -Recurse "$env:USERPROFILE\.m2\repository" work\m2_b
$env:MJIT_M2 = (Resolve-Path work\m2_b).Path
python scripts/s03_mine_mutation.py --worker b --buggy-first
```

All `mutation_runs*.csv` files are merged by `mjit.data.load_mutation_runs()`. Environment
knobs: `MJIT_PIT_TIMEOUT` (s, default 300), `MJIT_PIT_THREADS`, `MJIT_MAVEN`, `MJIT_JAVA_HOME`.

After mining progresses, refresh results, paper and slides with:

```powershell
python scripts/s04_mutation_experiment.py; python scripts/s05_cost_analysis.py
python scripts/s06_build_paper.py; python scripts/s07_build_slides.py
```

## Mapping to the project plan

| Weeks | Activity | Artefacts |
|-------|----------|-----------|
| 1-2 | Literature review, feasibility (PIT on first commits, baseline) | paper §2, `s01`, `s03 --limit 20`, `s02` |
| 3-5 | Feature extraction, baseline models | `data.py`, `dependency.py`, `models.py`, `s02` |
| 6-8 | Mutation features and experiments | `mutation.py`, `s03`, `s04` |
| 9-10 | Calibration and cost analysis | `calibration.py`, `s02`/`s04` calibration tables, `s05` |
| 11-12 | Report writing and presentation | `s06_build_paper.py`, `s07_build_slides.py` |

## Known limitations

* Mutation evidence is mined for one project (ZooKeeper, after its Maven migration), so the
  mutation sample is small and has few positives. Results on it are exploratory.
* Only tests that map to changed classes by name (plus tests changed in the commit) are run,
  which is a cheap, commit-local test selection rather than the full suite.
* The Java-to-Python transfer (stretch goal) is not attempted. ApacheJIT is Java-only.
