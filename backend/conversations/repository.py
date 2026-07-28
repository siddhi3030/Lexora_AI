"""
The ONLY code allowed to query conversations / conversation_messages
directly — same discipline as accounts/repository.py's docstring for
users/sessions/user_documents/user_document_chunks. Every function here
takes `user_id` as a MANDATORY KEYWORD-ONLY argument and calls
`set_current_user(session, user_id)` as its first action (Layer 2, RLS,
applied automatically by calling these functions correctly — see
accounts/rls.py, whose `_RLS_TABLES` now also covers `conversations` and
`conversation_messages`).
"""

from __future__ import annotations

import datetime as dt
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from accounts.rls import set_current_user
from conversations.db_models import Conversation, ConversationMessage


def create_conversation(session: Session, *, user_id: str) -> Conversation:
    set_current_user(session, user_id)
    conv = Conversation(
        conversation_id=f"conv_{uuid.uuid4().hex}",
        user_id=user_id,
        created_at=dt.datetime.now(dt.UTC),
    )
    session.add(conv)
    session.flush()
    return conv


def get_conversation(
    session: Session, *, user_id: str, conversation_id: str
) -> Conversation | None:
    set_current_user(session, user_id)
    return session.execute(
        select(Conversation).where(
            Conversation.user_id == user_id,
            Conversation.conversation_id == conversation_id,
        )
    ).scalar_one_or_none()


def add_message(
    session: Session, *, user_id: str, conversation_id: str, role: str, content: str
) -> ConversationMessage:
    set_current_user(session, user_id)
    msg = ConversationMessage(
        message_id=f"msg_{uuid.uuid4().hex}",
        conversation_id=conversation_id,
        user_id=user_id,
        role=role,
        content=content,
        created_at=dt.datetime.now(dt.UTC),
    )
    session.add(msg)
    session.flush()
    return msg


def list_messages(
    session: Session, *, user_id: str, conversation_id: str
) -> list[ConversationMessage]:
    set_current_user(session, user_id)
    return list(
        session.execute(
            select(ConversationMessage)
            .where(
                ConversationMessage.user_id == user_id,
                ConversationMessage.conversation_id == conversation_id,
            )
            .order_by(ConversationMessage.created_at)
        ).scalars()
    )


def list_recent_messages(
    session: Session, *, user_id: str, conversation_id: str, limit: int
) -> list[ConversationMessage]:
    """Feature #4: "last 3-4 messages, not full history" — the actual bound is enforced
    here, in the one function generation code calls for context, not left to the caller
    to remember to slice a full list down."""
    set_current_user(session, user_id)
    rows = list(
        session.execute(
            select(ConversationMessage)
            .where(
                ConversationMessage.user_id == user_id,
                ConversationMessage.conversation_id == conversation_id,
            )
            .order_by(ConversationMessage.created_at.desc())
            .limit(limit)
        ).scalars()
    )
    rows.reverse()  # chronological order for prompt-building, not most-recent-first
    return rows
