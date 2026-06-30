# V-Ortho

Application de **prise de notes et de suivi patients pour orthophonistes**.
Principe directeur : **100 % local** — la voix, le texte, l'IA et les données ne quittent
jamais l'appareil du praticien.

```
┌──────────────── POSTE DE L'ORTHOPHONISTE (aucune sortie réseau) ────────────────┐
│  PWA (React/Vite)  ──localhost──▶  Moteur local (FastAPI)                        │
│  micro + saisie + UI            │   • STT  faster-whisper (Voxtral en option)    │
│                       ◀─────────│   • LLM  Ollama (qwen3.5:9b)                    │
│                                 │   • SQLite (contenus chiffrés au repos)        │
└─────────────────────────────────────────────────────────────────────────────────┘
```

> **Conformité** : comme rien n'est hébergé par un tiers, le **HDS ne s'applique pas à
> l'éditeur**. Le praticien reste responsable de traitement (RGPD). Argument clé :
> « vos données ne quittent jamais votre ordinateur ». ⚠️ Toute synchro cloud future
> ferait rentrer le HDS dans le périmètre.

## Structure (monorepo)
```
V-Ortho/
├─ apps/
│  ├─ web/      → PWA React + Vite + TS (UI : Patients → Séance → Note)
│  └─ engine/   → Sidecar FastAPI : STT + LLM + SQLite chiffré
├─ scripts/     → dev-engine.ps1 · dev-web.ps1
├─ spike/       → spikes validés (STT temps réel + boucle LLM)
└─ docs/        → ARCHITECTURE.md
```

## Prérequis
- **Python 3.13** (`py -3.13`) — pas 3.14 (wheels ML indisponibles)
- **Node 18+**
- **Ollama** + un modèle : `ollama pull qwen3.5:9b`
- **OCR images (optionnel)** : `winget install UB-Mannheim.TesseractOCR` puis `./scripts/setup-ocr.ps1`
  (télécharge les packs `fra`/`eng`). Les PDF avec couche texte fonctionnent **sans** Tesseract.

## Lancer en dev
```powershell
# 1) LLM
ollama serve            # dans un terminal (ou service Ollama déjà actif)

# 2) Moteur local (port 8008) — crée le venv au 1er lancement
./scripts/dev-engine.ps1

# 3) Front PWA (port 5173, proxifié vers le moteur)
./scripts/dev-web.ps1
# → ouvrir http://localhost:5173
```
Pour de **vraies données**, définir une passphrase avant le moteur :
`$env:VORTHO_PASSPHRASE = "votre-phrase-secrète"` (sinon clé de DEV non sûre).

## Sécurité (état du squelette)
- Contenus de notes **chiffrés au repos** (Fernet + clé PBKDF2-SHA256).
- `apps/engine/data/` (la base) est **gitignored** — ne jamais committer de données de santé.
- Les comptes-rendus IA sont des **brouillons à valider** par le praticien.

## État du projet
- ✅ **Spike C** (STT temps réel) + **Spike B** (boucle LLM) — voir [`spike/voxtral-stt/`](spike/voxtral-stt/)
- ✅ **Squelette A** : flux complet patient → séance → note (vocale/texte) → mise en forme IA → enregistrement chiffré
- ⏭️ **Suite** : écran de déverrouillage (passphrase), OCR documents, archivage/filtres,
  export PDF, bascule SQLCipher, packaging **Tauri** (1 clic), STT **Voxtral** premium.

Détails techniques et modèle de données : [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).
