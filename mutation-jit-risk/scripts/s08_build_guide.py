"""Build the step-by-step 'How to Run' guide (.docx) for the project."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from docx import Document  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.shared import Pt, RGBColor  # noqa: E402

from mjit import config as C  # noqa: E402

OUT = C.ROOT / "paper" / "How_To_Run_Guide.docx"
REPO = "https://github.com/Nikhil630-pro/final-year-research-paper"


def cmd(doc, text):
    """Grey code block (one command per line)."""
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
    h = doc.add_heading("How to Run the Project - Step-by-Step Guide", level=0)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph("Does Mutation Evidence Improve the Accuracy and Reliability of "
                          "Change-Level Regression Risk Prediction?")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.runs[0].italic = True

    doc.add_heading("1. What this project contains", level=1)
    tbl(doc, [
        ("Research_Paper_Mutation_Evidence_JIT_Risk.docx", "The final research paper (Word)"),
        ("Presentation_Mutation_Evidence_JIT_Risk.pptx", "The presentation slides"),
        ("mutation-jit-risk/mjit/", "The Python package (data, features, models, calibration)"),
        ("mutation-jit-risk/scripts/", "One script per project step (s01 ... s08)"),
        ("mutation-jit-risk/data/", "ApacheJIT dataset and mined mutation results"),
        ("mutation-jit-risk/results/", "Result tables (CSV) and figures (PNG)"),
        ("mutation-jit-risk/tests/", "Automatic checks (unit tests)"),
        (".github/workflows/", "Automatic jobs that run on GitHub (mining, paper build)"),
    ], ["File / folder", "What it is"])

    doc.add_heading("2. Two ways to run it", level=1)
    tbl(doc, [
        ("A. On GitHub (easiest)", "Nothing to install. Click buttons on the GitHub website.",
         "Re-running the mining and rebuilding the paper"),
        ("B. On your own computer", "Install Python (and Java + Maven for mining).",
         "Exploring the code, changing the analysis"),
    ], ["Option", "What you need", "Best for"])

    doc.add_heading("3. Option A - Run on GitHub (no installation)", level=1)
    step(doc, "Step A1 - Open the repository", [
        f"Go to {REPO} and sign in as Nikhil630-pro.",
        "Click the 'Actions' tab at the top of the page.",
    ])
    step(doc, "Step A2 - Rebuild results, paper and slides (about 2 minutes)", [
        "In the left list click 'Build results and paper'.",
        "Click 'Run workflow' (right side), keep branch 'main', click the green 'Run workflow' button.",
        "Wait for the green tick. The new paper and slides are committed to the repository.",
    ])
    step(doc, "Step A3 - Run the mutation mining (several hours)", [
        "In the left list click 'Mine mutation evidence', then 'Run workflow'.",
        "mode = remaining: mines commits not yet processed.",
        "mode = retry-timeouts: re-tries commits that ran out of time, with a bigger budget (e.g. 900 s).",
        "When it finishes it starts the next step automatically, then rebuilds the paper.",
    ])
    step(doc, "Step A4 - Download the final documents", [
        "Open the 'Releases' section on the right of the repository page.",
        "Download the paper (.docx), slides (.pptx) and this guide from the latest release.",
        "Or click a file in the repository and choose 'Download raw file'.",
    ])
    return _local_steps(doc)


def _local_steps(doc) -> Path:
    doc.add_heading("4. Option B - Run on your own computer", level=1)
    step(doc, "Step B1 - Install the tools", [
        "Python 3.11 or newer: https://www.python.org/downloads/  (tick 'Add Python to PATH').",
        "Git: https://git-scm.com/downloads",
        "Only for mutation mining: Java JDK 8 (https://adoptium.net, Temurin 8) and Apache Maven 3.9 "
        "(https://maven.apache.org/download.cgi).",
    ], expect="'python --version' and 'git --version' print a version number.")
    step(doc, "Step B2 - Download the project", ["Open a terminal (Windows: PowerShell) and run:"],
         code=f"git clone {REPO}.git\ncd final-year-research-paper\\mutation-jit-risk")
    step(doc, "Step B3 - Install the Python libraries", ["Run once:"],
         code="pip install -r requirements.txt",
         expect="'Successfully installed ...' (numpy, pandas, scikit-learn, matplotlib, python-docx ...).")
    step(doc, "Step B4 - Check that everything works", ["Run the automatic tests:"],
         code="python -m pytest -q tests", expect="'11 passed'.")
    doc.add_heading("Step B5 - Run the analysis, one step at a time", level=2)
    tbl(doc, [
        ("python scripts/s01_dataset_overview.py", "Profile of the ApacheJIT dataset", "seconds"),
        ("python scripts/s02_baseline_full.py", "RQ0: baseline models + calibration", "1-2 min"),
        ("python scripts/s03_mine_mutation.py --limit 5", "Mutation mining (try 5 commits)", "5-25 min"),
        ("python scripts/s04_mutation_experiment.py", "RQ1/RQ2: with vs without mutation", "1 min"),
        ("python scripts/s05_cost_analysis.py", "RQ3: cost analysis", "seconds"),
        ("python scripts/s06_build_paper.py", "Build the Word paper", "seconds"),
        ("python scripts/s07_build_slides.py", "Build the PowerPoint slides", "seconds"),
        ("python scripts/s08_build_guide.py", "Build this guide", "seconds"),
    ], ["Command", "What it does", "Time"])
    doc.add_paragraph("Outputs appear in results/tables (CSV), results/figures (PNG) and paper/ "
                      "(docx, pptx).")
    step(doc, "Step B6 - Settings for mutation mining (only if you run s03 locally)", [
        "Tell the scripts where Java 8 and Maven are (Windows example):",
    ], code='$env:MJIT_JAVA_HOME = "C:\\Program Files\\Java\\jdk1.8.0_202"\n'
            '$env:MJIT_MAVEN = "C:\\tools\\apache-maven-3.9.9\\bin\\mvn.cmd"\n'
            '$env:MJIT_PIT_TIMEOUT = "300"     # seconds allowed per commit\n'
            'python scripts/s03_mine_mutation.py --limit 5')

    doc.add_heading("5. Common problems and fixes", level=1)
    tbl(doc, [
        ("'python' is not recognized", "Reinstall Python and tick 'Add Python to PATH', or use 'py'."),
        ("ModuleNotFoundError", "Run 'pip install -r requirements.txt' inside mutation-jit-risk."),
        ("Mining: status build_failed", "Check MJIT_JAVA_HOME points to JDK 8 and MJIT_MAVEN to mvn."),
        ("Mining: many 'timeout' rows", "Normal for large commits; raise MJIT_PIT_TIMEOUT (e.g. 900)."),
        ("Table of contents empty in Word", "Right-click it -> Update Field -> Update entire table."),
        ("Title page shows [Roll Number] etc.", "Edit scripts/paper_meta.py, then run s06 and s07 again."),
    ], ["Problem", "Fix"])

    doc.add_heading("6. What each result file means", level=1)
    tbl(doc, [
        ("t2_baseline_full.csv", "Accuracy (AUC, PR-AUC, F1) and calibration (ECE, MCE, Brier) of baselines"),
        ("t3_univariate.csv", "Each mutation feature compared between buggy and clean commits"),
        ("t4/t5_*.csv", "With vs without mutation features (created once enough buggy commits exist)"),
        ("t6_pipeline_status.csv", "How many commits succeeded, timed out, failed to build ..."),
        ("t7/t8_cost*.csv", "Time per commit (build, PIT) overall and per machine"),
        ("t9_selection_bias.csv", "Success rate for buggy vs clean commits"),
    ], ["File (results/tables)", "Meaning"])

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    return OUT


if __name__ == "__main__":
    print(build())
