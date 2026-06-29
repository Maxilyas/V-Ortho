# Spike — Transcription temps réel (étape C)

Objectif : **dérisquer le STT** avant de construire l'app V-Ortho. On valide la chaîne
`micro → WebSocket → moteur STT local → texte à l'écran`, avec deux moteurs interchangeables
qui parlent **le même protocole** côté navigateur.

| Moteur | Lancement | Pour qui | Statut |
|---|---|---|---|
| **`whisper`** (faster-whisper) | natif Windows, GPU **ou** CPU | **défaut grand public** — marche sur toute machine | ✅ runnable tout de suite |
| **`voxtral`** (vLLM `/v1/realtime`) | WSL2/Docker, **~16 Go VRAM** conseillé | tier premium (vraie latence <500 ms) | 🧪 expérimental |

> **Décision d'archi issue du spike** : Voxtral exige vLLM + Linux + gros GPU → ce sera une
> **option premium**, pas le défaut. Le STT par défaut de V-Ortho sera **faster-whisper**
> (CUDA si dispo, sinon CPU). Le front est identique dans les deux cas.

---

## Prérequis
- **Python 3.13** accessible via `py -3.13` (⚠️ pas 3.14 : wheels ML indisponibles).
- Un micro + un navigateur récent (Chrome/Edge/Firefox).
- (Track Voxtral seulement) WSL2 Ubuntu avec accès GPU, ou Docker GPU.

## Démarrage rapide — moteur whisper (recommandé)
```powershell
# 1) installer (une fois) — crée .venv et installe les dépendances
.\scripts\setup.ps1

# 2) lancer le sidecar
.\scripts\run-server.ps1

# 3) ouvrir http://127.0.0.1:8008 et cliquer "Démarrer"
```
Le 1er lancement télécharge le modèle (`small` ≈ 480 Mo). Réglages par variables d'env :
`WHISPER_MODEL` (`tiny|base|small|medium|large-v3`), `WHISPER_DEVICE` (`auto|cuda|cpu`),
`WHISPER_LANG` (`fr`), `VAD_RMS` (seuil de silence).

> **GPU sous Windows** : faster-whisper tente CUDA puis retombe automatiquement sur le CPU.
> Si CUDA échoue (cuDNN/cuBLAS manquants), le moteur tourne en CPU (parfait sur le 5900X
> pour un spike). Le bandeau d'info en haut indique le device réellement utilisé.

## Démarrage — moteur voxtral (expérimental)
```powershell
# Terminal 1 : serveur vLLM (long au 1er lancement, ~18 Go à télécharger)
.\scripts\run-voxtral-vllm.ps1

# Terminal 2 : sidecar en mode proxy Voxtral
$env:STT_ENGINE = "voxtral"
.\scripts\run-server.ps1
```
⚠️ **10 Go de VRAM = limite basse.** Le script réduit déjà `--max-model-len` et `--max-num-seqs`.
Si OOM : baisser `--gpu-memory-utilization` ou `--max-model-len`. Le schéma d'évènements
`/v1/realtime` peut devoir être ajusté dans `engines/voxtral_engine.py` selon la version de vLLM.

---

## Protocole WebSocket (`/ws/stt`)
**Navigateur → serveur**
- frames **binaires** : PCM16 little-endian, **16 kHz, mono** (générées par `pcm-worklet.js`)
- texte JSON : `{"type":"stop"}`

**Serveur → navigateur** (JSON)
- `{"type":"info","text":...}` — moteur/device utilisé
- `{"type":"partial","text":...}` — transcription provisoire (affichée en gris/italique)
- `{"type":"final","text":...}` — segment figé (après silence)
- `{"type":"error","text":...}`

## ✅ Critères de succès du spike
1. La parole s'affiche à l'écran en quasi temps réel (partials < ~1,5 s).
2. Le français est correctement transcrit (terminologie courante).
3. Le device utilisé est connu (bandeau d'info) → on sait si CUDA marche sur cette machine.
4. (Bonus) Voxtral démarre et transcrit sur la RTX 3080 malgré les 10 Go.

## Arborescence
```
spike/voxtral-stt/
├─ server.py                 # FastAPI : WS /ws/stt + sert le client statique
├─ engines/
│  ├─ base.py                # interface STTEngine
│  ├─ whisper_engine.py      # faster-whisper (défaut, near-realtime via VAD énergie)
│  └─ voxtral_engine.py      # proxy vers vLLM /v1/realtime
├─ static/
│  ├─ index.html             # client de test (micro + WS + transcript live)
│  └─ pcm-worklet.js         # capture PCM16 16 kHz
├─ scripts/                  # setup.ps1 · run-server.ps1 · run-voxtral-vllm.ps1
└─ requirements.txt
```

## Étape B — mise en forme LLM (Ollama) ✅
Transforme une transcription/saisie brute en compte-rendu structuré via un LLM **local**.

**Prérequis** : Ollama lancé (`ollama serve`) + un modèle. Défaut : `qwen3.5:9b`
(tient sur 10 Go VRAM, bon FR). Override : `$env:OLLAMA_MODEL = "gemma3:latest"`.

```powershell
# Ollama doit tourner ; le sidecar expose /templates et /format
.\scripts\run-server.ps1
# Page de test : http://127.0.0.1:8008/static/format.html
```

- `GET  /templates` → `{ "seance": "...", "bilan": "...", "smart": "..." }`
- `POST /format` → body `{ "template", "text", "patient", "date" }` → `{ "note", "model" }`
- Prompt système + gabarits dans `templates.py` ; client Ollama dans `llm.py`.
- Latence (qwen3.5:9b sur RTX 3080) : **~60 s à froid** (chargement VRAM), **~5 s à chaud**
  (`keep_alive` 30 min garde le modèle prêt).
- Sécurité clinique : le prompt interdit l'invention, marque l'inaudible, distingue
  faits et hypothèses → la note reste un **brouillon à valider** par le praticien.

## Prochaine étape (A)
Scaffolder l'app V-Ortho complète : front PWA (React/Vite) + ce sidecar unifié
(STT + LLM + OCR) + base SQLite chiffrée + dossiers patients. Les briques C et B
validées ici y seront intégrées.
