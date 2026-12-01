# Re-runs the full study end to end (Windows PowerShell).
# Prerequisites: Python 3.11+, Git, JDK 8 (for 2018-19 ZooKeeper), Maven 3.9.
# Override tool locations with $env:MJIT_MAVEN / $env:MJIT_JAVA_HOME if they differ.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

python -m pip install -r requirements.txt
python -m pytest -q tests

python scripts\s01_dataset_overview.py        # weeks 1-2: dataset profile
python scripts\s02_baseline_full.py           # weeks 3-5: baselines on full ApacheJIT (+ calibration)
python scripts\s03_mine_mutation.py           # weeks 1-2 feasibility, 6-8: PIT on the sample (resumable, slow)
python scripts\s04_mutation_experiment.py     # weeks 6-10: RQ1/RQ2 with vs. without mutation features
python scripts\s05_cost_analysis.py           # weeks 9-10: RQ3 cost
python scripts\s06_build_paper.py             # weeks 11-12: paper (.docx)
python scripts\s07_build_slides.py            # weeks 11-12: presentation (.pptx)
