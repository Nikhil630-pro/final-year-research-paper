"""Sections 6-8, references and appendices."""
from __future__ import annotations

import pandas as pd
from docx.shared import Inches, Pt

import paper_text as T

FEATURES = [
    ("Change", "la, ld", "Lines added / deleted"),
    ("Change", "nf, nd, ns", "Files, directories, subsystems touched"),
    ("Change", "ent", "Entropy of the change across files"),
    ("Change", "ndev, age, nuc", "Prior developers, mean age of files, unique prior changes"),
    ("Change", "aexp, arexp, asexp", "Developer experience: overall, recent, subsystem"),
    ("Dependency", "dep_java_files, dep_test_files", "Changed production / test Java files"),
    ("Dependency", "dep_test_ratio", "Share of changed Java files that are tests"),
    ("Dependency", "dep_fanin_sum, dep_fanin_max", "Files referencing changed classes (sum / max)"),
    ("Dependency", "dep_packages", "Distinct packages touched"),
    ("Mutation", "mut_on_change", "Mutants on added/modified lines"),
    ("Mutation", "mut_on_change_killed / _survived / _nocov", "Killed / covered-but-survived / uncovered"),
    ("Mutation", "mut_score_change, mut_cov_change", "Kill ratio and coverage ratio on changed lines"),
    ("Mutation", "mut_near_change, mut_score_near", "Mutants within +/-5 lines and their kill ratio"),
    ("Mutation", "mut_score_class", "Kill ratio over the whole changed classes"),
    ("Mutation", "mut_has_evidence", "1 if any mutant lies on or near the change"),
]


def write_back(doc, h, n, t, verdict, refs):
    doc.add_heading("6  Discussion", level=1)
    doc.add_heading("6.1  Interpretation of findings", level=2)
    h.para(doc, "Change metrics already rank risky commits well, so the bar for an extra signal is high. "
           "Mutation evidence is local by construction: it describes how strongly the existing tests "
           "constrain the lines that changed. The pipeline shows that this evidence is often missing: "
           "many changes have no name-matched tests, and large changes, which are disproportionately "
           "bug-inducing, exceed a practical time budget. A missing value is informative because it "
           "correlates with size, but that information is already present in the change metrics.",
           "Why is mutation evidence hard to use as a risk signal? ")
    h.para(doc, "The largest reliability problem observed is a shift in the bug rate over time, not a lack "
           "of features. A calibrator fitted on recent data (Platt or isotonic) fixes most of it cheaply, "
           "whereas temperature scaling cannot, because it only stretches scores around 0.5.",
           "Calibration is a time-drift problem. ")
    doc.add_heading("6.2  Practical implications", level=2)
    h.numbered(doc, [
        "Teams that publish risk probabilities should recalibrate periodically on recently labelled "
        "commits; this is cheap and matters more than adding features.",
        "Report AUC and calibration separately: calibration never changed AUC in our experiments.",
        "Use mutation analysis as an on-demand check for changes already flagged by a cheap model "
        "(as demonstrated in the RiskLens web prototype), not as a default feature for every commit.",
    ], "List Bullet")
    doc.add_heading("6.3  Domain and Sustainable Development Goal (SDG) alignment", level=2)
    h.para(doc, "This work sits in Empirical Software Engineering and Applied Machine Learning "
           "(specifically Just-in-Time defect prediction, mutation testing and probability calibration). "
           "It aligns primarily with UN SDG 9 (Industry, Innovation and Infrastructure: Targets 9.1 and "
           "9.5) by strengthening the reliability and resilience of critical software infrastructure "
           "such as distributed Apache systems before defects reach production. It also supports UN "
           "SDG 12 (Responsible Consumption and Production) by quantifying CI compute cost to avoid "
           "wasteful heavyweight runs on every commit, and UN SDG 8 (Decent Work and Economic Growth) "
           "by helping developers focus code-review effort on genuinely high-risk changes.")
    doc.add_heading("6.4  Is mutation evidence worth its cost?", level=2)
    h.para(doc, "With a median of tens of seconds to minutes per commit on a single small project, and "
           "frequent time-outs on large changes, mutation evidence costs orders of magnitude more than "
           "change metrics. This study could not show an accuracy or calibration gain on the available "
           "sample, so the cost is not yet justified for routine use.")

    doc.add_heading("7  Threats to Validity", level=1)
    for lead, body in T.THREATS:
        h.para(doc, body, lead)

    doc.add_heading("8  Conclusion and Future Work", level=1)
    doc.add_heading("8.1  Conclusion", level=2)
    h.para(doc, f"On {n['n_total']:,} ApacheJIT commits, change metrics give useful ranking (AUC up to "
           f"{n['rf_none_auc']:.3f}) but miscalibrated probabilities (ECE {n['rf_none_ece']:.3f}); "
           f"post-hoc calibration on recent data reduces ECE to about {n['rf_platt_ece']:.2f}. For "
           f"mutation evidence, {verdict[0].lower() + verdict[1:]} Mutation evidence was hardest to "
           "obtain for large, bug-inducing changes, and costs far more than change metrics.")
    h.para(doc, "Answers to the research questions:")
    h.numbered(doc, [
        ("RQ0: ", f"Change-metric models rank well (AUC {n['rf_none_auc']:.3f}) but are miscalibrated "
         f"(ECE {n['rf_none_ece']:.3f}); Platt or isotonic calibration on recent data reduces ECE."),
        ("RQ1: ", "Open - too few bug-inducing commits with mutation results for a reliable test."),
        ("RQ2: ", "Open on the mutation sample; on the full data, recalibration was the effective remedy."),
        ("RQ3: ", f"Median {n.get('median_total_s', float('nan')):.0f} s per successful commit, with "
         "frequent time-outs and a strong bias against large, bug-inducing changes."),
        ("Deployment: ", "Packaged the calibrated baseline and on-demand PIT check into RiskLens, a "
         "multi-tenant web prototype that scores uploaded Git repositories in seconds."),
    ], "List Bullet")
    doc.add_heading("8.2  Future work", level=2)
    h.numbered(doc, [
        "Mine the remaining ZooKeeper commits and more projects, using containerised historical builds.",
        "Use coverage-based instead of name-based test selection, so that more changes receive mutants.",
        "Treat 'no mutation evidence' explicitly as a missing-value indicator in the model.",
        "Test transfer of a Java-trained model to Python using mutmut or Cosmic Ray.",
    ], "List Bullet")

    doc.add_heading("References", level=1)
    for i, r in enumerate(refs, 1):
        p = doc.add_paragraph(f"[{i}] {r}")
        p.paragraph_format.left_indent = Inches(0.3)
        p.paragraph_format.first_line_indent = Inches(-0.3)
        for run in p.runs:
            run.font.size = Pt(9)

    write_appendices(doc, h, n, t)


def write_appendices(doc, h, n, t):
    h.page_break(doc)
    doc.add_heading("Appendix A  Feature definitions", level=1)
    h.table(doc, pd.DataFrame(FEATURES, columns=["Group", "Feature(s)", "Meaning"]),
            "Table A1. All features used in the study.")

    doc.add_heading("Appendix B  Project plan and status", level=1)
    cv_done = "t5_mutation_tests" in t
    plan = pd.DataFrame([
        ("1-2", "Literature review; feasibility (PIT on first commits, baseline)",
         f"Done: Section 2; PIT run on {n['n_prod']} commits (Table 5); baseline (Table 3)"),
        ("3-5", "Feature extraction and baseline models",
         "Done: change, dependency and mutation extractors; LR + RF baselines (Tables 3-4)"),
        ("6-8", "Mutation features and experiments",
         f"Pipeline done; {n['n_ok']} commits with mutation features, {n['n_ok_buggy']} bug-inducing. "
         + ("With/without comparison run (Tables 7-8)." if cv_done else
            "With/without comparison needs more bug-inducing runs (open).")),
        ("9-10", "Calibration and cost analysis",
         "Done on full data (Table 4, reliability figure); cost and selection bias "
         + ("(Tables 9-11)" if cv_done else "(Tables 7-10)")),
        ("11-12", "Report writing, web app and presentation",
         "Paper, single practical slide deck, How-to-Run guide and RiskLens web prototype delivered"),
        ("Stretch", "Java-to-Python transfer", "Not attempted (Section 7)"),
    ], columns=["Weeks", "Activity", "Status / artefact"])
    h.table(doc, plan, "Table B1. Plan versus delivered artefacts.")

    doc.add_heading("Appendix C  Reproducing the study", level=1)
    h.para(doc, "All code, data and results are in the mutation-jit-risk folder. Prerequisites: Python "
           "3.11+, Git, JDK 8 and Maven 3.9. From that folder run, in order:")
    h.numbered(doc, [
        "pip install -r requirements.txt",
        "python -m pytest -q tests",
        "python scripts/s01_dataset_overview.py  (dataset profile)",
        "python scripts/s02_baseline_full.py  (RQ0 baselines and calibration)",
        "python scripts/s03_mine_mutation.py  (mutation mining; slow, resumable)",
        "python scripts/s04_mutation_experiment.py  (RQ1, RQ2)",
        "python scripts/s05_cost_analysis.py  (RQ3)",
        "python scripts/s06_build_paper.py,  s07_build_slides.py  and  s08_build_guide.py",
        "python webapp/app.py  (or ./start_webapp.ps1) to launch RiskLens at http://127.0.0.1:5000",
    ])
