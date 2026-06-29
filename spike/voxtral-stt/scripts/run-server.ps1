# Lance le sidecar STT. Par défaut : moteur faster-whisper.
# Pour le moteur Voxtral : $env:STT_ENGINE = "voxtral" avant de lancer (vLLM doit tourner).
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not $env:STT_ENGINE) { $env:STT_ENGINE = "whisper" }
# Réglages whisper (facultatif) : tiny|base|small|medium|large-v3
if (-not $env:WHISPER_MODEL) { $env:WHISPER_MODEL = "small" }

Write-Host "Moteur STT : $env:STT_ENGINE   (whisper modèle : $env:WHISPER_MODEL)" -ForegroundColor Cyan
Write-Host "Ouvre http://127.0.0.1:8008 dans le navigateur." -ForegroundColor Green

.\.venv\Scripts\python.exe -m uvicorn server:app --host 127.0.0.1 --port 8008
