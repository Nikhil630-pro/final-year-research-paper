# Starts the RiskLens web app and opens it in the browser (Windows PowerShell).
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
python -m pip install -q -r requirements.txt
Start-Process "http://127.0.0.1:5000"
python webapp/app.py
