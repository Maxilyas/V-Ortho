"""Test direct de la generation PDF (accents + markdown)."""
import fitz

import pdf_export

note = (
    "## Compte-rendu de séance\n\n"
    "- **Patient :** Lucas M.\n"
    "- **Objectif travaillé :** conscience phonologique\n"
    "- **Observations :** découpe les syllabes ; difficulté à 3 syllabes.\n\n"
    "Texte libre avec accents é è à ç ù — et tiret cadratin, pour valider l'Unicode."
)
data = pdf_export.note_to_pdf(note, patient="Lucas M.", date="30/06/2026")
print("taille:", len(data), "| entete:", data[:5])
assert data[:4] == b"%PDF", "ce n'est pas un PDF"

doc = fitz.open(stream=data, filetype="pdf")
print("pages:", doc.page_count)
print("texte extrait:", repr(doc[0].get_text()[:170]))
doc.close()
print("[OK] PDF genere et relisible.")
