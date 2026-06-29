"""Test HTTP des nouvelles fonctionnalités (serveur lancé sur :8008, déverrouillé)."""
import io
import math
import struct
import wave

import httpx

B = "http://127.0.0.1:8008"
c = httpx.Client(timeout=300)

print("1) templates prédéfinis :", [t["label"] for t in c.get(f"{B}/api/templates").json()])

created = c.post(f"{B}/api/templates", json={
    "label": "Résumé 3 points", "gabarit": "Résume le texte en 3 puces concises."}).json()
print("2) template custom créé :", created["id"], created["label"])
print("   templates après      :", [t["label"] for t in c.get(f"{B}/api/templates").json()])

f = c.post(f"{B}/api/format", json={
    "gabarit": "Résume en 3 puces.", "template": "adhoc",
    "text": "on a travaillé les praxies, c'était bien, il progresse sur le souffle"}).json()
print("3) format (prompt libre) :", repr(f["note"][:70]))

p = c.post(f"{B}/api/patients", json={"prenom": "Edi", "nom": "Test"}).json()
s = c.post(f"{B}/api/sessions", json={"patient_id": p["id"], "type": "seance"}).json()
n = c.post(f"{B}/api/notes", json={"session_id": s["id"], "contenu_formate": "original"}).json()
u = c.put(f"{B}/api/notes/{n['id']}", json={"contenu_formate": "## Édité\n- modifié"}).json()
print("4) note éditée -> :", repr(u["contenu_formate"]))

# WAV synthétique (sinus) : valide le décodage + le pipeline (texte probablement vide)
buf = io.BytesIO()
w = wave.open(buf, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
w.writeframes(b"".join(struct.pack("<h", int(3000 * math.sin(2 * math.pi * 220 * i / 16000)))
                       for i in range(16000)))
w.close()
r = c.post(f"{B}/api/transcribe", content=buf.getvalue(), headers={"Content-Type": "audio/wav"})
print("5) /api/transcribe -> HTTP", r.status_code, "| texte :", repr(r.json().get("text")))

c.delete(f"{B}/api/templates/{created['id']}")
print("6) template custom supprimé. Templates :", [t["label"] for t in c.get(f"{B}/api/templates").json()])
print("[OK] Toutes les nouvelles fonctionnalités répondent.")
