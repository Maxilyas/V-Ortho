"""
Test de fumée (sans micro) : confirme que le modèle Whisper charge, sur quel device,
et que le pipeline de transcription s'exécute sans erreur.

Usage :
    .venv/Scripts/python.exe smoke_test.py
"""
import os
import time

os.environ.setdefault("WHISPER_MODEL", "tiny")  # léger pour le smoke test

import numpy as np

from engines import whisper_engine as we

t0 = time.time()
model = we.get_model()
print(f"[OK] Modele charge : {we._model_desc}  ({time.time() - t0:.1f}s)")

# 3 s d'audio synthetique (silence + un bip) : on exerce juste le pipeline.
sr = we.SR
audio = np.zeros(sr * 3, dtype=np.float32)
t = np.arange(sr) / sr
audio[sr:sr * 2] = 0.1 * np.sin(2 * np.pi * 220 * t)

t1 = time.time()
segments, info = model.transcribe(audio, language="fr", beam_size=1)
text = "".join(s.text for s in segments).strip()
print(f"[OK] Transcription executee ({time.time() - t1:.1f}s) | lang={info.language} | sortie={text!r}")
print("[OK] Pipeline STT fonctionnel. Lance scripts\\run-server.ps1 pour le test micro.")
