"""
Accès SQLite (sans serveur, fichier local). Les contenus de notes sont chiffrés via crypto.
"""
import datetime
import pathlib
import sqlite3

from crypto import decrypt, encrypt, encrypt_bytes

BASE = pathlib.Path(__file__).parent
DATA_DIR = BASE / "data"
DB_PATH = DATA_DIR / "vortho.db"
SCHEMA = BASE / "schema.sql"


def get_conn() -> sqlite3.Connection:
    DATA_DIR.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    with get_conn() as c:
        c.executescript(SCHEMA.read_text(encoding="utf-8"))


def _now() -> str:
    return datetime.datetime.now().isoformat(timespec="seconds")


# --- Patients ---
def list_patients() -> list[dict]:
    with get_conn() as c:
        rows = c.execute(
            "SELECT * FROM patients WHERE archive=0 ORDER BY nom, prenom"
        ).fetchall()
        return [dict(r) for r in rows]


def get_patient(pid: int) -> dict | None:
    with get_conn() as c:
        r = c.execute("SELECT * FROM patients WHERE id=?", (pid,)).fetchone()
        return dict(r) if r else None


def create_patient(p: dict) -> dict:
    with get_conn() as c:
        cur = c.execute(
            "INSERT INTO patients(prenom,nom,date_naissance,notes_admin,cree_le) "
            "VALUES(?,?,?,?,?)",
            (p["prenom"], p["nom"], p.get("date_naissance", ""),
             p.get("notes_admin", ""), _now()),
        )
        pid = cur.lastrowid
    return get_patient(pid)


# --- Sessions ---
def list_sessions(pid: int) -> list[dict]:
    with get_conn() as c:
        rows = c.execute(
            "SELECT * FROM sessions WHERE patient_id=? ORDER BY date_session DESC", (pid,)
        ).fetchall()
        return [dict(r) for r in rows]


def create_session(patient_id: int, type_: str) -> dict:
    with get_conn() as c:
        cur = c.execute(
            "INSERT INTO sessions(patient_id,type,date_session) VALUES(?,?,?)",
            (patient_id, type_, _now()),
        )
        r = c.execute("SELECT * FROM sessions WHERE id=?", (cur.lastrowid,)).fetchone()
        return dict(r)


# --- Notes (contenus chiffrés au repos) ---
def _note_row(r: sqlite3.Row) -> dict:
    d = dict(r)
    d["contenu_brut"] = decrypt(d.get("contenu_brut", ""))
    d["contenu_formate"] = decrypt(d.get("contenu_formate", ""))
    return d


def list_notes(sid: int) -> list[dict]:
    with get_conn() as c:
        rows = c.execute(
            "SELECT * FROM notes WHERE session_id=? ORDER BY cree_le", (sid,)
        ).fetchall()
        return [_note_row(r) for r in rows]


def create_note(n: dict) -> dict:
    with get_conn() as c:
        cur = c.execute(
            "INSERT INTO notes(session_id,source,contenu_brut,contenu_formate,template,cree_le) "
            "VALUES(?,?,?,?,?,?)",
            (n["session_id"], n.get("source", "texte"),
             encrypt(n.get("contenu_brut", "")), encrypt(n.get("contenu_formate", "")),
             n.get("template", ""), _now()),
        )
        r = c.execute("SELECT * FROM notes WHERE id=?", (cur.lastrowid,)).fetchone()
        return _note_row(r)


def update_note(note_id: int, contenu_formate: str) -> dict | None:
    with get_conn() as c:
        c.execute("UPDATE notes SET contenu_formate=? WHERE id=?",
                  (encrypt(contenu_formate), note_id))
        r = c.execute("SELECT * FROM notes WHERE id=?", (note_id,)).fetchone()
        return _note_row(r) if r else None


# --- Templates/prompts personnalisés ---
def list_custom_templates() -> list[dict]:
    with get_conn() as c:
        rows = c.execute("SELECT * FROM custom_templates ORDER BY label").fetchall()
        return [dict(r) for r in rows]


def create_custom_template(label: str, gabarit: str) -> dict:
    with get_conn() as c:
        cur = c.execute(
            "INSERT INTO custom_templates(label,gabarit,cree_le) VALUES(?,?,?)",
            (label, gabarit, _now()),
        )
        r = c.execute("SELECT * FROM custom_templates WHERE id=?", (cur.lastrowid,)).fetchone()
        return dict(r)


def delete_custom_template(tid: int) -> None:
    with get_conn() as c:
        c.execute("DELETE FROM custom_templates WHERE id=?", (tid,))


# --- Documents (OCR) ---
DOCS_DIR = DATA_DIR / "documents"


def _doc_row(r) -> dict:
    d = dict(r)
    d["texte_extrait"] = decrypt(d.get("texte_extrait", ""))
    return d


def list_documents(pid: int) -> list[dict]:
    with get_conn() as c:
        rows = c.execute(
            "SELECT * FROM documents WHERE patient_id=? ORDER BY importe_le DESC", (pid,)
        ).fetchall()
        return [_doc_row(r) for r in rows]


def create_document(pid: int, nom_fichier: str, type_mime: str,
                    texte_extrait: str, methode: str, original: bytes) -> dict:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    with get_conn() as c:
        cur = c.execute(
            "INSERT INTO documents(patient_id,nom_fichier,type_mime,texte_extrait,methode,importe_le) "
            "VALUES(?,?,?,?,?,?)",
            (pid, nom_fichier, type_mime, encrypt(texte_extrait), methode, _now()),
        )
        did = cur.lastrowid
        (DOCS_DIR / f"{did}.enc").write_bytes(encrypt_bytes(original))
        r = c.execute("SELECT * FROM documents WHERE id=?", (did,)).fetchone()
        return _doc_row(r)


def delete_document(did: int) -> None:
    with get_conn() as c:
        c.execute("DELETE FROM documents WHERE id=?", (did,))
    try:
        (DOCS_DIR / f"{did}.enc").unlink()
    except OSError:
        pass
