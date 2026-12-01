# PENDING TASKS (deferred by the student - do only when asked)

## P1. Mutation mining - runs on GitHub Actions
Local mining was stopped on 30-11-2026 with 68 of 157 commits mined (24 with mutation
results, 1 bug-inducing); all of it is committed. All 10 bug-inducing commits were attempted.
The remaining ~89 commits are mined by the workflow `.github/workflows/mine-mutation.yml`:

* GitHub -> Actions -> "Mine mutation evidence" -> Run workflow (inputs: PIT budget, minutes).
* Each run uses 2 parallel shards for up to ~5 h and commits new rows to `data/processed/`.
* Re-run until a run commits "nothing new". Rows record `host` (local-windows / github-actions)
  so the cost analysis can separate the two machines.

From the command line: `gh workflow run mine-mutation.yml -R Nikhil630-pro/<repo>` and
`gh run watch -R Nikhil630-pro/<repo>`.

Optional (decide later): re-try the timed-out bug-inducing commits with a longer budget,
e.g. `$env:MJIT_PIT_TIMEOUT='900'`, to get more than 1 bug-inducing mutation result.
This is the only way RQ1/RQ2 can become answerable on ZooKeeper.

## P2. Refresh results, paper and slides (after P1)
```powershell
python scripts/s04_mutation_experiment.py; python scripts/s05_cost_analysis.py
python scripts/s06_build_paper.py; python scripts/s07_build_slides.py
```
The with/without-mutation comparison (RQ1/RQ2) starts automatically once at least
3 bug-inducing commits have mutation results.

## P3. Before submission
- Put your name, roll number, guide and university in `scripts/paper_meta.py`, then re-run
  `python scripts/s06_build_paper.py` (the title page currently shows placeholders).
- Check the Literature Review section with your supervisor.
- In Word: right-click the Table of Contents -> Update Field.
