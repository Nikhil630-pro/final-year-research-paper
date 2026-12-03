# Final Year Research Paper - Mutation Evidence for Change-Level Regression Risk

**Research question:** Does mutation evidence improve the accuracy and reliability (calibration)
of change-level (just-in-time) regression risk prediction, and at what cost?

| Item | Location |
|------|----------|
| Research paper (Word) | `Research_Paper_Mutation_Evidence_JIT_Risk.docx` |
| Presentation | `Presentation_Mutation_Evidence_JIT_Risk.pptx` |
| Original proposal | `Does Mutation Evidence Improve the Accuracy and Reliability of Change.docx` |
| Earlier literature notes | `FINALY YEAR PAPER.docx` |
| Code, data, results | [`mutation-jit-risk/`](mutation-jit-risk/README.md) |
| Pending tasks | [`mutation-jit-risk/PENDING.md`](mutation-jit-risk/PENDING.md) |

## RiskLens web app (upload a ZIP, get a risk dashboard)

Company users sign up, upload a ZIP of a git repository, and get a dashboard with a calibrated
bug-risk score for every recent commit, plus optional targeted mutation testing.

```powershell
cd mutation-jit-risk
pip install -r requirements.txt
python webapp/app.py        # then open http://127.0.0.1:5000
```

Details: [`mutation-jit-risk/webapp/README.md`](mutation-jit-risk/webapp/README.md).
Screenshots: [`mutation-jit-risk/docs/webapp_screenshots/`](mutation-jit-risk/docs/webapp_screenshots/).

![Report page](mutation-jit-risk/docs/webapp_screenshots/report.png)

## Running the mutation mining on GitHub

Mining (building historical commits and running PIT) runs on GitHub Actions:
**Actions tab -> "Mine mutation evidence" -> Run workflow.** Each run mines for up to about 5 hours
in two parallel shards and commits the new rows to
`mutation-jit-risk/data/processed/`. Re-run it until the log reports nothing left to mine.

## Working on the paper

Open this repository in GitHub Codespaces (Code -> Codespaces) or clone it, then:

```bash
cd mutation-jit-risk
pip install -r requirements.txt
python scripts/s04_mutation_experiment.py && python scripts/s05_cost_analysis.py
python scripts/s06_build_paper.py && python scripts/s07_build_slides.py
```
