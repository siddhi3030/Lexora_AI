import base64
import os

import pytest

from accounts.security import (
    MissingEncryptionKeyError,
    decrypt_document,
    encrypt_document,
    generate_session_token,
    hash_password,
    hash_session_token,
    verify_password,
)


@pytest.fixture(autouse=True)
def _no_dotenv_side_effects(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    `accounts.security._load_dotenv_once()` sets a module-level `_ENV_LOADED`
    flag that's permanent for the whole pytest process, not per-test — a
    real bug found writing these tests: without this fixture, whichever
    test here happens to run first triggers a real read of backend/.env,
    permanently marks `_ENV_LOADED = True`, and then `monkeypatch.setenv`'s
    teardown strips `DOCUMENT_ENCRYPTION_KEY` back to "unset" for every
    later test in the whole session (including tests/test_document_isolation.py),
    since `_load_dotenv_once()` never runs again to restore it from the
    real .env file. Forcing `_ENV_LOADED = True` here, reverted by
    monkeypatch at each test's teardown like everything else in this
    fixture, keeps every test in this file from ever touching that global
    or the real .env file at all.
    """
    monkeypatch.setattr("accounts.security._ENV_LOADED", True)


def test_password_hash_is_argon2_and_verifies_correctly() -> None:
    hashed = hash_password("correct horse battery staple")
    assert hashed.startswith("$argon2id$")
    assert verify_password("correct horse battery staple", hashed) is True
    assert verify_password("wrong password", hashed) is False


def test_password_hash_is_salted_differently_each_time() -> None:
    a = hash_password("same password")
    b = hash_password("same password")
    assert a != b  # different salt embedded each time, even for the same input


def test_session_token_is_high_entropy_and_hash_is_deterministic() -> None:
    token = generate_session_token()
    assert len(token) >= 32
    assert hash_session_token(token) == hash_session_token(token)
    assert hash_session_token(token) != hash_session_token(generate_session_token())


def test_encrypt_decrypt_document_roundtrips(monkeypatch: pytest.MonkeyPatch) -> None:
    key = base64.b64encode(os.urandom(32)).decode()
    monkeypatch.setenv("DOCUMENT_ENCRYPTION_KEY", key)
    plaintext = b"This is the real content of a personal document."

    ciphertext, nonce = encrypt_document(plaintext)
    assert ciphertext != plaintext
    assert decrypt_document(ciphertext, nonce) == plaintext


def test_encrypt_document_uses_a_fresh_nonce_every_call(monkeypatch: pytest.MonkeyPatch) -> None:
    key = base64.b64encode(os.urandom(32)).decode()
    monkeypatch.setenv("DOCUMENT_ENCRYPTION_KEY", key)
    _, nonce_a = encrypt_document(b"same plaintext")
    _, nonce_b = encrypt_document(b"same plaintext")
    assert nonce_a != nonce_b


def test_missing_encryption_key_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DOCUMENT_ENCRYPTION_KEY", raising=False)
    with pytest.raises(MissingEncryptionKeyError):
        encrypt_document(b"anything")


def test_wrong_length_encryption_key_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DOCUMENT_ENCRYPTION_KEY", base64.b64encode(b"too-short").decode())
    with pytest.raises(MissingEncryptionKeyError):
        encrypt_document(b"anything")
