"""
SQLAlchemy models for user accounts, sessions, and personal document
storage. Shares `ingestion.db_models`'s `Base` (imported, not redefined)
so `ingestion.db.create_all_tables()`'s existing `Base.metadata.create_all()`
call picks these tables up automatically — matching this project's
established "no Alembic, tables created via SQLAlchemy metadata"
convention (see ingestion/db.py).

Isolation design (backend/docs/adr/0008-user-accounts-document-isolation.md):
`user_id` is denormalized directly onto `UserDocumentChunk`, not only
reachable via a join to `UserDocument` — this is deliberate, so every
retrieval query (accounts/repository.py, retrieval/personal.py) and the
Postgres RLS policy (accounts/rls.py) can filter `WHERE user_id = ...`
directly on the table being queried, never a joined one.
"""

from __future__ import annotations

import datetime as dt

from pgvector.sqlalchemy import Vector
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, LargeBinary, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ingestion.db_models import EMBEDDING_DIM, Base


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(String, primary_key=True)
    email: Mapped[str] = mapped_column(String, nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String, nullable=False)
    """Argon2id-encoded hash (accounts/security.py) — the salt lives inside this
    string already; no separate salt column is needed or correct to add."""
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    document_llm_consent_at: Mapped[dt.datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    """
    DPDP itemized consent (accounts/consent.py), distinct from
    generation/consent.py's per-query consent: set the first time this user
    confirms the document-upload consent notice, and reused for every later
    query/summarize/compare call rather than re-asked each time. NULL means
    never given — the account default is opt-out.
    """
    document_llm_consent_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    """
    Which version of the consent copy (accounts/consent.py's
    CURRENT_DOCUMENT_CONSENT_VERSION) the user actually saw when they
    confirmed. Added when the copy was broadened to explicitly name a
    second data flow (Feature #3 summarization sends the whole document,
    not just relevant excerpts) — a stored consent whose version is behind
    the current one no longer satisfies require_document_consent, even
    though document_llm_consent_at is non-NULL, so a user never gets
    silently treated as having agreed to a disclosure they never saw.
    NULL for any row written before this column existed, which is
    correctly always "behind" whatever CURRENT_DOCUMENT_CONSENT_VERSION is.
    """
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class UserSession(Base):
    __tablename__ = "sessions"

    session_id: Mapped[str] = mapped_column(String, primary_key=True)
    token_hash: Mapped[str] = mapped_column(String, nullable=False, unique=True, index=True)
    """sha256(raw opaque token) — the raw token only ever lives in the client's
    httpOnly cookie; a DB leak alone can't be used to hijack a session."""
    user_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class UserDocument(Base):
    __tablename__ = "user_documents"

    document_id: Mapped[str] = mapped_column(String, primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True
    )
    filename: Mapped[str] = mapped_column(String, nullable=False)
    """Original uploaded filename — display only, never used to build a storage path."""
    content_type: Mapped[str] = mapped_column(String, nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    """AES-256-GCM ciphertext (accounts/security.py) — the original file bytes are
    never written to disk or this column in plaintext."""
    encryption_nonce: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    is_parse_complete: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    uploaded_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    chunks: Mapped[list[UserDocumentChunk]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )


class UserDocumentChunk(Base):
    __tablename__ = "user_document_chunks"

    chunk_id: Mapped[str] = mapped_column(String, primary_key=True)
    document_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("user_documents.document_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True
    )
    """Denormalized from user_documents.user_id — see module docstring."""
    chunk_text: Mapped[str] = mapped_column(Text, nullable=False)
    """Plaintext, not encrypted — Postgres can't full-text-search or embed encrypted
    bytes. The original uploaded file is encrypted at rest; this extracted, chunked
    text is protected only by the isolation layers (repository + RLS), same tradeoff
    already accepted for the public statute chunks table."""
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    """Ordinal position within the document — arbitrary uploads have no section
    structure to anchor on, unlike ingestion/statute_parser.py's TOC-driven chunks."""
    embedding: Mapped[list[float] | None] = mapped_column(Vector(EMBEDDING_DIM), nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    document: Mapped[UserDocument] = relationship(back_populates="chunks")
