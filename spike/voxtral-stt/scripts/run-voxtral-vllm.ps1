# [EXPÉRIMENTAL] Lance Voxtral-Mini-4B-Realtime via vLLM dans WSL2 (Ubuntu).
#
# Prérequis :
#   - WSL2 Ubuntu avec accès GPU (drivers NVIDIA récents -> OK chez toi)
#   - 1er lancement : télécharge ~18 Go de poids + compile (long)
#
# ⚠️ VRAM : la RTX 3080 a 10 Go, vLLM en recommande >= 16 Go.
#    On réduit max-model-len et max-num-seqs pour tenter de tenir. Peut OOM :
#    si ça plante, baisse encore --max-model-len (ex. 4000) ou --gpu-memory-utilization.
#
# Le sidecar se connecte ensuite sur ws://localhost:8000/v1/realtime :
#   $env:STT_ENGINE = "voxtral"; scripts\run-server.ps1

$cmd = @'
set -e
command -v uv >/dev/null 2>&1 || pip install -q uv
uv venv --python 3.12 ~/voxtral-env
source ~/voxtral-env/bin/activate
uv pip install -U vllm
VLLM_DISABLE_COMPILE_CACHE=1 vllm serve mistralai/Voxtral-Mini-4B-Realtime-2602 \
  --tokenizer-mode mistral \
  --config-format mistral \
  --load-format mistral \
  --compilation-config '{"cudagraph_mode":"PIECEWISE"}' \
  --max-model-len 8000 \
  --max-num-seqs 1 \
  --gpu-memory-utilization 0.92 \
  --host 0.0.0.0 --port 8000
'@

Write-Host "Lancement de vLLM/Voxtral dans WSL (Ubuntu)…" -ForegroundColor Cyan
wsl -d Ubuntu bash -lc $cmd
