"""
Chiffrement au repos + déverrouillage par passphrase.

- La clé est dérivée (PBKDF2-SHA256) de la passphrase + un sel local persistant.
- Un fichier "verifier" (un plaintext connu, chiffré) permet de vérifier la passphrase
  sans jamais la stocker : au 1er déverrouillage il est créé (= définition de la
  passphrase), ensuite il sert à valider les saisies.
- La clé n'existe qu'en mémoire le temps de la session ; lock() l'efface.

Production (étape ultérieure) : sel/verifier dans le keychain OS via Tauri, et bascule
vers SQLCipher pour chiffrer toute la base (pas seulement les champs).
"""
import base64
import os
import pathlib

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

DATA_DIR = pathlib.Path(__file__).parent / "data"
SALT_FILE = DATA_DIR / ".salt"
VERIFIER_FILE = DATA_DIR / ".verifier"
_VERIFIER_PLAINTEXT = b"v-ortho-verifier-v1"

_fernet: Fernet | None = None


def _salt() -> bytes:
    DATA_DIR.mkdir(exist_ok=True)
    if SALT_FILE.exists():
        return SALT_FILE.read_bytes()
    salt = os.urandom(16)
    SALT_FILE.write_bytes(salt)
    return salt


def _derive(passphrase: str) -> bytes:
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=_salt(), iterations=200_000)
    return base64.urlsafe_b64encode(kdf.derive(passphrase.encode("utf-8")))


def is_initialized() -> bool:
    """True si une passphrase a déjà été définie (verifier présent)."""
    return VERIFIER_FILE.exists()


def is_unlocked() -> bool:
    return _fernet is not None


def unlock(passphrase: str) -> bool:
    """Déverrouille. Au tout 1er appel (pas de verifier), DÉFINIT la passphrase.
    Renvoie False si la passphrase est incorrecte."""
    global _fernet
    if not passphrase:
        return False
    candidate = Fernet(_derive(passphrase))
    if VERIFIER_FILE.exists():
        try:
            if candidate.decrypt(VERIFIER_FILE.read_bytes()) != _VERIFIER_PLAINTEXT:
                return False
        except InvalidToken:
            return False
    else:
        DATA_DIR.mkdir(exist_ok=True)
        VERIFIER_FILE.write_bytes(candidate.encrypt(_VERIFIER_PLAINTEXT))
    _fernet = candidate
    return True


def lock() -> None:
    global _fernet
    _fernet = None


def encrypt(text: str) -> str:
    if _fernet is None:
        raise RuntimeError("Base verrouillée")
    return _fernet.encrypt((text or "").encode("utf-8")).decode("ascii")


def decrypt(token: str) -> str:
    if _fernet is None:
        raise RuntimeError("Base verrouillée")
    if not token:
        return ""
    try:
        return _fernet.decrypt(token.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError):
        return ""


def encrypt_bytes(data: bytes) -> bytes:
    if _fernet is None:
        raise RuntimeError("Base verrouillée")
    return _fernet.encrypt(data)


def decrypt_bytes(token: bytes) -> bytes:
    if _fernet is None:
        raise RuntimeError("Base verrouillée")
    return _fernet.decrypt(token)
