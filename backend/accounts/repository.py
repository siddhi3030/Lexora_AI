"""
The ONLY code allowed to query users / sessions / user_documents /
user_document_chunks directly. This is Layer 1 of the two-layer isolation
design (Layer 2 is Postgres RLS, accounts/rls.py): every function that
touches a per-user table takes `user_id` as a MANDATORY KEYWORD-ONLY
argument (the `*` in each signature below). Calling e.g.
`get_document(session, document_id=x)` without `user_id` is a `TypeError`
at the call site, not a silent full-table scan — no router or service
code queries these tables any other way, ever.

Every document/chunk function also calls `set_current_user(session,
user_id)` as its first action — Layer 2 (RLS) is applied automatically by
calling these functions correctly, not left as a separate step a caller
has to remember. `app/deps.py::get_current_user` also sets it, earlier,
for the same request; calling `set_config` twice with the same value
within one transaction is harmless, and the redundancy means these
functions are correctly RLS-scoped even if ever called somewhere that
isn't behind that FastAPI dependency (a script, a test, a future CLI).
"""

from __future__ import annotations

import datetime as dt
import uuid

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from accounts.consent import CURRENT_DOCUMENT_CONSENT_VERSION
from accounts.db_models import User, UserDocument, UserDocumentChunk, UserSession
from accounts.rls import set_current_user
from accounts.security import (
    generate_session_token,
    hash_password,
    hash_session_token,
    verify_password,
)

SESSION_LIFETIME = dt.timedelta(days=14)


# ---- users ----------------------------------------------------------------


def create_user(session: Session, *, email: str, password: str) -> User:
    user = User(
        user_id=f"user_{uuid.uuid4().hex}",
        email=email.lower().strip(),
        password_hash=hash_password(password),
        is_active=True,
        created_at=dt.datetime.now(dt.UTC),
    )
    session.add(user)
    session.flush()
    return user


def get_user_by_email(session: Session, email: str) -> User | None:
    return session.execute(
        select(User).where(User.email == email.lower().strip())
    ).scalar_one_or_none()


def get_user(session: Session, user_id: str) -> User | None:
    return session.get(User, user_id)


def authenticate(session: Session, *, email: str, password: str) -> User | None:
    user = get_user_by_email(session, email)
    if user is None or not user.is_active:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def record_document_llm_consent(session: Session, *, user_id: str) -> None:
    """Always overwrites both fields, not just when unset — a user re-confirming after a
    CURRENT_DOCUMENT_CONSENT_VERSION bump (accounts/consent.py) must have their stored
    version actually advance, or they'd be asked to re-confirm on every single call forever."""
    user = get_user(session, user_id)
    if user is not None:
        user.document_llm_consent_at = dt.datetime.now(dt.UTC)
        user.document_llm_consent_version = CURRENT_DOCUMENT_CONSENT_VERSION


# ---- sessions ---------------------------------------------------------------


def create_session(session: Session, *, user_id: str) -> str:
    """Returns the raw token — handed to the caller exactly once, to set the cookie.
    Only sha256(token) is ever persisted."""
    token = generate_session_token()
    now = dt.datetime.now(dt.UTC)
    session.add(
        UserSession(
            session_id=f"sess_{uuid.uuid4().hex}",
            token_hash=hash_session_token(token),
            user_id=user_id,
            created_at=now,
            expires_at=now + SESSION_LIFETIME,
        )
    )
    session.flush()
    return token


def get_user_by_session_token(session: Session, token: str) -> User | None:
    token_hash = hash_session_token(token)
    row = session.execute(
        select(UserSession).where(UserSession.token_hash == token_hash)
    ).scalar_one_or_none()
    if row is None or row.expires_at < dt.datetime.now(dt.UTC):
        return None
    return get_user(session, row.user_id)


def delete_session_by_token(session: Session, token: str) -> None:
    token_hash = hash_session_token(token)
    session.execute(delete(UserSession).where(UserSession.token_hash == token_hash))


# ---- documents (user_id mandatory keyword-only on every function) -----------


def create_document(
    session: Session,
    *,
    user_id: str,
    filename: str,
    content_type: str,
    size_bytes: int,
    encrypted_content: bytes,
    encryption_nonce: bytes,
) -> UserDocument:
    set_current_user(session, user_id)
    doc = UserDocument(
        document_id=f"userdoc_{uuid.uuid4().hex}",
        user_id=user_id,
        filename=filename,
        content_type=content_type,
        size_bytes=size_bytes,
        content=encrypted_content,
        encryption_nonce=encryption_nonce,
        is_parse_complete=False,
        uploaded_at=dt.datetime.now(dt.UTC),
    )
    session.add(doc)
    session.flush()
    return doc


def get_document(session: Session, *, user_id: str, document_id: str) -> UserDocument | None:
    set_current_user(session, user_id)
    return session.execute(
        select(UserDocument).where(
            UserDocument.user_id == user_id,
            UserDocument.document_id == document_id,
        )
    ).scalar_one_or_none()


def list_documents(session: Session, *, user_id: str) -> list[UserDocument]:
    set_current_user(session, user_id)
    return list(
        session.execute(
            select(UserDocument)
            .where(UserDocument.user_id == user_id)
            .order_by(UserDocument.uploaded_at.desc())
        ).scalars()
    )


def delete_document(session: Session, *, user_id: str, document_id: str) -> bool:
    """Chunks cascade-delete at the DB level (FK ondelete=CASCADE) — no separate call needed."""
    set_current_user(session, user_id)
    doc = get_document(session, user_id=user_id, document_id=document_id)
    if doc is None:
        return False
    session.delete(doc)
    return True


def mark_parse_complete(session: Session, *, user_id: str, document_id: str) -> None:
    set_current_user(session, user_id)
    doc = get_document(session, user_id=user_id, document_id=document_id)
    if doc is not None:
        doc.is_parse_complete = True


def add_document_chunks(
    session: Session,
    *,
    user_id: str,
    document_id: str,
    chunks: list[tuple[int, str, list[float]]],
) -> list[UserDocumentChunk]:
    """`chunks`: list of (chunk_index, chunk_text, embedding)."""
    set_current_user(session, user_id)
    rows = [
        UserDocumentChunk(
            chunk_id=f"userchunk_{uuid.uuid4().hex}",
            document_id=document_id,
            user_id=user_id,
            chunk_text=text,
            chunk_index=idx,
            embedding=embedding,
            created_at=dt.datetime.now(dt.UTC),
        )
        for idx, text, embedding in chunks
    ]
    session.add_all(rows)
    session.flush()
    return rows
