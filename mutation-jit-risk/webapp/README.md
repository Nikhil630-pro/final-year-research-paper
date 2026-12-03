# RiskLens - web front end

A web application on top of the research code. Company users sign up, upload a ZIP of a git
repository, and get a dashboard that gives every recent commit a calibrated bug-risk score, with
optional targeted mutation testing.

## Start it (Windows)

```powershell
cd mutation-jit-risk
pip install -r requirements.txt
python webapp/app.py
```

Open http://127.0.0.1:5000, click **Sign up**, then **+ New analysis**.
The first start trains and caches the risk model, which takes about 20 s. Later starts are instant.

## Using it

1. **Sign up** with company name, email and password. Each account only sees its own data.
2. **New analysis** → choose a ZIP of the project folder **including the hidden `.git` folder**.
   * Windows: right-click the folder → *Send to → Compressed (zipped) folder*
     (enable *View → Hidden items* first, so `.git` is included).
   * Mac/Linux: `zip -r project.zip myproject`
3. Choose how many recent commits to analyse (100-1000) and, optionally, tick
   **mutation testing** (Java + Maven projects only; takes minutes per commit).
4. The report page shows live progress, then:
   * summary cards: High / Medium / Low commits and the expected number of bug-inducing commits
   * risk-over-time and risk-distribution charts
   * authors table and a searchable table of every commit with its risk, size and impact
   * for mutation-tested commits: % of injected faults the tests caught, survived and untested mutants
   * **Download CSV** with all metrics and scores
5. The **dashboard** lists every analysis, with live status while running.

## What it does internally

| Step | Code |
|------|------|
| Safe unzip (path-traversal and zip-bomb checks), find `.git` | `webapp/analysis.py` |
| 12 change metrics per commit from `git log --numstat` | `mjit/metrics.py` |
| Calibrated risk (random forest + Platt, trained on 60,922 ApacheJIT commits) | `mjit/risk.py` |
| Dependency impact (fan-in) for the 25 riskiest commits | `mjit/dependency.py` |
| Optional PIT mutation testing of the riskiest *testable* commits | `mjit/mutation.py` |
| Users, jobs (SQLite), login, CSRF protection, per-user isolation | `webapp/db.py`, `webapp/app.py` |

## Accuracy

* ApacheJIT test commits (2017-2019): AUC 0.83, ECE 0.10 after calibration.
* ZooKeeper, with metrics computed from git exactly as this app does: AUC 0.82, ECE 0.05
  (`python tests/validate_metrics.py <zookeeper-clone>`).
* Treat the scores as a prioritisation aid. The ranking is more reliable than the exact percentage.

## Configuration (environment variables)

| Variable | Default | Meaning |
|----------|---------|---------|
| `PORT` / `RISKLENS_HOST` | 5000 / 127.0.0.1 | Use `RISKLENS_HOST=0.0.0.0` to allow other PCs on the network |
| `RISKLENS_DATA` | `mutation-jit-risk/webapp_data` | Database, job results, secret key |
| `RISKLENS_WORKERS` | 2 | Analyses run in parallel |
| `MJIT_JAVA_HOME`, `MJIT_MAVEN` | JDK 8 / Maven paths | Needed only for mutation testing |
| `MJIT_PIT_TIMEOUT` | 300 | Seconds allowed per mutation-tested commit |

## Privacy and security

* Uploaded source code is deleted as soon as the analysis finishes. Only metrics, commit
  messages, author emails and scores are kept.
* Passwords are stored as salted hashes. Every form has a CSRF token, and a user can only open their own
  reports (anyone else gets 404).
* Upload limit 500 MB, unpacked limit 3 GB.
* This is a research prototype using Flask's built-in server. For real multi-company use, put it
  behind HTTPS (for example nginx) with a production WSGI server, and run mutation testing in an
  isolated container, because it executes the uploaded project's build and tests.

## Tests

```powershell
python -m pytest -q tests                                  # unit tests (13)
python webapp/app.py                                       # in a second terminal:
python tests/e2e_webapp.py path\to\repo.zip [--mutation]   # end-to-end: signup, upload, report, CSV, isolation
```
