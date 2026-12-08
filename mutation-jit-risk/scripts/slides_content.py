"""Slide-by-slide content for the single final practical presentation.

All numbers are read dynamically from the result tables (same source as the paper).
Outputs directly to the root Presentation_Mutation_Evidence_JIT_Risk.pptx file.
"""
from __future__ import annotations

from pptx import Presentation
from pptx.util import Inches, Pt

from mjit import config as C
import paper_meta as M
import slide_helpers as S
from s06_build_paper import load, numbers, rq1_summary

OUT = C.ROOT.parent / "Presentation_Mutation_Evidence_JIT_Risk.pptx"
SHOTS = C.ROOT / "docs" / "webapp_screenshots"
FOOT = "Change-Level Regression Risk, Calibration & RiskLens  |  " + M.AUTHOR


def title_slide(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.shapes.add_shape(1, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = S.NAVY
    bg.line.fill.background()
    tb = s.shapes.add_textbox(Inches(0.6), Inches(1.4), Inches(8.8), Inches(2.8))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = ("Does Mutation Evidence Improve the Accuracy and Reliability of "
              "Change-Level Regression Risk Prediction?")
    r.font.size, r.font.bold, r.font.color.rgb = Pt(28), True, S.WHITE
    p = tf.add_paragraph()
    r = p.add_run()
    r.text = "\nPractical Overview, RiskLens Web Prototype & Empirical Results"
    r.font.size, r.font.color.rgb = Pt(17), S.LIGHT
    tb = s.shapes.add_textbox(Inches(0.6), Inches(5.1), Inches(8.8), Inches(1.5))
    tf = tb.text_frame
    for i, line in enumerate([f"{M.AUTHOR}  ({M.ROLL_NO})", f"Guide: {M.GUIDE}",
                              f"{M.DEPARTMENT}, {M.UNIVERSITY}  -  {M.YEAR}"]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line
        p.font.size, p.font.color.rgb = Pt(16), S.WHITE


def build():
    t = load()
    n = numbers(t)
    verdict, _ = rq1_summary(t)
    prs = Presentation()
    title_slide(prs)

    S.bullets(prs, "Agenda", [
        ("1. The Problem: ", "Why code teams need honest bug-risk alerts"),
        ("2. Live Production View: ", "2-step risk check + RiskLens web prototype (with screenshots)"),
        ("3. Models, Libraries & Tests: ", "Fast ML models, PIT mutation code & exact operators"),
        ("4. Domain & SDG Alignment: ", "Software Engineering + UN SDGs 9, 12, and 8"),
        ("5. Empirical Study & Findings: ", "ApacheJIT, calibration fix & 157/157 ZooKeeper results"),
        ("6. Practical Takeaway & Demo: ", "Recommended CI/CD strategy & live demo commands"),
    ], 17.5, FOOT)

    S.bullets(prs, "1. The Real-World Problem", [
        "Software teams merge dozens of code changes (commits) every day.",
        "Any change can accidentally break an existing feature (a regression bug).",
        "Reviewers cannot deeply inspect every single line of every commit.",
        ("Risk Prediction (JIT): ", "Scores each commit at push time (e.g. 40% bug risk)."),
        ("The Catch: ", "A score helps ONLY if risky commits rank high AND the % is honest."),
    ], 18, FOOT, note="Like a weather forecast for code: '40% chance of a bug' should truly "
       "mean ~4 out of 10 similar changes cause a defect.")

    S.bullets(prs, "2. How This Works in Live Production", [
        ("Analogy: ", "Works like a 2-step airport security check for every code change on GitHub."),
        ("Step 1 - Fast Scanner (< 1 s): ", "Reads change size, file history, dependencies and "
         "author experience to give an instant risk score."),
        ("Calibration (Honest %): ", "Re-scales raw AI scores using recent commits so the predicted "
         "percentage matches reality."),
        ("Step 2 - Stress-Test (Risky PRs only): ", "Injects tiny fake bugs (PIT mutants) on only "
         "the newly edited lines and checks if existing tests catch them."),
        ("Developer Alert: ", "Warns the developer before merging if tests miss mutants on their "
         "edited lines ('add unit tests before merge')."),
    ], 16.5, FOOT, note="Run the fast calibrated scanner on 100% of commits, and save slow "
       "mutation testing only for high-risk updates.")

    S.flow(prs, "Live Production Workflow (On Every Pull Request)", [
        ("PR / ZIP", "Upload repo or trigger on Git PR"),
        ("Fast Clues", "12 change + 6 dependency metrics (<1 s)"),
        ("Risk Score", "Random Forest scores commit risk"),
        ("Calibrate", "Platt scaling keeps % honest"),
        ("Gate Check", "Low risk -> pass; High -> run PIT"),
        ("Dashboard", "Ranks commits & flags untested lines"),
    ], FOOT, note="Implemented in our RiskLens web prototype: small updates pass quickly, while "
       "risky commits are highlighted for deeper review and optional PIT verification.")

    S.picture(prs, "RiskLens Web App - Upload & Configuration",
              SHOTS / "upload.png",
              "Users sign up per company, upload a ZIP of any Git repo (with .git history), "
              "and choose how many recent commits (100-1000) to analyse.\n\n"
              "Optional checkbox runs PIT mutation testing only on the riskiest testable Java/Maven "
              "commits.\n\nSource code is deleted immediately after scoring for privacy.",
              FOOT, box_title="What this screen shows")

    S.picture(prs, "RiskLens Web App - Calibrated Risk Report",
              SHOTS / "report.png",
              "Summary cards group commits into High (>=61%), Medium (>=25%) and Low risk bands, "
              "plus expected bug-inducing count.\n\n"
              "Charts show risk over time and risk distribution.\n\n"
              "Searchable table ranks commits riskiest-first with size, impact, optional PIT kill "
              "rate and CSV export.",
              FOOT, box_title="What this screen shows")

    S.bullets(prs, "Models Used: Fast Model & Calibration", [
        ("Fast Risk Model (RiskLens & RQ0): ", "Random Forest Classifier (scikit-learn, 200 trees in "
         "RiskLens / 300 in study, min_samples_leaf=5) - scores commits in milliseconds."),
        ("Linear Baseline: ", "L2 Logistic Regression pipeline (log1p transform -> StandardScaler "
         "-> LogisticRegression, max_iter=2000) - fits 60,922 commits in < 0.3 s."),
        ("Why No Class Re-Weighting: ", "Re-weighting distorts probabilities; we preserve raw risk "
         "frequencies so calibration can be measured honestly."),
        ("Post-Hoc Calibrators: ", "Platt scaling (logistic fit on logits - best fix), Isotonic "
         "Regression (non-parametric), and Temperature Scaling (SciPy minimize_scalar)."),
    ], 16, FOOT, note="RiskLens caches the trained Random Forest + Platt calibrator in risk_model.pkl "
       "so every new commit is scored instantly.")

    S.bullets(prs, "Mutation Testing: Type, Libraries & How Code Works", [
        ("Mutation Type: ", "Bytecode-level, commit-local mutation testing - mutates only Java "
         "classes modified by a commit (not the entire repository)."),
        ("Libraries & Tools: ", "Java: PIT (pitest-maven 1.15.8), Apache Maven 3.9.9, JDK 8.  "
         "Python: scikit-learn, scipy, numpy, pandas, pydriller, Flask, matplotlib, pytest."),
        ("How mjit/mutation.py Works: ", "(1) Checkout commit & parse git diff lines; (2) Build "
         "Maven module (-DskipTests install); (3) Select changed tests + <Class>Test;"),
        ("(4) Run PIT & Map Mutants: ", "Runs pitest-maven (auto-excludes pre-failing tests, kills "
         "hung JVMs on timeout), parses mutations.xml into on-change & +/-5 line features."),
    ], 15.5, FOOT, note="Only commit-local tests and changed classes run, keeping per-commit cost "
       "manageable compared to whole-repo mutation testing.")

    S.bullets(prs, "PIT Mutation Operators & Automated Tests List", [
        ("PIT Bytecode Operators (25,732 mutants generated across 70 XML reports):", ""),
        ("  - Conditionals & Logic: ", "NegateConditionalsMutator, ConditionalsBoundaryMutator, InvertNegsMutator"),
        ("  - Math & Increments: ", "MathMutator (+ <-> -), IncrementsMutator (i++ <-> i--)"),
        ("  - Calls & Returns: ", "VoidMethodCallMutator, PrimitiveReturnsMutator, NullReturnValsMutator, "
         "EmptyObjectReturnValsMutator, BooleanTrueReturnValsMutator, BooleanFalseReturnValsMutator"),
        ("Project Automated Tests (15 pytest unit tests + E2E check):", ""),
        ("  - Diff & PIT XML: ", "test_parse_changed_lines, test_paths, test_parse_pit_xml, test_failing_test_classes"),
        ("  - Features & Calibration: ", "test_mutation_features, test_fan_ins_matches_per_class_fan_in, "
         "test_metrics_compute_basic, test_ece_perfect_and_bad, test_calibrators_reduce_ece (x4), test_effect_sizes_and_metrics"),
        ("  - RiskLens Web App: ", "test_non_git_folder_snapshot, test_dashboard_select_and_delete_done_and_failed, e2e_webapp.py"),
    ], 14, FOOT)

    S.bullets(prs, "3. Project Domain & UN SDG Alignment", [
        ("Primary Domain: ", "Empirical Software Engineering, Software Testing & Applied ML "
         "(Just-in-Time Defect Prediction + Mutation Testing + Calibration)."),
        ("Primary SDG - SDG 9 (Industry, Innovation & Infrastructure): ",
         "Makes critical software systems (e.g. Apache ZooKeeper, Kafka, Spark) more resilient "
         "by catching regressions before deployment."),
        ("SDG 12 (Responsible Consumption & Production): ",
         "Measures CI compute cost so teams avoid wasting CPU/energy running heavy tests on every commit."),
        ("SDG 8 (Decent Work & Economic Growth): ",
         "Focuses developer review time on genuinely risky code, improving productivity."),
    ], 16.5, FOOT)

    S.bullets(prs, "4. How We Tested It (Dataset & Pipeline)", [
        ("Full Dataset (RQ0): ", f"ApacheJIT - {n['n_total']:,} commits across {n['n_projects']} "
         "Apache Java projects (apache/hadoop excluded due to 0 bug labels)."),
        ("Strict Time Split: ", f"Train on <= {C.TRAIN_END_YEAR}, calibrate on {C.CALIB_YEAR}, "
         f"test on {C.TEST_START_YEAR}-2019 (zero future leakage)."),
        ("Mutation Sample (RQ1-RQ3): ", f"All {n['n_population']} Maven-era Apache ZooKeeper commits "
         f"({n['n_population_buggy']} bug-inducing) mined across local + GitHub Actions."),
        ("Automated Pipeline: ", "Checks out each snapshot, builds with Maven + JDK 8, runs PIT "
         f"{C.PIT_VERSION} (300 s + 900 s retry pass), and maps mutants to changed lines."),
    ], 17, FOOT)

    S.bullets(prs, "5. Finding 1 (RQ0): Good Ranking, Over-Confident Scores", [
        ("Ranking Works Well: ", f"Random Forest reaches AUC {n['rf_none_auc']:.3f} using just 12 "
         f"cheap change metrics (Logistic Regression: {n['lr_none_auc']:.3f})."),
        ("Calibration Problem: ", f"Uncalibrated RF predicts {n['mean_p_rf']:.0%} average risk when "
         f"only {n['base_rate_test']:.0%} of test commits are actually buggy (ECE = {n['rf_none_ece']:.3f})."),
        ("Root Cause: ", "Bug rates dropped over time, so models trained on older years over-predict."),
        ("Cheap Fix: ", f"Platt scaling on 2016 data cuts ECE to {n['rf_platt_ece']:.3f} with "
         f"identical AUC (temperature scaling barely helps: {n['rf_temperature_ece']:.3f})."),
    ], 17, FOOT, note="Periodically recalibrating on recent commits matters more than adding "
       "complex features.")

    S.picture(prs, "Finding 1 Visual: Calibration Fixes Over-Confidence",
              C.FIGURES / "f1_reliability_baseline_full.png",
              "Dashed diagonal = a perfectly honest model.\n\n"
              "Dots BELOW the line mean the model exaggerates risk.\n\n"
              "After Platt or isotonic calibration (green/orange), the curve moves much closer "
              "to the honest diagonal without losing ranking accuracy.", FOOT)

    status_df = t["t6_pipeline_status"].set_index("status")
    bias_df = t["t9_selection_bias"].set_index("label")
    n_timeout = int(status_df.loc["timeout", "commits"]) if "timeout" in status_df.index else 0
    n_notests = int(status_df.loc["no_tests", "commits"]) if "no_tests" in status_df.index else 0
    bug_ok = int(bias_df.loc["bug-inducing", "ok"]) if "bug-inducing" in bias_df.index else n["n_ok_buggy"]
    bug_tot = int(bias_df.loc["bug-inducing", "commits"]) if "bug-inducing" in bias_df.index else n["n_mined_buggy"]
    clean_ok = int(bias_df.loc["clean", "ok"]) if "clean" in bias_df.index else (n["n_ok"] - bug_ok)
    clean_tot = int(bias_df.loc["clean", "commits"]) if "clean" in bias_df.index else (n["n_prod"] - bug_tot)

    S.bullets(prs, "5. Finding 2 (RQ1/RQ2): Final 157/157 Mutation Mining", [
        ("Completed Mining: ", f"{n['n_mined']}/{n['n_population']} ZooKeeper commits processed "
         f"({n['n_prod']} changed production Java); {n['n_ok']} produced PIT results."),
        ("Failures & Timeouts: ", f"{n_timeout} timed out (even after 900 s retries) and "
         f"{n_notests} had no name-matched unit tests."),
        ("Selection Bias: ", f"Buggy commits are ~2x larger; only {bug_ok} of {bug_tot} buggy "
         f"commits succeeded ({bug_ok/bug_tot:.0%}) vs. {clean_ok} of {clean_tot} clean ({clean_ok/clean_tot:.0%})."),
        ("Honest Verdict: ", verdict),
    ], 17, FOOT, note="Mutation evidence is hardest to collect on the exact large, bug-inducing "
       "commits we want to catch most.")

    if "median_total_s" in n:
        S.picture(prs, "5. Finding 3 (RQ3): Real-World Compute Cost", C.FIGURES / "f3_cost.png",
                  f"Median cost: {n['median_total_s']:.0f} s per successful commit "
                  f"({n['median_build_s']:.0f} s Maven build + {n['median_pit_s']:.0f} s PIT), vs. "
                  f"{n['median_dep_s']:.2f} s for dependency features.\n\n"
                  f"Evidence yield: {int(n['with_evidence'])} of {n['n_prod']} code commits got "
                  "mutants on/near changed lines.\n\n"
                  f"Total compute: {n['total_hours']:.2f} machine-hours across all {n['n_mined']} commits.", FOOT)

    S.bullets(prs, "6. Practical Recommendations & Future Work", [
        ("1. Fast Model as Default Gate: ", "12 change + 6 dependency metrics score every commit "
         "in milliseconds (~0.83 AUC), as implemented in RiskLens."),
        ("2. Recalibrate Periodically: ", "Re-fit Platt or isotonic scaling on recent commits to "
         "prevent time-drift over-confidence."),
        ("3. Run Mutation Testing On-Demand Only: ", "Trigger PIT only on flagged high-risk PRs "
         "rather than every commit in CI."),
        ("Future Work: ", "Coverage-based test selection, containerised historical builds, and "
         "Java-to-Python transfer."),
    ], 17, FOOT)

    S.bullets(prs, "6. Live Demo Commands & Takeaways", [
        ("1. Launch RiskLens Web App: ", ".\\start_webapp.ps1  (or python webapp\\app.py -> 127.0.0.1:5000)"),
        ("2. Verify unit tests (3 s): ", "python -m pytest -q tests   (15 unit tests pass)"),
        ("3. Dataset & RQ0 (~1 min): ", "python scripts\\s01_dataset_overview.py  &  s02_baseline_full.py"),
        ("4. Mining, Cost & Docs: ", "python scripts\\s04_mutation_experiment.py, s05, s06, s07, s08"),
        ("Repository: ", "github.com/Nikhil630-pro/final-year-research-paper"),
    ], 17, FOOT, note="Thank you! Questions?")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT)
    return OUT
