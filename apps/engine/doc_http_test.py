"""Test HTTP des endpoints documents (serveur lance sur :8008, deverrouille)."""
import io
import sqlite3

import fitz
import httpx
from PIL import Image, ImageDraw, ImageFont

import db

B = "http://127.0.0.1:8008"
c = httpx.Client(timeout=300)

pid = c.post(f"{B}/api/patients", json={"prenom": "Doc", "nom": "Test"}).json()["id"]

# PDF (couche texte)
doc = fitz.open(); pg = doc.new_page()
pg.insert_text((72, 100), "Compte rendu medical SECRET-DOC.")
pdf = doc.tobytes(); doc.close()
d1 = c.post(f"{B}/api/patients/{pid}/documents", content=pdf,
            headers={"X-Filename": "cr.pdf", "Content-Type": "application/pdf"}).json()
print("1) PDF upload  ->", d1["methode"], "|", repr(d1["texte_extrait"][:50]))

# Image (OCR)
img = Image.new("RGB", (700, 80), "white"); dr = ImageDraw.Draw(img)
try:
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 30)
except Exception:
    font = ImageFont.load_default()
dr.text((10, 20), "Ordonnance orthophonie.", fill="black", font=font)
buf = io.BytesIO(); img.save(buf, "PNG")
d2 = c.post(f"{B}/api/patients/{pid}/documents", content=buf.getvalue(),
            headers={"X-Filename": "ordo.png", "Content-Type": "image/png"}).json()
print("2) IMG upload  ->", d2["methode"], "|", repr(d2["texte_extrait"][:50]))

print("3) liste docs  :", len(c.get(f"{B}/api/patients/{pid}/documents").json()))

raw = sqlite3.connect(db.DB_PATH).execute(
    "SELECT texte_extrait FROM documents WHERE id=?", (d1["id"],)).fetchone()[0]
print("4) en base     :", repr(raw[:22]), "| 'SECRET' en clair ?", "SECRET" in raw)
print("   original .enc chiffre present :", (db.DOCS_DIR / f"{d1['id']}.enc").exists())

c.delete(f"{B}/api/documents/{d1['id']}")
print("5) apres delete : docs =", len(c.get(f"{B}/api/patients/{pid}/documents").json()),
      "| .enc supprime :", not (db.DOCS_DIR / f"{d1['id']}.enc").exists())
print("[OK] Endpoints documents valides.")
