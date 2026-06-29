"""
Moteur local V-Ortho — sidecar unifié (STT + LLM + base chiffrée + déverrouillage).

Lancement :
    uvicorn main:app --host 127.0.0.1 --port 8008

Auth : la base est verrouillée tant qu'aucune passphrase n'a déverrouillé la clé.
Les routes cliniques renvoient 423 si verrouillé. En dev, VORTHO_PASSPHRASE déverrouille
automatiquement au démarrage.
"""
import os

from fastapi import Depends, FastAPI, HTTPException, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import crypto
import db
from llm import OLLAMA_MODEL, format_note
from templates import SYSTEM_PROMPT, TEMPLATES, build_user_message

app = FastAPI(title="V-Ortho Engine")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"], allow_headers=["*"],
)

db.init_db()
# Dev : déverrouillage auto si la passphrase est fournie en variable d'env.
if os.environ.get("VORTHO_PASSPHRASE"):
    crypto.unlock(os.environ["VORTHO_PASSPHRASE"])


def require_unlock():
    if not crypto.is_unlocked():
        raise HTTPException(423, "Base verrouillée — déverrouillez d'abord.")


GUARD = [Depends(require_unlock)]


# ---------- Modèles d'entrée ----------
class PatientIn(BaseModel):
    prenom: str
    nom: str
    date_naissance: str = ""
    notes_admin: str = ""


class SessionIn(BaseModel):
    patient_id: int
    type: str = "seance"


class NoteIn(BaseModel):
    session_id: int
    source: str = "texte"
    contenu_brut: str = ""
    contenu_formate: str = ""
    template: str = ""


class FormatRequest(BaseModel):
    template: str = "seance"
    text: str
    patient: str = ""
    date: str = ""


class UnlockReq(BaseModel):
    passphrase: str


# ---------- Santé & Auth ----------
@app.get("/api/health")
def health():
    return {"status": "ok", "llm_model": OLLAMA_MODEL,
            "stt_engine": os.environ.get("STT_ENGINE", "whisper")}


@app.get("/api/auth/status")
def auth_status():
    return {"initialized": crypto.is_initialized(), "unlocked": crypto.is_unlocked()}


@app.post("/api/auth/unlock")
def auth_unlock(req: UnlockReq):
    if not crypto.unlock(req.passphrase):
        raise HTTPException(401, "Phrase secrète incorrecte")
    return {"unlocked": True, "initialized": crypto.is_initialized()}


@app.post("/api/auth/lock")
def auth_lock():
    crypto.lock()
    return {"unlocked": False}


# ---------- Patients (verrouillés) ----------
@app.get("/api/patients", dependencies=GUARD)
def patients():
    return db.list_patients()


@app.post("/api/patients", dependencies=GUARD)
def add_patient(p: PatientIn):
    return db.create_patient(p.model_dump())


@app.get("/api/patients/{pid}", dependencies=GUARD)
def patient(pid: int):
    p = db.get_patient(pid)
    if not p:
        raise HTTPException(404, "Patient introuvable")
    return p


@app.get("/api/patients/{pid}/sessions", dependencies=GUARD)
def patient_sessions(pid: int):
    return db.list_sessions(pid)


# ---------- Sessions (verrouillées) ----------
@app.post("/api/sessions", dependencies=GUARD)
def add_session(s: SessionIn):
    return db.create_session(s.patient_id, s.type)


@app.get("/api/sessions/{sid}/notes", dependencies=GUARD)
def session_notes(sid: int):
    return db.list_notes(sid)


# ---------- Notes (verrouillées) ----------
@app.post("/api/notes", dependencies=GUARD)
def add_note(n: NoteIn):
    return db.create_note(n.model_dump())


# ---------- LLM ----------
@app.get("/api/templates")
def templates_list():
    return {k: v["label"] for k, v in TEMPLATES.items()}


@app.post("/api/format", dependencies=GUARD)
async def format_ep(req: FormatRequest):
    user = build_user_message(req.template, req.text, req.patient, req.date)
    note = await format_note(SYSTEM_PROMPT, user)
    return {"note": note, "model": OLLAMA_MODEL}


# ---------- STT temps réel ----------
@app.websocket("/ws/stt")
async def ws_stt(ws: WebSocket):
    await ws.accept()
    if os.environ.get("STT_ENGINE", "whisper").lower() == "voxtral":
        from stt_voxtral import VoxtralEngine as Engine
    else:
        from stt_whisper import WhisperEngine as Engine
    try:
        await Engine().run(ws)
    except Exception as e:
        try:
            await ws.send_json({"type": "error", "text": f"{type(e).__name__}: {e}"})
        except Exception:
            pass
