"""Weeks 11-12: presentation deck (.pptx) built from the same result tables as the paper."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from pptx import Presentation  # noqa: E402
from pptx.util import Inches, Pt  # noqa: E402

from mjit import config as C  # noqa: E402
from s06_build_paper import load, numbers, rq1_summary  # noqa: E402
import paper_text as T  # noqa: E402

OUT = C.ROOT / "paper" / "Mutation_Evidence_JIT_Risk_Slides.pptx"


def bullets(prs, title, items, size=20):
    s = prs.slides.add_slide(prs.slide_layouts[1])
    s.shapes.title.text = title
    tf = s.placeholders[1].text_frame
    tf.clear()
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = it
        p.font.size = Pt(size)
    return s


def picture(prs, title, img: Path, note: str = ""):
    s = prs.slides.add_slide(prs.slide_layouts[5])
    s.shapes.title.text = title
    if img.exists():
        s.shapes.add_picture(str(img), Inches(2.2), Inches(1.5), height=Inches(5.0))
    if note:
        tb = s.shapes.add_textbox(Inches(0.5), Inches(6.6), Inches(9), Inches(0.6))
        tb.text_frame.text = note
        tb.text_frame.paragraphs[0].font.size = Pt(14)


def build() -> Path:
    t = load()
    n = numbers(t)
    verdict, detail = rq1_summary(t)
    prs = Presentation()
    s = prs.slides.add_slide(prs.slide_layouts[0])
    s.shapes.title.text = "Does Mutation Evidence Improve Change-Level Regression Risk Prediction?"
    s.placeholders[1].text = "Final Year Research Project - accuracy, calibration and cost"

    bullets(prs, "Problem", [
        "Teams cannot review or test every change equally; JIT models rank commits by risk",
        "Risk scores must be accurate AND trustworthy as probabilities",
        "Shahini et al. (MSR 2025): all JIT models tested were miscalibrated (ECE 2-35%)",
        "Bowes et al. (ISSTA 2016): mutation metrics helped class-level fault prediction",
        "Open question: does change-local mutation evidence help, and is it worth the cost?",
    ])
    bullets(prs, "Research questions", [a + b for a, b in T.RQS], 18)
    bullets(prs, "Method", [
        f"ApacheJIT: {n['n_total']:,} commits, {n['n_projects']} Apache Java projects (hadoop excluded: 0 positives)",
        f"Time split: train <= {C.TRAIN_END_YEAR}, calibrate {C.CALIB_YEAR}, test {C.TEST_START_YEAR}-2019",
        "Features: 12 change metrics + 6 dependency (fan-in impact set) + 10 mutation features",
        "Mutation: build commit, PIT 1.15.8 on changed classes, map mutants to changed lines",
        "Models: logistic regression, random forest; Platt / temperature / isotonic calibration",
        "Stats: 20x5-fold CV, Wilcoxon signed-rank, Cliff's delta",
    ], 18)
    bullets(prs, "RQ0: Baselines on full ApacheJIT", [
        f"Random forest AUC {n['rf_none_auc']:.3f}, PR-AUC {n['rf_none_pr_auc']:.3f}",
        f"But ECE {n['rf_none_ece']:.3f}: mean predicted risk {n['mean_p_rf']:.3f} vs observed {n['base_rate_test']:.3f}",
        f"Platt scaling: ECE {n['rf_none_ece']:.3f} -> {n['rf_platt_ece']:.3f}, AUC unchanged",
        f"Temperature scaling barely helps (ECE {n['rf_temperature_ece']:.3f}): it cannot fix base-rate drift",
    ])
    picture(prs, "Reliability: change-metric baselines", C.FIGURES / "f1_reliability_baseline_full.png")
    bullets(prs, "Feasibility & mutation sample", [
        f"ZooKeeper commits since Maven migration (2018-12-20): {n['n_mined']}",
        f"Changed production Java: {n['n_prod']}; PIT succeeded: {n['n_ok']} ({n['n_ok_buggy']} bug-inducing)",
        "Practical hurdles: historical builds, flaky/env-dependent tests, per-commit time budget",
    ])
    bullets(prs, "RQ1 / RQ2: with vs without mutation features", [verdict] + detail.split("; "), 16)
    picture(prs, "Reliability on the mutation sample", C.FIGURES / "f2_reliability_mutation_sample.png")
    if "median_total_s" in n:
        bullets(prs, "RQ3: Cost", [
            f"Median {n['median_total_s']:.0f} s per commit (build {n['median_build_s']:.0f} s + PIT {n['median_pit_s']:.0f} s)",
            f"Dependency features {n['median_dep_s']:.1f} s; change metrics ~0 s",
            f"Only {int(n['with_evidence'])}/{n['n_prod']} production changes got mutants on/near changed lines",
            f"Total {n['total_hours']:.2f} machine-hours for the sample",
        ])
        picture(prs, "Cost breakdown", C.FIGURES / "f3_cost.png")
    bullets(prs, "Conclusions", [
        "Change metrics rank well; probabilities need recalibration on recent data",
        "Platt/isotonic fix most miscalibration; temperature scaling does not",
        verdict,
        "Mutation evidence is far more expensive; best used on demand for flagged changes",
    ], 18)
    bullets(prs, "Limitations & future work", [
        "One project with few positives for the mutation sample (exploratory)",
        "Name-based test selection; SZZ label noise",
        "Next: containerised builds for more projects, coverage-based test selection, Python transfer",
    ], 18)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT)
    return OUT


if __name__ == "__main__":
    print(build())
