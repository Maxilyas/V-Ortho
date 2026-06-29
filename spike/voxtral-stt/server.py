"""
Sidecar STT — spike V-Ortho.

Expose :
  - GET  /                  -> redirige vers le client de test
  - WS   /ws/stt            -> flux audio (PCM16 16 kHz mono) -> transcription live
  - /static/*               -> client de test (index.html + worklet)

Le moteur STT est choisi via la variable d'env STT_ENGINE = whisper | voxtral.
Les deux moteurs parlent le MÊME protocole côté navigateur :
  Client -> serveur :
    - frames binaires  : PCM16 little-endian, 16 kHz, mono
    - texte JSON       : {"type": "stop"}
  Serveur -> client (JSON) :
    - {"type": "info",    "text": ...}
    - {"type": "partial", "text": ...}   (transcription provisoire)
    - {"type": "final",   "text": ...}   (segment figé)
    - {"type": "error",   "text": ...}
"""
import os
from pathlib import Path

from fastapi import FastAPI, WebSocket
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from llm import OLLAMA_MODEL, format_note
from templates import SYSTEM_PROMPT, TEMPLATES, build_user_message

ENGINE = os.environ.get("STT_ENGINE", "whisper").lower()
STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="V-Ortho — spike STT")


def make_engine():
    if ENGINE == "voxtral":
        from engines.voxtral_engine import VoxtralEngine
        return VoxtralEngine()
    from engines.whisper_engine import WhisperEngine
    return WhisperEngine()


@app.get("/")
def index():
    return RedirectResponse("/static/index.html")


@app.websocket("/ws/stt")
async def ws_stt(ws: WebSocket):
    await ws.accept()
    engine = make_engine()
    try:
        await engine.run(ws)
    except Exception as e:  # remonte l'erreur côté UI plutôt que de fermer en silence
        try:
            await ws.send_json({"type": "error", "text": f"{type(e).__name__}: {e}"})
        except Exception:
            pass


class FormatRequest(BaseModel):
    template: str = "seance"
    text: str
    patient: str = ""
    date: str = ""


@app.get("/templates")
def list_templates():
    return {k: v["label"] for k, v in TEMPLATES.items()}


@app.post("/format")
async def format_endpoint(req: FormatRequest):
    user = build_user_message(req.template, req.text, req.patient, req.date)
    note = await format_note(SYSTEM_PROMPT, user)
    return {"note": note, "model": OLLAMA_MODEL}


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
