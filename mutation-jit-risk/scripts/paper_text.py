"""Static prose of the paper (Sections 1 and 7). Measured numbers are injected by s06."""

TITLE = ("Does Mutation Evidence Improve the Accuracy and Reliability of "
         "Change-Level Regression Risk Prediction? An Empirical Study")

KEYWORDS = ("Just-in-time defect prediction; mutation testing; probability calibration; "
            "regression risk; PIT; ApacheJIT; empirical software engineering")

# ---------------------------------------------------------------- 1 Introduction
BACKGROUND = [
    "Modern software teams merge many changes every day, and every change can introduce a "
    "regression. Review time and test resources are limited, so teams need to decide which changes "
    "deserve the most attention. Just-in-time (JIT) defect prediction supports this decision: at "
    "commit time it estimates the probability that a change will later be found to be "
    "bug-inducing [9].",
    "A risk score is useful only if it is accurate and trustworthy. Accuracy (discrimination) means "
    "that risky changes are ranked above safe ones. Trustworthiness (calibration) means that the "
    "probability can be taken at face value: among changes scored 0.3, about 30% should really be "
    "bug-inducing. Teams use these numbers to set review thresholds and to budget testing effort, "
    "so a miscalibrated score leads to wasted effort or missed defects even when the ranking is good.",
]

PROBLEM = [
    "Developers cannot test or review every change equally, and risk scores help only if they are "
    "accurate and their probabilities can be trusted. Recent work shows that JIT models are "
    "commonly miscalibrated, with expected calibration error between 2% and 35%, and that post-hoc "
    "calibration does not consistently fix this [1]. Separately, mutation testing, which measures how "
    "well existing tests detect small injected faults, has improved fault prediction at class level, "
    "although gains varied between systems [2].",
    "It is not yet known whether cheap, change-local mutation evidence adds value over standard change "
    "metrics, whether it helps calibration, and whether its computational cost is justified.",
]

OBJECTIVES = [
    "Build baseline change-risk models from change metrics (size, churn, history, experience) and "
    "CHID-style dependency features.",
    "Add mutation-based features and measure the change in accuracy (AUC, PR-AUC, F1).",
    "Measure calibration (ECE, MCE, Brier score, reliability diagrams) before and after post-hoc "
    "calibration (Platt scaling, temperature scaling, isotonic regression).",
    "Measure the runtime cost of mutation analysis and judge whether the benefit justifies it.",
    "(Stretch) Test how well a Java-trained model transfers to Python.",
]

RQS = [
    ("RQ0 (Baseline). ", "How accurate and how well calibrated are change-metric JIT models under a "
     "strict time-ordered evaluation?"),
    ("RQ1 (Accuracy). ", "Do mutation features improve AUC, PR-AUC and F1 over change and dependency "
     "features?"),
    ("RQ2 (Reliability). ", "Do mutation features improve calibration (ECE, MCE, Brier), before and "
     "after post-hoc calibration?"),
    ("RQ3 (Cost). ", "What does mutation evidence cost per commit, and does its benefit justify it?"),
]

CONTRIBUTIONS = [
    "A strict time-ordered accuracy and calibration study of change-metric JIT models on ApacheJIT, "
    "including three post-hoc calibration methods.",
    "An open, resumable pipeline that checks out historical commits, builds them, runs PIT on the "
    "changed classes and maps every mutant to the changed lines of the commit.",
    "A controlled with/without-mutation comparison design (nested models, repeated cross-validation, "
    "paired tests and effect sizes) that runs automatically as mutation data accumulates.",
    "A measured cost analysis of mutation-based risk evidence, including a selection-bias analysis "
    "showing for which changes such evidence can and cannot be obtained.",
    "RiskLens, a working multi-tenant Flask web application that scores uploaded Git repositories in "
    "live-production style using git-derived change metrics, Platt calibration and optional targeted "
    "PIT mutation testing.",
]

ORGANISATION = (
    "Section 2 reviews related work and states the research gap. Section 3 describes the "
    "methodology: data, features, models, calibration and evaluation. Section 4 gives the "
    "implementation, experimental setup and the RiskLens web prototype. Section 5 reports the "
    "results for each research question. Section 6 discusses implications, domain and Sustainable "
    "Development Goal (SDG) alignment, Section 7 discusses threats to validity, and Section 8 "
    "concludes. Appendices list all features, the project plan and the commands needed to "
    "reproduce the study.")

# ---------------------------------------------------------------- 7 Threats to validity
THREATS = [
    ("Construct validity. ",
     "ApacheJIT labels come from SZZ-style tracing of issue-fixing commits and contain noise. "
     "apache/hadoop has no positive labels in ApacheJIT and was excluded. Dependency features "
     "approximate an impact set by name-based references, not a full call graph."),
    ("Internal validity. ",
     "Mutation runs use commit-local test selection (changed tests and name-matched tests) and a "
     "per-commit time budget; a different selection could change the features. Historical snapshots "
     "contain flaky or environment-dependent tests; such test classes are excluded before PIT runs."),
    ("External validity. ",
     "Mutation evidence was mined for one project (ZooKeeper after its December 2018 Maven "
     "migration). That population holds only 10 bug-inducing commits, and successful PIT runs are "
     "biased towards small clean changes, so RQ1/RQ2 findings on the mutation sample are exploratory "
     "and cannot support a general claim either way. The Java-to-Python transfer was not run."),
    ("Conclusion validity. ",
     "We use repeated stratified cross-validation, paired Wilcoxon tests and Cliff's delta, and report "
     "non-significant or inconclusive results explicitly."),
]
