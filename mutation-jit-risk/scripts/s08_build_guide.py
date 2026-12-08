"""Build the step-by-step 'How to Use & How to Run' guide (.docx) with RiskLens screenshots."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from docx import Document  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.shared import Inches, Pt, RGBColor  # noqa: E402

from mjit import config as C  # noqa: E402

OUT = C.ROOT / "paper" / "How_To_Run_Guide.docx"
SHOTS = C.ROOT / "docs" / "webapp_screenshots"
REPO = "https://github.com/Nikhil630-pro/final-year-research-paper"


def cmd(doc, text):
    """Indented code block (one command per line)."""
    for line in text.strip("\n").split("\n"):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Pt(18)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(line)
        r.font.name = "Consolas"
        r.font.size = Pt(10)
        r.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
    doc.add_paragraph()


def step(doc, title, lines, code=None, expect=None):
    doc.add_heading(title, level=2)
    for ln in lines:
        doc.add_paragraph(ln, style="List Bullet")
    if code:
        cmd(doc, code)
    if expect:
        p = doc.add_paragraph()
        p.add_run("You should see: ").bold = True
        p.add_run(expect)


def shot(doc, filename: str, caption: str, width: float = 5.6):
    p_img = SHOTS / filename
    if p_img.exists():
        doc.add_picture(str(p_img), width=Inches(width))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap = doc.add_paragraph(caption, style="Caption")
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER


def tbl(doc, rows, header):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Light Grid Accent 1"
    for i, h in enumerate(header):
        t.rows[0].cells[i].text = h
    for r in rows:
        cells = t.add_row().cells
        for i, v in enumerate(r):
            cells[i].text = v
    doc.add_paragraph()


def build() -> Path:
    doc = Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)
    h = doc.add_heading("How to Use & Run the Project - Step-by-Step Guide", level=0)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph("Does Mutation Evidence Improve the Accuracy and Reliability of "
                          "Change-Level Regression Risk Prediction? (Includes RiskLens Web App)")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.runs[0].italic = True

    doc.add_heading("1. What this project contains", level=1)
    tbl(doc, [
        ("Research_Paper_Mutation_Evidence_JIT_Risk.docx", "The final research paper (Word, with charts & screenshots)"),
        ("Presentation_Mutation_Evidence_JIT_Risk.pptx", "The single final practical presentation slides"),
        ("How_To_Run_Guide.docx", "This step-by-step usage & setup guide"),
        ("mutation-jit-risk/webapp/", "RiskLens web app (sign up, ZIP upload, risk dashboard, optional PIT)"),
        ("mutation-jit-risk/start_webapp.ps1", "One-click Windows launcher for RiskLens (opens 127.0.0.1:5000)"),
        ("mutation-jit-risk/mjit/", "Python library (data, git metrics, calibrated risk model, PIT mutation)"),
        ("mutation-jit-risk/scripts/", "Research pipeline scripts (s01 ... s08)"),
        ("mutation-jit-risk/data/", "ApacheJIT dataset and all 157 mined ZooKeeper commits"),
        ("mutation-jit-risk/results/", "Result tables (CSV) and figures (PNG)"),
        ("mutation-jit-risk/docs/webapp_screenshots/", "Captured screenshots of the RiskLens web app"),
        ("mutation-jit-risk/tests/", "Unit tests (13) and end-to-end webapp test (e2e_webapp.py)"),
        (".github/workflows/", "Cloud automation on GitHub Actions (mining and paper rebuild)"),
    ], ["File / folder", "What it is"])

    doc.add_heading("2. Part A - Using the RiskLens Web App (Live Production Demo)", level=1)
    doc.add_paragraph(
        "RiskLens turns the research model into a practical web tool. You upload a ZIP of any "
        "Git repository (including the hidden .git folder) and receive a calibrated bug-risk "
        "score for every recent commit, plus optional PIT mutation testing on the riskiest commits.")

    step(doc, "Step 1 - Start RiskLens", [
        "Open PowerShell in mutation-jit-risk and run the launcher (or start Flask directly):",
        "The first startup trains and caches the calibrated Random Forest model (~20 s); later starts are instant.",
    ], code=".\\start_webapp.ps1\n# or manually:\npip install -r requirements.txt\npython webapp/app.py",
         expect="Browser opens http://127.0.0.1:5000 showing the RiskLens login page.")

    step(doc, "Step 2 - Sign up or log in", [
        "Click 'Sign up free' and enter your company name, work email and password.",
        "Each account is isolated (other accounts cannot view your uploads or reports).",
    ])
    shot(doc, "login.png", "Screenshot 1. RiskLens login and onboarding page.")

    step(doc, "Step 3 - Prepare a repository ZIP and start an analysis", [
        "Click '+ New analysis' in the top bar.",
        "Zip your project folder making sure the hidden .git folder is included (on Windows: enable "
        "View -> Hidden items before Send to -> Compressed folder; on Mac/Linux: zip -r project.zip myproject).",
        "Select how many recent commits to score (100-1000). Tick 'Also run mutation testing' only "
        "for Java + Maven projects (takes minutes per commit). Click 'Upload and analyse'.",
    ])
    shot(doc, "upload.png", "Screenshot 2. Uploading a repository ZIP and configuring analysis options.")

    step(doc, "Step 4 - Monitor jobs on the Dashboard", [
        "The Dashboard lists every uploaded project, live job status, and counts of High, Medium and Low risk commits.",
        "Click 'Open ->' on any finished row to inspect the full report.",
    ])
    shot(doc, "dashboard.png", "Screenshot 3. RiskLens multi-project dashboard.")

    step(doc, "Step 5 - Inspect the Commit Risk Report & export CSV", [
        "Top cards show High (>=61%), Medium (>=25%) and Low risk commit counts plus expected bug-inducing commits.",
        "Charts display Risk over time and Risk distribution across commits.",
        "Scroll down to inspect top-risk authors, search individual commits, view PIT kill rates (if enabled), or click 'Download CSV'.",
    ])
    shot(doc, "report.png", "Screenshot 4. RiskLens commit risk report, charts and ranked commit table.", width=4.8)

    step(doc, "Step 6 - How it works, accuracy & privacy", [
        "Click 'How it works' in the navigation bar at any time to review the 4-stage pipeline and privacy guarantees.",
        "Uploaded source code is deleted immediately after scoring; only commit metrics and scores are stored.",
    ])
    shot(doc, "about.png", "Screenshot 5. RiskLens 'How it works' overview page.")

    doc.add_heading("3. Part B - Running the Research Pipeline Locally", level=1)
    step(doc, "Step B1 - Prerequisites (already installed if using this workstation)", [
        "Python 3.11+ and Git (required for all research scripts and RiskLens).",
        "Java JDK 8 and Apache Maven 3.9 (needed only if running local PIT mutation mining).",
    ], expect="'python --version' and 'git --version' print version numbers.")
    step(doc, "Step B2 - Clone & install dependencies (if setting up on a fresh PC)", [
        "Open PowerShell and run:",
    ], code=f"git clone {REPO}.git\ncd final-year-research-paper\\mutation-jit-risk\npip install -r requirements.txt")
    step(doc, "Step B3 - Verify all unit tests pass", [
        "Run pytest (no Maven needed):",
    ], code="python -m pytest -q tests", expect="'13 passed'.")
    step(doc, "Step B4 - Optional end-to-end test of RiskLens", [
        "With 'python webapp/app.py' running in one terminal, run in a second terminal:",
    ], code="python tests/e2e_webapp.py path\\to\\repo.zip",
         expect="'report OK, CSV rows: ...' and 'tenant isolation OK'.")

    doc.add_heading("Step B5 - Run the research scripts in order", level=2)
    tbl(doc, [
        ("python scripts/s01_dataset_overview.py", "Profile of the 106,674-commit ApacheJIT dataset", "seconds"),
        ("python scripts/s02_baseline_full.py", "RQ0: baseline models + Platt/temperature/isotonic calibration", "1-2 min"),
        ("python scripts/s03_mine_mutation.py --limit 5", "Mutation mining (test on 5 commits locally)", "5-25 min"),
        ("python scripts/s04_mutation_experiment.py", "RQ1/RQ2: univariate & nested mutation comparison", "seconds"),
        ("python scripts/s05_cost_analysis.py", "RQ3: build/PIT cost and selection-bias analysis", "seconds"),
        ("python scripts/s06_build_paper.py", "Rebuild the Word research paper", "seconds"),
        ("python scripts/s07_build_slides.py", "Rebuild the single practical PowerPoint deck", "seconds"),
        ("python scripts/s08_build_guide.py", "Rebuild this guide", "seconds"),
    ], ["Command", "What it does", "Time"])

    doc.add_heading("4. Part C - Running on GitHub Actions (No Local Setup)", level=1)
    step(doc, "Cloud workflows in the GitHub repository", [
        f"Go to {REPO} -> Actions tab.",
        "'Build results and paper': re-runs s01, s02, s04-s08 in the cloud and updates the Word documents and PPT.",
        "'Mine mutation evidence': mines ZooKeeper commits with PIT on GitHub runners (already completed 157/157 commits).",
    ])

    doc.add_heading("5. Common Problems and Quick Fixes", level=1)
    tbl(doc, [
        ("ZIP upload says no .git folder found", "Enable hidden files before zipping so .git is inside the archive."),
        ("First RiskLens startup pauses ~20 s", "Normal: it is training and caching data/processed/risk_model.pkl once."),
        ("Mining: status build_failed", "Check MJIT_JAVA_HOME points to JDK 8 and MJIT_MAVEN points to mvn."),
        ("Table of contents empty in Word", "Right-click the TOC -> Update Field -> Update entire table."),
        ("Title page shows [Roll Number] etc.", "Edit scripts/paper_meta.py, then re-run s06 and s07."),
    ], ["Problem", "Fix"])

    doc.add_heading("6. What Each Result Table Means", level=1)
    tbl(doc, [
        ("t1_dataset.csv", "Commit counts, bug rates and years across all 15 ApacheJIT projects"),
        ("t2_baseline_full.csv", "RQ0 accuracy (AUC, PR-AUC, F1) and calibration (ECE, MCE, Brier)"),
        ("t3_univariate.csv", "Mann-Whitney U & Cliff's delta for mutation and dependency features"),
        ("t6_pipeline_status.csv", "Outcome breakdown across all 157 commits (ok, timeout, no_tests, etc.)"),
        ("t7_cost.csv / t8_*.csv", "Wall-clock cost per commit overall and split by local vs. GitHub Actions"),
        ("t9_selection_bias.csv", "PIT success rate and size comparison for bug-inducing vs. clean commits"),
    ], ["File (results/tables)", "Meaning"])

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    return OUT


if __name__ == "__main__":
    print(build())
