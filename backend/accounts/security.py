"""
Password hashing, session tokens, and document encryption. No custom
crypto anywhere: Argon2id via `argon2-cffi` (password hashing — current
OWASP-recommended default, memory-hard, resists GPU/ASIC cracking far
better than bcrypt), the stdlib `secrets` module (session tokens), and
AES-256-GCM via `cryptography` (document encryption at rest) — three
maintained, audited libraries, not hand-rolled algorithms.

.env loading mirrors generation/providers.py's `_load_dotenv_once()` /
`require_env()` pattern exactly, rather than importing app.config —
keeps this module self-contained the same way providers.py is, and
avoids a backwards dependency from accounts/ (used by both app/ and
generation/) onto app/.
"""

from __future__ import annotations

import base64
import hashlib
import os
import secrets
from pathlib import Path

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_password_hasher = PasswordHasher()

SESSION_TOKEN_BYTES = 32
NONCE_BYTES = 12
"""Standard AES-GCM nonce size."""


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False


def generate_session_token() -> str:
    return secrets.token_urlsafe(SESSION_TOKEN_BYTES)


def hash_session_token(token: str) -> str:
    """
    Not a slow password-hashing algorithm on purpose: this is a
    high-entropy random token (32 bytes from `secrets`), not a
    low-entropy user-chosen secret. The threat model here is "don't
    store the raw usable token in the DB" (so a DB leak alone can't
    hijack sessions), not "resist brute force of a guessable value" — a
    fast, deterministic hash for exact-match lookup is correct, the same
    reasoning applied to API-key-style tokens generally.
    """
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


_ENV_LOADED = False


def _load_dotenv_once() -> None:
    global _ENV_LOADED
    if _ENV_LOADED:
        return
    env_path = Path(__file__).parent.parent / ".env"
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                key, _, value = line.partition("=")
                os.environ.setdefault(key.strip(), value.strip())
    _ENV_LOADED = True


class MissingEncryptionKeyError(RuntimeError):
    pass


def _load_encryption_key() -> bytes:
    _load_dotenv_once()
    raw = os.environ.get("DOCUMENT_ENCRYPTION_KEY")
    if not raw:
        raise MissingEncryptionKeyError(
            "DOCUMENT_ENCRYPTION_KEY is not set. Document upload/retrieval cannot proceed "
            "without it — see backend/.env.example for what's needed, and backend/.env for "
            "where the real value goes (gitignored, never commit it)."
        )
    key = base64.b64decode(raw)
    if len(key) != 32:
        raise MissingEncryptionKeyError(
            "DOCUMENT_ENCRYPTION_KEY must decode (base64) to exactly 32 bytes for AES-256."
        )
    return key


def encrypt_document(plaintext: bytes) -> tuple[bytes, bytes]:
    """Returns (ciphertext, nonce). A fresh random nonce every call — required for
    AES-GCM's security guarantee; reusing a nonce with the same key breaks it."""
    key = _load_encryption_key()
    nonce = os.urandom(NONCE_BYTES)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, None)
    return ciphertext, nonce


def decrypt_document(ciphertext: bytes, nonce: bytes) -> bytes:
    key = _load_encryption_key()
    return AESGCM(key).decrypt(nonce, ciphertext, None)
