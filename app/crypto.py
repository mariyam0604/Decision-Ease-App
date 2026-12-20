"""Encryption for sensitive personal data (allergies, halal and vegetarian choices).

Values are encrypted with Fernet (AES-128-CBC + HMAC) before they reach the database, so a copy
of the database alone reveals nothing. The key lives in the server's environment, not in the database.

Keys, in order of preference:
  DATA_ENCRYPTION_KEY   one or more Fernet keys, comma separated. The FIRST encrypts, all can decrypt,
                        which makes key rotation possible (put the new key first, keep the old one).
  (not set)             a key derived from SECRET_KEY. Fine to start with, but changing SECRET_KEY
                        would make saved profiles unreadable, so set DATA_ENCRYPTION_KEY in production.
"""
import base64
import json

from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF


class UnreadableData(Exception):
    """Stored data could not be decrypted (wrong key or damaged)."""


def _derive_key(secret: str) -> bytes:
    raw = HKDF(algorithm=hashes.SHA256(), length=32, salt=None,
               info=b"decision-ease data encryption v1").derive(secret.encode())
    return base64.urlsafe_b64encode(raw)


def init_app(app) -> None:
    configured = [k.strip() for k in (app.config.get("DATA_ENCRYPTION_KEY") or "").split(",") if k.strip()]
    keys = [k.encode() for k in configured] or [_derive_key(app.config["SECRET_KEY"])]
    try:
        app.extensions["fernet"] = MultiFernet([Fernet(k) for k in keys])
    except ValueError as exc:
        raise RuntimeError(
            "DATA_ENCRYPTION_KEY is not a valid key. Generate one with: "
            'python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"'
        ) from exc


def _fernet():
    from flask import current_app
    return current_app.extensions["fernet"]


def encrypt_json(value) -> str:
    return _fernet().encrypt(json.dumps(value, separators=(",", ":")).encode()).decode()


def decrypt_json(token: str):
    try:
        return json.loads(_fernet().decrypt(token.encode()))
    except (InvalidToken, ValueError) as exc:
        raise UnreadableData("could not decrypt stored data") from exc
