"""Export d'une note Markdown en PDF — 100 % local, sans dependance native (fpdf2)."""
import os

import markdown as md
from fpdf import FPDF

# (regular, bold, italic, bold-italic) — polices Windows usuelles, full Unicode.
_FONT_SET = (
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/ariali.ttf",
    "C:/Windows/Fonts/arialbi.ttf",
)


def _new_pdf() -> tuple[FPDF, str]:
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()
    if all(os.path.exists(p) for p in _FONT_SET):
        reg, bold, ital, bi = _FONT_SET
        pdf.add_font("uni", "", reg)
        pdf.add_font("uni", "B", bold)
        pdf.add_font("uni", "I", ital)
        pdf.add_font("uni", "BI", bi)
        pdf.set_font("uni", size=11)
        return pdf, "uni"
    # Repli : police de base (latin-1, couvre le francais).
    pdf.set_font("Helvetica", size=11)
    return pdf, "Helvetica"


def note_to_pdf(markdown_text: str, title: str = "", patient: str = "", date: str = "") -> bytes:
    pdf, family = _new_pdf()

    header = " | ".join(
        x for x in [f"Patient : {patient}" if patient else "",
                    f"Date : {date}" if date else ""] if x
    )
    if header:
        pdf.set_font(family, "I", 9)
        pdf.cell(0, 6, header, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)
        pdf.set_font(family, "", 11)

    html = md.markdown(markdown_text or "", extensions=["tables", "sane_lists"])
    pdf.write_html(html)

    pdf.set_auto_page_break(False)  # evite un saut de page parasite pour le pied
    pdf.set_y(-14)
    pdf.set_font(family, "I", 8)
    pdf.cell(0, 6, "Document genere par V-Ortho - brouillon a valider par le praticien.", align="C")

    return bytes(pdf.output())
