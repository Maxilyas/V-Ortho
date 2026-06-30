"""
Moteur local V-Ortho — sidecar unifié (STT + LLM + base chiffrée + déverrouillage).

Lancement :
    uvicorn main:app --host 127.0.0.1 --port 8008

Auth : la base est verrouillée tant qu'aucune passphrase n'a déverrouillé la clé.
Les routes cliniques renvoient 423 si verrouillé. En dev, VORTHO_PASSPHRASE déverrouille
automatiquement au démarrage.
"""
import asyncio
import os
from urllib.parse import unquote

from fastapi import Depends, FastAPI, HTTPException, Request, Response, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import crypto
import db
import ocr
import pdf_export
import stt_whisper
from llm import OLLAMA_MODEL, format_note
from templates import SYSTEM_PROMPT, TEMPLATES, build_user_message

app = FastAPI(title="V-Ortho Engine")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"], allow_headers=["*"],
)

db.init_db()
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


class NoteUpdate(BaseModel):
    contenu_formate: str


class FormatRequest(BaseModel):
    gabarit: str = ""          # consigne/structure à suivre (prédéfinie OU libre)
    template: str = "seance"   # fallback si gabarit vide
    text: str
    patient: str = ""
    date: str = ""


class TemplateIn(BaseModel):
    label: str
    gabarit: str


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


# ---------- Patients ----------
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


# ---------- Documents (OCR) ----------
@app.get("/api/patients/{pid}/documents", dependencies=GUARD)
def patient_documents(pid: int):
    return db.list_documents(pid)


@app.post("/api/patients/{pid}/documents", dependencies=GUARD)
async def upload_document(pid: int, request: Request):
    data = await request.body()
    if not data:
        raise HTTPException(400, "Aucun fichier reçu")
    filename = unquote(request.headers.get("X-Filename", "document"))
    try:
        result = await asyncio.to_thread(ocr.extract_text, data, filename)
    except Exception as e:
        raise HTTPException(422, str(e))
    return db.create_document(pid, filename, request.headers.get("Content-Type", ""),
                              result["text"], result["method"], data)


@app.delete("/api/documents/{did}", dependencies=GUARD)
def remove_document(did: int):
    db.delete_document(did)
    return {"deleted": did}


# ---------- Sessions ----------
@app.post("/api/sessions", dependencies=GUARD)
def add_session(s: SessionIn):
    return db.create_session(s.patient_id, s.type)


@app.get("/api/sessions/{sid}/notes", dependencies=GUARD)
def session_notes(sid: int):
    return db.list_notes(sid)


# ---------- Notes ----------
@app.post("/api/notes", dependencies=GUARD)
def add_note(n: NoteIn):
    return db.create_note(n.model_dump())


@app.put("/api/notes/{nid}", dependencies=GUARD)
def edit_note(nid: int, n: NoteUpdate):
    updated = db.update_note(nid, n.contenu_formate)
    if not updated:
        raise HTTPException(404, "Note introuvable")
    return updated


# ---------- Templates (prédéfinis + personnalisés) ----------
@app.get("/api/templates")
def templates_list():
    items = [{"key": k, "label": v["label"], "gabarit": v["gabarit"], "builtin": True}
             for k, v in TEMPLATES.items()]
    for t in db.list_custom_templates():
        items.append({"key": f"custom:{t['id']}", "label": t["label"],
                      "gabarit": t["gabarit"], "builtin": False, "id": t["id"]})
    return items


@app.post("/api/templates", dependencies=GUARD)
def create_template(t: TemplateIn):
    return db.create_custom_template(t.label, t.gabarit)


@app.delete("/api/templates/{tid}", dependencies=GUARD)
def delete_template(tid: int):
    db.delete_custom_template(tid)
    return {"deleted": tid}


# ---------- LLM ----------
@app.post("/api/format", dependencies=GUARD)
async def format_ep(req: FormatRequest):
    gabarit = req.gabarit.strip() or TEMPLATES.get(req.template, TEMPLATES["seance"])["gabarit"]
    user = build_user_message(gabarit, req.text, req.patient, req.date)
    note = await format_note(SYSTEM_PROMPT, user)
    return {"note": note, "model": OLLAMA_MODEL}


# ---------- Export PDF ----------
class PdfRequest(BaseModel):
    markdown: str
    title: str = ""
    patient: str = ""
    date: str = ""


@app.post("/api/export/pdf", dependencies=GUARD)
def export_pdf(req: PdfRequest):
    data = pdf_export.note_to_pdf(req.markdown, req.title, req.patient, req.date)
    return Response(content=data, media_type="application/pdf",
                    headers={"Content-Disposition": 'attachment; filename="v-ortho.pdf"'})


# ---------- Transcription d'un fichier audio (différé) ----------
@app.post("/api/transcribe", dependencies=GUARD)
async def transcribe_audio(request: Request):
    data = await request.body()
    if not data:
        raise HTTPException(400, "Aucun audio reçu")
    text = await asyncio.to_thread(stt_whisper.transcribe_file_bytes, data)
    return {"text": text}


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
