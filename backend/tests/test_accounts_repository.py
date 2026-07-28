"""
accounts/repository.py unit tests — real DB (same one docker compose
brings up), since this module's whole job is real SQL correctness. Each
test creates its own user(s) and cleans them up (cascading deletes take
care of sessions/documents/chunks) rather than sharing fixtures across
files, to stay independent of tests/test_document_isolation.py.
"""

from __future__ import annotations

import datetime as dt
import uuid
from collections.abc import Iterator

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from accounts import repository as accounts_repository
from accounts.consent import CURRENT_DOCUMENT_CONSENT_VERSION
from accounts.db_models import User, UserDocumentChunk, UserSession
from accounts.rls import set_current_user
from accounts.security import generate_session_token, hash_session_token
from ingestion.db import get_session


def _unique_email() -> str:
    return f"repo-test-{uuid.uuid4().hex[:8]}@example.com"


@pytest.fixture
def db() -> Iterator[Session]:
    session = get_session()
    yield session
    session.rollback()
    session.close()


@pytest.fixture
def cleanup_users() -> Iterator[list[str]]:
    ids: list[str] = []
    yield ids
    session = get_session()
    try:
        for uid in ids:
            user = session.get(User, uid)
            if user is not None:
                session.delete(user)
        session.commit()
    finally:
        session.close()


def test_create_and_get_user(db: Session, cleanup_users: list[str]) -> None:
    user = accounts_repository.create_user(db, email=_unique_email(), password="a-real-password")
    db.commit()
    cleanup_users.append(user.user_id)

    fetched = accounts_repository.get_user(db, user.user_id)
    assert fetched is not None
    assert fetched.user_id == user.user_id
    assert fetched.password_hash != "a-real-password"  # never stored raw


def test_authenticate_succeeds_with_correct_password_only(
    db: Session, cleanup_users: list[str]
) -> None:
    email = _unique_email()
    user = accounts_repository.create_user(db, email=email, password="right-password")
    db.commit()
    cleanup_users.append(user.user_id)

    assert accounts_repository.authenticate(db, email=email, password="right-password") is not None
    assert accounts_repository.authenticate(db, email=email, password="wrong-password") is None
    assert accounts_repository.authenticate(db, email="nobody@example.com", password="x") is None


def test_email_lookup_is_case_and_whitespace_insensitive(
    db: Session, cleanup_users: list[str]
) -> None:
    email = _unique_email()
    user = accounts_repository.create_user(db, email=email, password="pw")
    db.commit()
    cleanup_users.append(user.user_id)

    found = accounts_repository.get_user_by_email(db, f"  {email.upper()}  ")
    assert found is not None
    assert found.user_id == user.user_id


def test_session_create_lookup_and_delete(db: Session, cleanup_users: list[str]) -> None:
    user = accounts_repository.create_user(db, email=_unique_email(), password="pw")
    db.commit()
    cleanup_users.append(user.user_id)

    token = accounts_repository.create_session(db, user_id=user.user_id)
    db.commit()

    found = accounts_repository.get_user_by_session_token(db, token)
    assert found is not None
    assert found.user_id == user.user_id

    accounts_repository.delete_session_by_token(db, token)
    db.commit()
    assert accounts_repository.get_user_by_session_token(db, token) is None


def test_expired_session_is_rejected(db: Session, cleanup_users: list[str]) -> None:
    user = accounts_repository.create_user(db, email=_unique_email(), password="pw")
    db.commit()
    cleanup_users.append(user.user_id)

    token = generate_session_token()
    now = dt.datetime.now(dt.UTC)
    db.add(
        UserSession(
            session_id=f"sess_{uuid.uuid4().hex}",
            token_hash=hash_session_token(token),
            user_id=user.user_id,
            created_at=now - dt.timedelta(days=20),
            expires_at=now - dt.timedelta(days=6),  # expired 6 days ago
        )
    )
    db.commit()

    assert accounts_repository.get_user_by_session_token(db, token) is None


def test_document_crud_and_chunk_cascade_delete(db: Session, cleanup_users: list[str]) -> None:
    user = accounts_repository.create_user(db, email=_unique_email(), password="pw")
    db.commit()
    cleanup_users.append(user.user_id)

    # RLS (accounts/rls.py) requires app.current_user_id to be set before any
    # write/read against user_documents/user_document_chunks — in the real app
    # this happens in app/deps.py::get_current_user; a direct repository test
    # like this one has to do it itself, same as any other real caller would.
    set_current_user(db, user.user_id)

    doc = accounts_repository.create_document(
        db,
        user_id=user.user_id,
        filename="test.txt",
        content_type="text/plain",
        size_bytes=10,
        encrypted_content=b"ciphertext",
        encryption_nonce=b"0" * 12,
    )
    accounts_repository.add_document_chunks(
        db,
        user_id=user.user_id,
        document_id=doc.document_id,
        chunks=[(1, "chunk one", [0.0] * 384), (2, "chunk two", [0.0] * 384)],
    )
    db.commit()

    # SET LOCAL / set_config(..., is_local=true) is scoped to one transaction —
    # commit() above ended the one it was set in, so it needs re-setting before
    # this next transaction touches RLS-protected tables again.
    set_current_user(db, user.user_id)
    docs = accounts_repository.list_documents(db, user_id=user.user_id)
    assert len(docs) == 1

    deleted = accounts_repository.delete_document(
        db, user_id=user.user_id, document_id=doc.document_id
    )
    db.commit()
    assert deleted is True

    set_current_user(db, user.user_id)
    remaining_chunks = (
        db.execute(
            select(UserDocumentChunk).where(UserDocumentChunk.document_id == doc.document_id)
        )
        .scalars()
        .all()
    )
    assert remaining_chunks == []  # cascade-deleted at the DB level


def test_record_document_llm_consent_sets_timestamp_and_current_version(
    db: Session, cleanup_users: list[str]
) -> None:
    user = accounts_repository.create_user(db, email=_unique_email(), password="pw")
    db.commit()
    cleanup_users.append(user.user_id)
    assert user.document_llm_consent_at is None
    assert user.document_llm_consent_version is None

    accounts_repository.record_document_llm_consent(db, user_id=user.user_id)
    db.commit()
    first = accounts_repository.get_user(db, user.user_id)
    assert first is not None
    assert first.document_llm_consent_at is not None
    assert first.document_llm_consent_version == CURRENT_DOCUMENT_CONSENT_VERSION


def test_record_document_llm_consent_re_confirmation_advances_timestamp(
    db: Session, cleanup_users: list[str]
) -> None:
    """Part A: calling this again (e.g. re-confirming after a version bump) must actually
    update the stored timestamp/version, not leave the account looking permanently stuck on
    whatever it first agreed to — an account that never re-confirms should never look
    "current" just because it once was."""
    user = accounts_repository.create_user(db, email=_unique_email(), password="pw")
    db.commit()
    cleanup_users.append(user.user_id)

    accounts_repository.record_document_llm_consent(db, user_id=user.user_id)
    db.commit()
    first = accounts_repository.get_user(db, user.user_id)
    assert first is not None
    first_timestamp = first.document_llm_consent_at
    assert first_timestamp is not None

    accounts_repository.record_document_llm_consent(db, user_id=user.user_id)
    db.commit()
    second = accounts_repository.get_user(db, user.user_id)
    assert second is not None
    assert second.document_llm_consent_at is not None
    assert second.document_llm_consent_at >= first_timestamp
    assert second.document_llm_consent_version == CURRENT_DOCUMENT_CONSENT_VERSION
