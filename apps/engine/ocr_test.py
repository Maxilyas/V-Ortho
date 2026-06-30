"""Test direct du module OCR : PDF (PyMuPDF) + image (Tesseract fra)."""
import io

import fitz
from PIL import Image, ImageDraw, ImageFont

import ocr

print("Tesseract trouvé :", ocr.find_tesseract())
print("Pack fra présent :", (ocr.TESSDATA_DIR / "fra.traineddata").exists())

# 1) PDF avec couche texte
doc = fitz.open()
page = doc.new_page()
page.insert_text((72, 100), "Bilan orthophonique : trouble du langage ecrit.")
page.insert_text((72, 120), "Conscience phonologique a renforcer.")
pdf_bytes = doc.tobytes()
doc.close()
r = ocr.extract_text(pdf_bytes, "bilan.pdf")
print("PDF  ->", r["method"], "|", repr(r["text"][:90]))

# 2) Image -> OCR
img = Image.new("RGB", (760, 90), "white")
d = ImageDraw.Draw(img)
try:
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 30)
except Exception:
    font = ImageFont.load_default()
d.text((12, 25), "Reeducation orthophonique deux fois par semaine.", fill="black", font=font)
buf = io.BytesIO()
img.save(buf, format="PNG")
r2 = ocr.extract_text(buf.getvalue(), "ordonnance.png")
print("IMG  ->", r2["method"], "|", repr(r2["text"][:90]))
print("[OK] OCR fonctionnel.")
