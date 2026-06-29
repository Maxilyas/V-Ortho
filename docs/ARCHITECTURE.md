# Architecture V-Ortho

## 1. Décisions structurantes
| Décision | Choix | Raison |
|---|---|---|
| Paradigme | **Local-first / edge-AI / zéro-cloud** | Données de santé ultra-sensibles ; sort l'éditeur du périmètre HDS |
| Plateforme | **PWA** (web responsive) + moteur local | Un codebase, desktop cabinet + mobile ; le micro navigateur suffit |
| Exécution IA | **100 % on-device** | Confidentialité maximale ; pas de transfert hors UE |
| Base | **SQLite** (sans serveur), contenus chiffrés | « Pas de BDD serveur » tout en gardant une persistance locale |
| Contexte | Solo / budget serré | Solutions simples, peu de services à opérer |

**Tension résolue** : un 4B temps réel + un LLM 100 % dans le navigateur n'est pas réaliste
sur du matériel de cabinet. D'où **PWA (UI) + sidecar local** sur `127.0.0.1` qui porte
l'IA lourde et la base. C'est « web » *et* « on-device » à la fois.

## 2. Composants
- **`apps/web`** — React + Vite + TypeScript, PWA (`vite-plugin-pwa`). Capture micro via
  Web Audio API + AudioWorklet (PCM16 16 kHz). Proxy dev `/api` + `/ws` → `:8008`.
- **`apps/engine`** — FastAPI. Trois responsabilités :
  - **STT** : `stt_whisper.py` (faster-whisper, défaut, repli CPU auto) /
    `stt_voxtral.py` (proxy vLLM `/v1/realtime`, option GPU ≥16 Go).
  - **LLM** : `llm.py` (Ollama `/api/chat`, `qwen3.5:9b`) + `templates.py`
    (prompt système clinique + gabarits bilan/séance/SMART).
  - **Données** : `db.py` (SQLite) + `crypto.py` (chiffrement au repos des contenus).

## 3. STT temps réel
Micro → AudioWorklet (trames ~100 ms, PCM16 16 kHz) → WebSocket `/ws/stt` → moteur.
Le moteur bufferise, applique un VAD énergie, émet `partial` (~chaque s) puis `final`
(après ~0,7 s de silence). Comme tout est en `localhost` : latence minime, zéro enjeu réseau.

- **Défaut** : faster-whisper (GPU si cuBLAS/cuDNN présents — `requirements-gpu.txt` —
  sinon CPU). Validé sur Ryzen 9 5900X.
- **Premium** : Voxtral-Mini-4B-Realtime via vLLM (Linux/WSL, ~16 Go VRAM), même protocole
  d'événements côté navigateur.

## 4. Pipeline LLM
Transcription/saisie brute → `build_user_message(template, texte)` → Ollama (temp 0.2,
`think:false`, `keep_alive:30m`). Le **prompt système** impose : ne rien inventer, marquer
`[inaudible]`, distinguer faits/hypothèses, supprimer les hésitations, suivre le gabarit,
« Non renseigné » si vide. Sortie Markdown = **brouillon à valider**.
Latence mesurée (qwen3.5:9b / RTX 3080) : ~60 s à froid, **~5 s à chaud**.

## 5. Modèle de données (SQLite)
```
patients(id, prenom, nom, date_naissance, notes_admin, cree_le, archive)
sessions(id, patient_id→patients, type, date_session)
notes(id, session_id→sessions, source, contenu_brut*, contenu_formate*, template, cree_le)
                                         (* chiffrés au repos via Fernet/PBKDF2)
```
**Chiffrement** : clé dérivée (PBKDF2-SHA256, 200k itér.) d'une passphrase
(`VORTHO_PASSPHRASE`) + sel local persistant. Vérifié : en base, les contenus sont des
jetons `gAAAA…`, jamais en clair.
*TODO* : pathologies (classement), documents+OCR, journal d'accès, archivage avancé.

## 6. Roadmap après le squelette
1. **Déverrouillage** : saisie passphrase au lancement → clé → ouverture base (UI + keychain via Tauri).
2. **Documents/OCR** : import PDF/image (PyMuPDF + Tesseract), rattachement au dossier.
3. **Organisation** : filtres (date/type/pathologie), archivage, export PDF d'une note.
4. **Durcissement** : bascule **SQLCipher** (chiffrement de toute la base), registre RGPD.
5. **Packaging** : **Tauri 2** (1 binaire qui démarre le sidecar) ; STT **Voxtral** premium.
6. **Mobile** : mode léger PWA (saisie/consultation) ou mode LAN (le poste cabinet = hôte d'inférence).

## 7. Matériel de référence (dev)
RTX 3080 10 Go · Ryzen 9 5900X · 32 Go RAM · Windows 10 · Python 3.13 · Docker+WSL2.
Note : Voxtral premium est *borderline* sur 10 Go (recommandé ≥16 Go) → faster-whisper reste le défaut grand public.
