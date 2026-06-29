# Crée le venv Python du sidecar et installe les dépendances.
# On force Python 3.13 (3.14 n'a pas encore de wheels ML).
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host "==> Création du venv (.venv) avec Python 3.13" -ForegroundColor Cyan
py -3.13 -m venv .venv

Write-Host "==> Mise à jour de pip" -ForegroundColor Cyan
.\.venv\Scripts\python.exe -m pip install --upgrade pip

Write-Host "==> Installation des dépendances" -ForegroundColor Cyan
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

Write-Host ""
Write-Host "OK. Lance ensuite :  scripts\run-server.ps1" -ForegroundColor Green
