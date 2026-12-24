# Forensic Documentation Tool — Windows Setup Script
# Developed by Saransh Jhariya

$ErrorActionPreference = "Stop"

Write-Host "=== Forensic Documentation Tool Setup ===" -ForegroundColor Cyan

# 1. Install prerequisites via winget if missing
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Host "Installing uv..." -ForegroundColor Yellow
    winget install --id astral-sh.uv -e --accept-source-agreements --accept-package-agreements
}
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "Installing Git..." -ForegroundColor Yellow
    winget install --id Git.Git -e --accept-source-agreements --accept-package-agreements
}
if (-not (Test-Path "C:\Program Files\LibreOffice\program\soffice.exe")) {
    Write-Host "Installing LibreOffice (for offline PDF export)..." -ForegroundColor Yellow
    winget install --id TheDocumentFoundation.LibreOffice -e --accept-source-agreements --accept-package-agreements
}

# 2. Resolve uv path even before shell restart
$uv = (Get-Command uv -ErrorAction SilentlyContinue).Source
if (-not $uv) {
    $uv = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages" -Filter "uv.exe" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName
}
if (-not $uv) {
    throw "Could not locate uv.exe. Reopen PowerShell and run setup.ps1 again."
}

# 3. Install Python 3.12 & sync environment
Write-Host "Installing Python 3.12 and syncing dependencies..." -ForegroundColor Yellow
& $uv python install 3.12
& $uv python pin 3.12
& $uv sync

# 4. Generate clean DOCX templates if missing
if (-not (Test-Path "templates\cgst\part_b.docx")) {
    Write-Host "Generating clean DOCX templates..." -ForegroundColor Yellow
    & $uv run python scripts\generate_templates.py
}

Write-Host "`nSetup complete! Launch the tool with: .\run.ps1" -ForegroundColor Green
Write-Host "To add a Desktop icon shortcut, run: .\create_shortcut.ps1" -ForegroundColor Cyan

