# Prepare l'OCR : telecharge les packs de langue Tesseract (fra + eng) en local.
# Prerequis : Tesseract installe -> winget install UB-Mannheim.TesseractOCR
# Les PDF avec couche texte fonctionnent SANS Tesseract (PyMuPDF). Seules les
# images / PDF scannes necessitent Tesseract.
$ErrorActionPreference = "Stop"
$dir = "$PSScriptRoot\..\apps\engine\tessdata"
New-Item -ItemType Directory -Force $dir | Out-Null

foreach ($lang in @("fra", "eng")) {
  $out = Join-Path $dir "$lang.traineddata"
  if (Test-Path $out) { Write-Host "$lang : deja present" -ForegroundColor Cyan; continue }
  $url = "https://github.com/tesseract-ocr/tessdata_fast/raw/main/$lang.traineddata"
  Invoke-WebRequest -Uri $url -OutFile $out
  Write-Host "$lang.traineddata telecharge" -ForegroundColor Green
}
Write-Host "OCR pret." -ForegroundColor Green
