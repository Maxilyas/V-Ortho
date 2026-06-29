"""
Chiffrement au repos des contenus sensibles (notes).

Squelette : clé dérivée (PBKDF2-SHA256) d'une passphrase + sel persistant local.
- Passphrase via la variable d'env VORTHO_PASSPHRASE.
- ⚠️ Sans passphrase, une clé de DEV (non sûre) est utilisée -> avertissement.

Production (étape ultérieure) : passphrase saisie au déverrouillage, sel + vérif dans
le keychain OS (via Tauri), et idéalement bascule vers SQLCipher (chiffrement de toute
la base, pas seulement des champs).
"""
import base64
import os
import pathlib
import sys

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

DATA_DIR = pathlib.Path(__file__).parent / "data"
SALT_FILE = DATA_DIR / ".salt"


def _derive_key() -> bytes:
    DATA_DIR.mkdir(exist_ok=True)
    if SALT_FILE.exists():
        salt = SALT_FILE.read_bytes()
    else:
        salt = os.urandom(16)
        SALT_FILE.write_bytes(salt)

    passphrase = os.environ.get("VORTHO_PASSPHRASE")
    if not passphrase:
        print("[crypto] ⚠️  VORTHO_PASSPHRASE non défini -> clé de DEV non sécurisée.",
              file=sys.stderr)
        passphrase = "dev-insecure-passphrase"

    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=200_000)
    return base64.urlsafe_b64encode(kdf.derive(passphrase.encode("utf-8")))


_fernet = Fernet(_derive_key())


def encrypt(text: str) -> str:
    return _fernet.encrypt((text or "").encode("utf-8")).decode("ascii")


def decrypt(token: str) -> str:
    if not token:
        return ""
    try:
        return _fernet.decrypt(token.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError):
        return ""  # passphrase changée / donnée corrompue
