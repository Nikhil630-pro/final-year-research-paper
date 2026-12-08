"""Front matter and Sections 1-4 of the paper (everything before the Results)."""
from __future__ import annotations

import pandas as pd

from mjit import config as C
import paper_lit as L
import paper_text as T


def write_intro_lit(doc, h, n, verdict):
    """Title page, abstract, contents, Section 1 and Section 2."""
    h.title_page(doc)

    doc.add_heading("Abstract", level=1)
    h.para(doc,
           "Change-level (just-in-time, JIT) defect predictors rank commits by their risk of "
           "introducing a bug, but their probabilities are often miscalibrated [1], and it is unclear "
           "whether mutation testing, which helped class-level fault prediction [2], adds value for "
           "individual changes. This study asks whether mutation-based features, added to change-history "
           "and dependency features, improve the accuracy and the calibration of change-level risk "
           "prediction, and at what computational cost. "
           f"Using ApacheJIT [8] ({n['n_total']:,} commits from {n['n_projects']} Apache repositories) "
           "with a strict time-ordered split, a random forest on 12 change metrics reaches AUC "
           f"{n['rf_none_auc']:.3f} on 2017-2019 commits but has an expected calibration error (ECE) of "
           f"{n['rf_none_ece']:.3f}, because it over-estimates risk after the bug rate drops over time. "
           f"Platt scaling fitted on 2016 data lowers ECE to {n['rf_platt_ece']:.3f} without changing the "
           "ranking, while temperature scaling barely helps. We built a pipeline that checks out "
           "historical ZooKeeper commits, builds them, runs PIT on the changed classes and maps mutants to "
           f"changed lines. Of {n['n_prod']} commits that changed production Java code, {n['n_ok']} "
           f"produced mutation results, at a median cost of {n.get('median_total_s', float('nan')):.0f} s "
           f"per commit. Only {n['n_ok_buggy']} of these were bug-inducing: large bug-inducing changes "
           "usually exceeded the time budget, so mutation evidence is hardest to obtain for the riskiest "
           f"changes. {verdict} To demonstrate practical deployment, we also built RiskLens, a web "
           "application that scores uploaded Git repositories with the calibrated model and runs "
           "targeted PIT mutation testing on demand. The study is fully scripted and reproducible.")
    h.para(doc, T.KEYWORDS, "Keywords: ")
    h.page_break(doc)

    doc.add_heading("Table of Contents", level=1)
    h.toc(doc)
    h.page_break(doc)

    doc.add_heading("1  Introduction", level=1)
    doc.add_heading("1.1  Background and motivation", level=2)
    for p in T.BACKGROUND:
        h.para(doc, p)
    doc.add_heading("1.2  Problem statement", level=2)
    for p in T.PROBLEM:
        h.para(doc, p)
    doc.add_heading("1.3  Objectives", level=2)
    h.numbered(doc, T.OBJECTIVES)
    doc.add_heading("1.4  Research questions", level=2)
    h.numbered(doc, T.RQS, "List Bullet")
    doc.add_heading("1.5  Contributions", level=2)
    h.numbered(doc, T.CONTRIBUTIONS)
    doc.add_heading("1.6  Organisation of the paper", level=2)
    h.para(doc, T.ORGANISATION)

    doc.add_heading("2  Literature Review", level=1)
    h.para(doc, L.LIT_INTRO)
    for title, paras in L.LIT_SECTIONS:
        doc.add_heading(title, level=2)
        for p in paras:
            h.para(doc, p)
    doc.add_heading("2.6  Summary and research gap", level=2)
    h.table(doc, pd.DataFrame(L.LIT_TABLE, columns=L.LIT_TABLE_COLUMNS),
            "Table 1. Comparison of related work with this study.")
    for p in L.GAP:
        h.para(doc, p)


def write_method(doc, h, n, t):
    """Section 3 (Methodology)."""
    doc.add_heading("3  Methodology", level=1)
    doc.add_heading("3.1  Overview", level=2)
    h.para(doc, "The study has four stages. (1) Train change-metric baselines on the full ApacheJIT "
           "dataset and measure their accuracy and calibration (RQ0). (2) For a sample of commits, "
           "compute dependency and mutation features by building each commit and running PIT. "
           "(3) Compare models with and without mutation features on that sample (RQ1, RQ2). "
           "(4) Record the time of every step to analyse cost (RQ3). The steps are:")
    h.numbered(doc, [
        "Data collection: load ApacheJIT and clone the project repository.",
        "Feature extraction: change metrics (from ApacheJIT), dependency features (git) and mutation "
        "features (Maven build + PIT).",
        "Modelling: logistic regression and random forest, followed by post-hoc calibration.",
        "Evaluation: time-ordered split on the full data, repeated cross-validation on the mutation "
        "sample, accuracy and calibration metrics, and statistical tests.",
        "Cost analysis: wall-clock time of build, PIT and feature extraction per commit.",
    ])

    doc.add_heading("3.2  Dataset", level=2)
    h.para(doc,
           f"ApacheJIT [8] contains {n['n_total']:,} commits from {n['n_projects']} Apache repositories "
           "(2003-2019), each labelled bug-inducing or clean and described by Kamei-style change "
           "metrics. apache/hadoop has no bug-inducing labels in the dataset (its bugs are attributed to "
           "the hadoop-hdfs and hadoop-mapreduce repositories) and is excluded. Table 2 profiles the data.")
    ds = t["t1_dataset"].copy()
    ds["project"] = ds.project.str.replace("apache/", "")
    h.table(doc, ds[["project", "commits", "buggy", "bug_rate", "first_year", "last_year", "excluded"]],
            "Table 2. ApacheJIT projects.")
    h.para(doc,
           "Mutation analysis requires building each commit, which is expensive, so it is run on a "
           "sample. ZooKeeper is the smallest ApacheJIT project and its recent snapshots build in under "
           f"a minute. It moved from Ant to Maven on 2018-12-20; the {n['n_population']} ApacheJIT "
           f"ZooKeeper commits from that date onward ({n['n_population_buggy']} bug-inducing) form the "
           "eligible population for the mutation experiment.", "Mutation sample. ")

    doc.add_heading("3.3  Feature engineering", level=2)
    h.para(doc, "The 12 ApacheJIT metrics: lines added and deleted (la, ld); files, directories and "
           "subsystems touched (nf, nd, ns); entropy of the change across files (ent); number of "
           "developers who previously changed the files (ndev); average time since last change (age); "
           "unique prior changes (nuc); and developer experience overall, recent and in the subsystem "
           "(aexp, arexp, asexp) [9].", "Change metrics. ")
    h.para(doc, "For each changed production class we count the Java files in the same snapshot that "
           "reference it by name (git grep), approximating the static impact set used by change-impact "
           "tools [4]. Six features result: changed production files, changed test files, test ratio, "
           "fan-in sum, fan-in maximum and distinct packages.", "Dependency (CHID-style) features. ")
    h.para(doc, "For each commit we check out the snapshot, build the Maven module that contains most of "
           "the changed production classes, and select tests: test classes changed in the commit plus "
           "<Class>Test for each changed class. PIT 1.15.8 [11] then mutates only the changed classes "
           "with its default mutators. Each mutant is located relative to the diff: on change (its line "
           f"was added or modified), near change (within +/-{C.NEAR_WINDOW} lines) or elsewhere in the "
           "class. Ten features result (Appendix A).", "Mutation features. ")

    doc.add_heading("3.4  Prediction models", level=2)
    h.para(doc, "Two standard JIT baselines are used: L2-regularised logistic regression on log1p-"
           "transformed, standardised features, and a random forest of 300 trees (minimum 5 samples per "
           "leaf). Class re-weighting is not used, because it deliberately distorts predicted "
           "probabilities and this study measures calibration.")

    doc.add_heading("3.5  Calibration methods and metrics", level=2)
    h.para(doc, "Three post-hoc calibrators are compared with no calibration: Platt scaling (logistic "
           "regression on the model's logit), temperature scaling (a single divisor of the logit "
           "chosen to minimise log-loss [10]) and isotonic regression (a monotone step function). They "
           "are fitted on data that is later in time than the training data and applied to the test data.")
    h.para(doc, "Expected calibration error, ECE = sum over bins b of (|B_b| / N) * |acc(B_b) - conf(B_b)|, "
           "with 10 equal-width probability bins, where acc is the observed bug-inducing rate and conf "
           "the mean predicted probability in the bin. Maximum calibration error (MCE) is the largest "
           "bin gap. The Brier score is the mean squared difference between predicted probability and "
           "the 0/1 label. Reliability diagrams plot acc against conf per bin.", "Metrics. ")

    doc.add_heading("3.6  Evaluation design and statistical analysis", level=2)
    h.para(doc, f"Models are trained on commits up to {C.TRAIN_END_YEAR}, calibrators are fitted on "
           f"{C.CALIB_YEAR}, and everything is tested on {C.TEST_START_YEAR}-2019. This mirrors "
           "ApacheJIT's recommendation to test on the last three years and prevents information from "
           "the future leaking into training. Accuracy is measured with ROC-AUC, PR-AUC, F1 and the "
           "Matthews correlation coefficient (MCC) at a 0.5 threshold.", "Full dataset (RQ0). ")
    h.para(doc, "A change model trained on all ApacheJIT commits that predate the sample supplies a "
           "change-risk logit for each sampled commit. Three nested logistic models are compared using "
           "identical folds of 20x repeated stratified k-fold cross-validation (k = 5, reduced to the "
           "number of bug-inducing commits when fewer): M1 change; M2 change + dependency; M3 change + "
           "dependency + mutation. Each is also evaluated with Platt and isotonic calibration fitted by "
           "inner cross-validation on the training fold. The comparison M2 vs M3 isolates the effect of "
           "mutation evidence.", "Mutation sample (RQ1, RQ2). ")
    h.para(doc, "Paired Wilcoxon signed-rank tests over the 20 repeats test differences between M2 and "
           "M3; Cliff's delta measures effect size (negligible < 0.147 <= small < 0.33 <= medium < "
           "0.474 <= large). Mann-Whitney U tests compare each feature between bug-inducing and clean "
           "commits. The significance level is 0.05.", "Statistical tests. ")
    h.para(doc, "For every commit the pipeline records the wall-clock time of the build, the PIT run and "
           "the dependency-feature extraction, the number of mutants and the outcome (success, no "
           "production code, no tests, build failure or time-out).", "Cost measurement (RQ3). ")


def write_impl(doc, h, n):
    """Section 4 (Implementation and experimental setup)."""
    doc.add_heading("4  Implementation and Experimental Setup", level=1)
    doc.add_heading("4.1  Tools and environment", level=2)
    h.numbered(doc, [
        "Python 3.13 with pandas, NumPy, SciPy, scikit-learn, matplotlib and Flask for modelling, "
        "analysis and the RiskLens web prototype.",
        "Git and PyDriller [12] for repository access.",
        "Apache Maven 3.9.9 and JDK 8 to build historical ZooKeeper snapshots.",
        "PIT 1.15.8 (pitest-maven) for mutation analysis [11].",
        "Windows 11 workstation with 16 logical CPUs and 15 GB RAM.",
    ], "List Bullet")
    h.para(doc, "The netcal library named in the proposal requires PyTorch, so the same ECE/MCE and "
           "Platt/temperature formulas were implemented directly and checked with unit tests.")

    doc.add_heading("4.2  System architecture", level=2)
    h.para(doc, "The code is a Python package (mjit) plus one script per project phase:")
    h.numbered(doc, [
        ("data.py - ", "downloads ApacheJIT, applies the time split and merges mining output."),
        ("gitutil.py - ", "git helpers and a unified-diff parser that returns changed line numbers."),
        ("dependency.py - ", "computes the dependency (impact-set) features."),
        ("mutation.py - ", "builds a commit, selects tests, runs PIT, maps mutants to changed lines."),
        ("models.py, calibration.py, evaluation.py - ", "models, calibrators, metrics and tests."),
        ("metrics.py, risk.py - ", "git-log change-metric extractor and pre-trained calibrated model."),
        ("experiment.py - ", "nested-model repeated cross-validation for RQ1/RQ2."),
        ("webapp/ - ", "RiskLens Flask web application (auth, ZIP upload, background worker, report UI)."),
        ("scripts s01-s08 - ", "dataset profile, baselines, mining, experiment, cost, paper, slides, guide."),
    ], "List Bullet")

    doc.add_heading("4.3  Mutation pipeline details", level=2)
    h.para(doc, "Several practical problems had to be solved to run PIT on historical commits:")
    h.numbered(doc, [
        "ZooKeeper tests expect a build.test.dir directory; the pipeline creates it and passes it to "
        "the forked test JVMs.",
        "Some tests already fail on the unmutated snapshot, and PIT refuses to run then. The pipeline "
        "reads the failing test classes from PIT's log, removes them and retries once.",
        "Some tests start servers and run for minutes, so each commit has a wall-clock budget of "
        f"{n['pit_budget_s']} s; when it is exceeded, the whole process tree is killed and the commit "
        "is recorded as a time-out.",
        "Mining is resumable and can run as two parallel workers (one in time order, one "
        "bug-inducing-first), each with its own clone and Maven repository.",
    ])
    h.para(doc, "Thirteen unit tests cover the diff parser, mutant-to-line mapping, PIT report parsing, "
           "failing-test detection, calibration metrics, calibrators, git metric extraction and safe ZIP "
           "handling, complemented by an end-to-end web application test (e2e_webapp.py).")

    doc.add_heading("4.4  RiskLens: Practical Web Application Prototype", level=2)
    h.para(doc, "To show how the research translates into live engineering practice, we built RiskLens "
           "(mutation-jit-risk/webapp/), a multi-user Flask web prototype on top of the calibrated "
           "baseline model. Users register a company account, upload a ZIP archive of any Git repository "
           "(including its .git history), and choose how many recent commits (100-1000) to score. "
           "On startup, mjit/risk.py trains and caches a 200-tree random forest on ApacheJIT commits "
           "up to 2015 with Platt scaling fitted on 2016 data.")
    h.para(doc, "A background worker safely unpacks the archive with path-traversal and zip-bomb checks "
           "(webapp/analysis.py), computes the 12 Kamei-style change metrics directly from git log "
           "(mjit/metrics.py), ranks commits into High (>=61%), Medium (>=25%) and Low risk bands, "
           "and computes static fan-in impact for the 25 riskiest commits. For Java/Maven repositories, "
           "users can optionally trigger on-demand PIT mutation testing on the riskiest testable commits. "
           "Source files are deleted immediately after scoring, while SQLite stores per-user metrics, "
           "reports and CSV exports with CSRF protection and tenant isolation.")
    shots = C.ROOT / "docs" / "webapp_screenshots"
    h.figure(doc, shots / "upload.png",
             "Figure 1. RiskLens upload screen for submitting a repository ZIP and optional mutation check.",
             width=5.4)
    h.figure(doc, shots / "report.png",
             "Figure 2. RiskLens commit risk report showing calibrated risk bands, timeline and commit table.",
             width=4.4)
