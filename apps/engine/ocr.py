"""
OCR / extraction de texte des documents importés (100 % local).

- PDF avec couche texte  -> PyMuPDF (aucun binaire externe).
- PDF scanné / images    -> Tesseract (pytesseract) avec le pack 'fra' local.

Dégradation gracieuse : si Tesseract est absent, les PDF texte fonctionnent ;
les images (ou PDF scannés) lèvent une erreur explicite d'installation.
"""
import io
import os
import pathlib
import shutil

import fitz  # PyMuPDF

TESSDATA_DIR = pathlib.Path(__file__).parent / "tessdata"
LANG = os.environ.get("OCR_LANG", "fra")
_MIN_PDF_TEXT = 20  # caractères/page en dessous desquels on considère la page "scannée"

_TESS_DEFAULT = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


def find_tesseract() -> str | None:
    return shutil.which("tesseract") or (_TESS_DEFAULT if os.path.exists(_TESS_DEFAULT) else None)


def _ocr_image(img) -> str:
    import pytesseract
    exe = find_tesseract()
    if not exe:
        raise RuntimeError(
            "Tesseract n'est pas installé. Installez-le : "
            "winget install UB-Mannheim.TesseractOCR"
        )
    pytesseract.pytesseract.tesseract_cmd = exe
    # Pointe Tesseract vers notre pack de langues local (évite tout souci de quoting).
    if (TESSDATA_DIR / f"{LANG}.traineddata").exists():
        os.environ["TESSDATA_PREFIX"] = str(TESSDATA_DIR)
    return pytesseract.image_to_string(img, lang=LANG).strip()


def _extract_pdf(data: bytes) -> dict:
    doc = fitz.open(stream=data, filetype="pdf")
    parts: list[str] = []
    scanned_pages: list[int] = []
    for i, page in enumerate(doc):
        t = page.get_text().strip()
        if len(t) >= _MIN_PDF_TEXT:
            parts.append(t)
        else:
            scanned_pages.append(i)

    method = "pdf-text"
    if scanned_pages:
        if find_tesseract():
            from PIL import Image
            for i in scanned_pages:
                pix = doc[i].get_pixmap(dpi=200)
                img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                ocr_text = _ocr_image(img)
                if ocr_text:
                    parts.append(ocr_text)
            method = "ocr" if not any(parts[:-len(scanned_pages)]) else "mixte"
        elif not parts:
            doc.close()
            raise RuntimeError(
                "PDF scanné (sans couche texte) et Tesseract absent. "
                "Installez Tesseract pour l'OCR : winget install UB-Mannheim.TesseractOCR"
            )
    doc.close()
    return {
        "text": "\n\n".join(p for p in parts if p).strip(),
        "method": method,
        "ocr_available": find_tesseract() is not None,
    }


def extract_text(data: bytes, filename: str) -> dict:
    """Retourne {'text', 'method', 'ocr_available'}."""
    ext = pathlib.Path(filename).suffix.lower()
    if ext == ".pdf":
        return _extract_pdf(data)
    from PIL import Image
    img = Image.open(io.BytesIO(data))
    return {"text": _ocr_image(img), "method": "ocr", "ocr_available": True}
