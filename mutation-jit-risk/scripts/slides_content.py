"""Slide-by-slide content of the presentation, written for a non-specialist audience.

All numbers are read from the result tables (same source as the paper).
"""
from __future__ import annotations

from pptx import Presentation
from pptx.util import Inches, Pt

from mjit import config as C
import paper_meta as M
import slide_helpers as S
from s06_build_paper import load, numbers, rq1_summary

OUT = C.ROOT / "paper" / "Mutation_Evidence_JIT_Risk_Slides.pptx"
FOOT = "Mutation evidence for change-level regression risk  |  " + M.AUTHOR


def title_slide(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.shapes.add_shape(1, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = S.NAVY
    bg.line.fill.background()
    tb = s.shapes.add_textbox(Inches(0.6), Inches(1.6), Inches(8.8), Inches(2.6))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = "Does Mutation Evidence Improve the Accuracy and Reliability of Change-Level Regression Risk Prediction?"
    r.font.size, r.font.bold, r.font.color.rgb = Pt(30), True, S.WHITE
    p = tf.add_paragraph()
    r = p.add_run()
    r.text = "\nAn empirical study - Final Year Research Project"
    r.font.size, r.font.color.rgb = Pt(18), S.LIGHT
    tb = s.shapes.add_textbox(Inches(0.6), Inches(5.2), Inches(8.8), Inches(1.4))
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
        "The problem in one minute", "Key ideas: risk prediction, calibration, mutation testing",
        "Research questions", "How the study works (pipeline)", "Results: RQ0 - RQ3",
        "What it means, limitations, future work", "How to run the project",
    ], 20, FOOT)

    S.bullets(prs, "The problem", [
        "Software teams merge many code changes (commits) every day.",
        "Any change can break something that used to work - a regression.",
        "There is not enough time to review and test every change equally carefully.",
        "A risk model gives each change a score: how likely is it to introduce a bug?",
        "That score is only useful if it is ACCURATE and if the probability can be TRUSTED.",
    ], 19, FOOT, note="Like a weather forecast for code: we want to know which changes are "
       "likely to cause trouble, and '70% chance' should really mean 7 out of 10.")

    S.bullets(prs, "Key idea 1 - Risk prediction (JIT defect prediction)", [
        ("What: ", "predict at commit time whether a change will later turn out to be bug-inducing."),
        ("Input: ", "simple facts about the change - lines added/deleted, files touched, "
         "how experienced the author is, how often the files changed before."),
        ("Output: ", "a probability between 0 and 1 for each commit."),
        ("Accuracy (AUC): ", "do risky changes get higher scores than safe ones? 0.5 = guessing, 1.0 = perfect."),
    ], 18, FOOT, note="The model learns from thousands of past commits whose outcome we "
       "already know, then scores new commits.")

    S.bullets(prs, "Key idea 2 - Calibration (can we trust the number?)", [
        "A model is calibrated when its probabilities match reality.",
        "Among all changes it scores at 30%, about 30% should really be buggy.",
        ("ECE (Expected Calibration Error): ", "the average gap between predicted and real rates. "
         "0 = perfect; 0.15 = off by about 15 percentage points."),
        "A model can rank well (high AUC) and still give misleading probabilities.",
        ("Fix: ", "post-hoc calibration - re-scale the scores using recent data "
         "(Platt scaling, isotonic regression, temperature scaling)."),
    ], 17, FOOT)

    S.bullets(prs, "Key idea 3 - Mutation testing", [
        "Make many small deliberate bugs in the code (mutants), e.g. change >= into >.",
        "Run the existing tests. If a test fails, the mutant is KILLED (good).",
        "If all tests still pass, the mutant SURVIVED: that code is weakly tested.",
        "Our idea: look only at mutants on the lines a commit changed.",
        "Hypothesis: if a change's own lines are weakly tested, the change is riskier.",
    ], 18, FOOT, note="Mutation testing checks the tests themselves - like a fire drill that "
       "tells you whether the alarm really goes off.")

    S.bullets(prs, "Research questions", [
        ("RQ0 Baseline: ", "How accurate and how trustworthy are standard risk models?"),
        ("RQ1 Accuracy: ", "Does adding mutation evidence rank risky changes better?"),
        ("RQ2 Reliability: ", "Does mutation evidence make the probabilities more trustworthy?"),
        ("RQ3 Cost: ", "How much computing time does mutation evidence cost, and is it worth it?"),
    ], 20, FOOT)

    S.flow(prs, "How the study works", [
        ("Data", f"ApacheJIT: {n['n_total']:,} labelled commits from Apache Java projects"),
        ("Change features", "12 metrics per commit (size, history, experience)"),
        ("Mutation features", "Build the commit, run PIT, keep mutants on changed lines"),
        ("Models", "Logistic regression and random forest"),
        ("Calibrate", "Platt, temperature, isotonic on recent data"),
        ("Evaluate", "Accuracy, calibration, statistics, cost"),
    ], FOOT, note=f"Fair test: models learn from commits up to {C.TRAIN_END_YEAR}, calibrate on "
       f"{C.CALIB_YEAR}, and are tested on {C.TEST_START_YEAR}-2019 - they never see the future.")

    S.bullets(prs, "RQ0 - Standard risk models: good ranking, misleading probabilities", [
        ("Ranking: ", f"AUC {n['rf_none_auc']:.3f} (random forest) - risky changes are ranked well."),
        ("Trust: ", f"ECE {n['rf_none_ece']:.3f} - the model predicts {n['mean_p_rf']:.0%} risk on "
         f"average, but only {n['base_rate_test']:.0%} of changes are really buggy."),
        ("Why: ", "bugs became rarer over the years, so a model trained on older data over-estimates risk."),
        ("Fix: ", f"Platt scaling cuts ECE to {n['rf_platt_ece']:.3f} with the same AUC. "
         f"Temperature scaling barely helps ({n['rf_temperature_ece']:.3f})."),
    ], 17, FOOT, note="The model is good at saying WHICH change is riskier, but its percentages "
       "are too high. Re-scaling on recent data fixes most of that cheaply.")

    S.picture(prs, "RQ0 - Reliability diagram", C.FIGURES / "f1_reliability_baseline_full.png",
              "The dashed diagonal is a perfectly trustworthy model.\n\nEach dot groups changes "
              "with similar predicted risk (x-axis) and shows how many were really buggy (y-axis).\n\n"
              "Dots BELOW the line = the model over-estimates risk.\n\nAfter Platt/isotonic "
              "calibration the dots move closer to the line.", FOOT)

    S.bullets(prs, "Mutation experiment - what happened in practice", [
        ("Sample: ", f"{n['n_population']} ZooKeeper commits (all since its Maven build, Dec 2018); "
         f"{n['n_population_buggy']} of them bug-inducing."),
        ("Processed: ", f"{n['n_mined']} commits; {n['n_prod']} changed real Java code."),
        ("Mutation results: ", f"{n['n_ok']} commits, of which {n['n_ok_buggy']} bug-inducing."),
        ("Hurdles solved: ", "old snapshots must build, some tests already fail, some tests run for minutes."),
    ], 18, FOOT)

    S.bullets(prs, "RQ1 / RQ2 - Does mutation evidence help?", [
        verdict,
        "Bug-inducing changes are large and trigger many slow tests, so most ran past the time limit.",
        "A fair with/without comparison needs several bug-inducing commits WITH mutation results.",
        "The pipeline runs this comparison automatically once enough data exists.",
    ], 17, FOOT, note="We could not prove that mutation evidence helps or hurts - and we report "
       "that honestly instead of claiming a result the data cannot support.")

    if "median_total_s" in n:
        S.bullets(prs, "RQ3 - What does mutation evidence cost?", [
            ("Per commit: ", f"median {n['median_total_s']:.0f} s (build {n['median_build_s']:.0f} s + "
             f"mutation testing {n['median_pit_s']:.0f} s), versus almost 0 s for change metrics."),
            ("Coverage: ", f"only {int(n['with_evidence'])} of {n['n_prod']} code changes got any mutant "
             "on or near the changed lines."),
            ("Bias: ", "evidence is hardest to get for exactly the riskiest (large, buggy) changes."),
            ("Total: ", f"{n['total_hours']:.1f} machine-hours for the sample."),
        ], 17, FOOT, note="Mutation evidence is thousands of times more expensive than simple "
           "change facts - worth it only as an on-demand check, not for every commit.")
        S.picture(prs, "RQ3 - Cost per commit", C.FIGURES / "f3_cost.png",
                  "Each bar is one commit, sorted from cheapest to most expensive.\n\nGrey = time to "
                  "build the project.\nRed = mutation testing (PIT).\nBlue = dependency features.\n\n"
                  "The right-hand bars show how quickly the cost grows for large changes.", FOOT)

    S.bullets(prs, "Conclusions", [
        "Standard change metrics already rank risky changes well (AUC about 0.83).",
        "Their probabilities are not trustworthy as-is; recalibrating on recent data fixes most of it.",
        "Temperature scaling is not enough when the bug rate drifts over time.",
        "Mutation evidence is costly and often unavailable for the riskiest changes.",
        verdict,
    ], 17, FOOT)

    S.bullets(prs, "Limitations and future work", [
        ("One project: ", "mutation data comes from ZooKeeper only, with few bug-inducing commits."),
        ("Labels: ", "bug labels are derived automatically and contain noise."),
        ("Test choice: ", "tests are selected by name; coverage-based selection could find more mutants."),
        ("Next: ", "more projects with containerised builds; Java-to-Python transfer."),
    ], 18, FOOT)

    S.bullets(prs, "How to run the project (summary)", [
        ("1. ", "Get the code: github.com/Nikhil630-pro/final-year-research-paper"),
        ("2. ", "Install: Python 3.11+, then  pip install -r requirements.txt"),
        ("3. ", "Check: python -m pytest -q tests   (11 tests should pass)"),
        ("4. ", "Results: run scripts s01, s02, s04, s05 (minutes)"),
        ("5. ", "Paper + slides: run s06 and s07"),
        ("6. ", "Mutation mining (hours): GitHub Actions -> 'Mine mutation evidence'"),
    ], 17, FOOT, note="Full step-by-step instructions are in the separate 'How to Run' guide.")

    S.bullets(prs, "Thank you - Questions?", [
        "Code, data, paper and slides: github.com/Nikhil630-pro/final-year-research-paper",
        "Key references: Shahini et al. (MSR 2025) on JIT calibration; Bowes et al. (ISSTA 2016) "
        "on mutation-aware fault prediction; Keshavarz & Nagappan (MSR 2022) ApacheJIT.",
    ], 18, FOOT)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT)
    return OUT
