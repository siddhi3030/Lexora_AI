"""
SQLAlchemy models for Feature #4 (multi-turn conversation). Shares
`ingestion.db_models`'s `Base` (imported, not redefined) — same
"no Alembic, tables created via SQLAlchemy metadata" convention as
`accounts.db_models`.

Isolation design: identical to accounts.db_models' User/UserDocument
pattern — `user_id` is denormalized directly onto `ConversationMessage`,
not only reachable via a join to `Conversation`, so every retrieval query
(conversations.repository) and the Postgres RLS policy
(accounts.rls._RLS_TABLES) can filter `WHERE user_id = ...` directly on
the table being queried, never a joined one. Same reasoning as
UserDocumentChunk's denormalized user_id — see that model's docstring.
"""

from __future__ import annotations

import datetime as dt

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ingestion.db_models import Base


class Conversation(Base):
    __tablename__ = "conversations"

    conversation_id: Mapped[str] = mapped_column(String, primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    messages: Mapped[list[ConversationMessage]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="ConversationMessage.created_at",
    )


class ConversationMessage(Base):
    __tablename__ = "conversation_messages"

    message_id: Mapped[str] = mapped_column(String, primary_key=True)
    conversation_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("conversations.conversation_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True
    )
    """Denormalized from conversations.user_id — see module docstring."""
    role: Mapped[str] = mapped_column(String, nullable=False)
    """"user" or "assistant" — no DB-level enum, matching this codebase's existing
    string-literal-with-application-level-Literal-typing convention (e.g. UserDocument's
    content_type), not a new pattern."""
    content: Mapped[str] = mapped_column(Text, nullable=False)
    """For role="user": the raw query text (untrusted input, same as any other query —
    wrapped via wrap_untrusted before ever reaching a prompt). For role="assistant": the
    full GenerationOutcome, JSON-serialized (Pydantic .model_dump_json()) — lets the
    frontend replay history exactly as generated, and lets
    conversations.context.build_conversation_context() extract a short summary for the
    next turn's prompt without re-deriving anything from a lossier stored form."""
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    conversation: Mapped[Conversation] = relationship(back_populates="messages")
