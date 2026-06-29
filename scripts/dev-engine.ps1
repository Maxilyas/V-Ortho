# Lance le moteur local V-Ortho (FastAPI : STT + LLM + base chiffrée) sur :8008.
$ErrorActionPreference = "Stop"
Set-Location "$PSScriptRoot\..\apps\engine"

if (-not (Test-Path .venv)) {
  Write-Host "Création du venv (Python 3.13)…" -ForegroundColor Cyan
  py -3.13 -m venv .venv
  .\.venv\Scripts\python.exe -m pip install --upgrade pip
  .\.venv\Scripts\python.exe -m pip install -r requirements.txt
}

if (-not $env:STT_ENGINE)   { $env:STT_ENGINE = "whisper" }
if (-not $env:WHISPER_MODEL) { $env:WHISPER_MODEL = "small" }
if (-not $env:OLLAMA_MODEL)  { $env:OLLAMA_MODEL = "qwen3.5:9b" }
if (-not $env:VORTHO_PASSPHRASE) {
  Write-Host "⚠️  VORTHO_PASSPHRASE non défini : clé de chiffrement de DEV (non sûre)." -ForegroundColor Yellow
  Write-Host "    Pour de vraies données : `$env:VORTHO_PASSPHRASE = '...' avant de lancer." -ForegroundColor Yellow
}

Write-Host "Prérequis LLM : Ollama lancé (ollama serve) + modèle $env:OLLAMA_MODEL" -ForegroundColor Cyan
Write-Host "Moteur : http://127.0.0.1:8008" -ForegroundColor Green
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8008
