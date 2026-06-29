# Lance le front PWA V-Ortho (Vite) sur :5173, proxifie vers le moteur :8008.
$ErrorActionPreference = "Stop"
Set-Location "$PSScriptRoot\..\apps\web"

if (-not (Test-Path node_modules)) {
  Write-Host "Installation des dependances npm..." -ForegroundColor Cyan
  npm install
}

Write-Host "Front : http://localhost:5173  (le moteur doit tourner sur :8008)" -ForegroundColor Green
npm run dev
