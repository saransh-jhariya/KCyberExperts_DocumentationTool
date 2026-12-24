# Forensic Documentation Tool — Offline Launcher (127.0.0.1 only)
# Developed by Saransh Jhariya

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$py = Join-Path $PSScriptRoot ".venv\Scripts\streamlit.exe"
if (-not (Test-Path $py)) {
    throw "Virtual environment not found. Run .\setup.ps1 first."
}

Write-Host "Starting Forensic Documentation Tool (offline at http://127.0.0.1:8501)..." -ForegroundColor Cyan
& $py run app/main.py --server.address 127.0.0.1 --browser.gatherUsageStats false

