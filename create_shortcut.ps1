# Create Windows Desktop Shortcut with KCyber Experts phoenix outer icon
# Developed by Saransh Jhariya

$ErrorActionPreference = "Stop"
$projectRoot = $PSScriptRoot
$desktop = [Environment]::GetFolderPath("Desktop")
$shortcutPath = Join-Path $desktop "Forensic Documentation Tool.lnk"
$iconPath = Join-Path $projectRoot "assets\app.ico"
$runScript = Join-Path $projectRoot "run.ps1"

$ws = New-Object -ComObject WScript.Shell
$sc = $ws.CreateShortcut($shortcutPath)
$sc.TargetPath = "powershell.exe"
$sc.Arguments = "-ExecutionPolicy Bypass -File `"$runScript`""
$sc.WorkingDirectory = $projectRoot
if (Test-Path $iconPath) {
    $sc.IconLocation = "$iconPath,0"
}
$sc.Description = "KCyber Experts — Offline Forensic Documentation Tool (Developed by Saransh Jhariya)"
$sc.Save()

Write-Host "Desktop shortcut created: $shortcutPath" -ForegroundColor Green

