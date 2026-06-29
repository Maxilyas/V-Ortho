# Cree le venv Python du sidecar et installe les dependances.
# On force Python 3.13 (3.14 n'a pas encore de wheels ML).
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host "==> Creation du venv (.venv) avec Python 3.13" -ForegroundColor Cyan
py -3.13 -m venv .venv

Write-Host "==> Mise a jour de pip" -ForegroundColor Cyan
.\.venv\Scripts\python.exe -m pip install --upgrade pip

Write-Host "==> Installation des dependances" -ForegroundColor Cyan
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

Write-Host ""
Write-Host "OK. Lance ensuite :  scripts\run-server.ps1" -ForegroundColor Green
