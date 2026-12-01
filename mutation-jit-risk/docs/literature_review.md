# Literature review (weeks 1-2)

Numbering matches the paper's reference list. For each work: what it did, what it found, and
what it means for this project. Figures quoted are the authors' reported results, not ours.

| # | Work | Problem / method | Reported finding | Relevance / gap for us |
|---|------|------------------|------------------|-------------------------|
| 1 | Shahini, Bartel, Pohl - *On the calibration of JIT defect prediction*, MSR 2025 | Calibration of three JIT DP techniques; tests post-hoc calibration | All models miscalibrated, ECE 2-35%; post-calibration does not consistently help | Motivates RQ0/RQ2. We re-measure calibration under a strict time split and ask whether a new evidence source (mutation) helps where post-hoc methods are inconsistent |
| 2 | Bowes et al. - *Mutation-aware fault prediction*, ISSTA 2016 | Adds mutation-score metrics to class-level fault predictors | Improvement, varying across systems | Closest prior work. Ours moves from class level to individual changes and adds calibration and cost |
| 3 | Ojdanić et al. - *Mutation testing in evolving systems*, arXiv:2112.14566 | Which mutants are relevant to a code change | Change-relevant mutants can be identified | Justifies restricting mutants to on/near changed lines |
| 4 | Göçmen, Cezayir, Tüzün - *PR-based change impact analysis*, EMSE 2025 | Impact sets for code review (CHID) | Impact analysis helps reviewers | Basis for our dependency features (fan-in impact set) |
| 5 | Moradi Dakhel et al. - *MuTAP*, IST 2024 | Surviving mutants fed back to an LLM to improve generated tests | Up to 28% more real faulty snippets detected; 93.57% mutation score on synthetic bugs | Mutants as a measure of test adequacy; we use the same signal as a risk feature |
| 6 | Haroon, Khan, Gulzar - *LLM test generation under evolution*, arXiv:2603.23443 (2026) | Mutation-driven study, 8 LLMs, 22,374 program variants | Pass rate falls to 66% and branch coverage to 60% under semantic-altering changes | Shows tests lag behind changes, i.e. why change-local test adequacy might signal risk |
| 7 | Fu et al. - *ORION, PR regression detection via structured oracles*, arXiv:2610.35223 (2026) | LLM-built behavioural oracles, differential testing per PR | F1 0.61; ~15 min per PR | Cost reference point for RQ3: heavier per-change analyses cost minutes |
| 8 | Keshavarz, Nagappan - *ApacheJIT*, MSR 2022 | 106,674 labelled commits, 14 Apache Java projects, time-based split | Dataset | Our data source |
| 9 | Kamei et al. - *JIT quality assurance*, TSE 2013 | Change metrics for JIT prediction | Standard baseline | Baseline features |
| 10 | Guo et al. - *On calibration of modern neural networks*, ICML 2017 | ECE, reliability diagrams, temperature scaling | Modern models are over-confident | Calibration metrics and methods |
| 11 | Coles et al. - *PIT*, ISSTA 2016 demo | Bytecode mutation for Java | Practical tool | Mutation engine |
| 12 | Spadini et al. - *PyDriller*, ESEC/FSE 2018 | Repository mining | Tool | Mining (also used by ApacheJIT) |
| 13 | Sowmyadevi, Alphy - *GNN mutation-aware regression test ordering*, MethodsX 2026 | Dependency graphs + traces + mutation for test prioritisation | APFD 88.9% reported | Combining dependency + mutation is not novel by itself, so our claim rests on change-level risk, calibration and cost |

## Research gap (stated conservatively)

No study we found measures whether change-local mutation evidence improves **both**
discrimination **and** calibration of change-level risk predictions, against change-metric and
dependency baselines under a time-ordered evaluation, while also reporting the computational cost.
This gap is provisional: it rests on the works above, not on a systematic review.

## Feasibility check outcome (weeks 1-2)

* ApacheJIT downloads and loads (106,674 commits); a baseline trains in seconds (`s02`).
* PIT 1.15.8 runs on historical ZooKeeper snapshots with JDK 8 + Maven 3.9 once two
  environment issues are handled: ZooKeeper tests need `build.test.dir` to exist, and some
  historical tests fail before any mutation. The pipeline creates the directory, drops
  pre-failing test classes and retries once.
* Pre-2018 ZooKeeper uses Ant, so the mutation sample starts at the Maven migration (2018-12-20).
* Cost per commit is about 30 s (build) plus seconds to minutes (PIT). Integration-style tests
  often exceed a 5-minute budget, which is recorded as a cost finding (RQ3).
