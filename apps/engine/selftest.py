"""Self-test : CRUD + preuve du chiffrement au repos (sans serveur)."""
import sqlite3

import crypto
import db

db.init_db()
crypto.unlock("selftest-passphrase")  # déverrouille (définit la passphrase au 1er run)
p = db.create_patient({"prenom": "Lucas", "nom": "M."})
s = db.create_session(p["id"], "seance")
n = db.create_note({
    "session_id": s["id"], "source": "texte",
    "contenu_brut": "texte brut SECRET-CLINIQUE",
    "contenu_formate": "## Note\n- diagnostic SECRET-CLINIQUE",
    "template": "seance",
})

print("[OK] patient :", p["id"], p["nom"], p["prenom"])
print("[OK] session :", s["id"], s["type"])
print("[OK] note (déchiffrée à la lecture) :", repr(n["contenu_formate"][:40]))

raw = sqlite3.connect(db.DB_PATH).execute(
    "SELECT contenu_formate FROM notes WHERE id=?", (n["id"],)
).fetchone()[0]
print("[..] même champ AU REPOS dans la DB     :", repr(raw[:40]))
assert "SECRET" not in raw, "ECHEC : contenu en clair dans la base !"
print("[OK] Chiffrement au repos vérifié : aucun texte clinique en clair dans le fichier .db")
