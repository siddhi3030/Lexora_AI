"""
Feature #4 (multi-turn conversation) — additive, not a change to
/api/query (app/routers/query.py is untouched by this file). The first
question in a thread still goes through the existing, unmodified
single-shot /api/query exactly as it always has; only once a user wants
to ask a FOLLOW-UP does the frontend create a conversation here, seeding
it with the exchange it already has in hand (POST /api/conversations),
then sending subsequent turns through
POST /api/conversations/{id}/messages.

Every handler depends on get_current_user (Feature #4 requires an
account — an anonymous multi-turn thread has nowhere to persist between
requests) and calls only conversations.repository's mandatory-user_id
functions.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from accounts.consent import DocumentConsentRequiredError
from accounts.db_models import User
from app.deps import get_current_user, get_db
from conversations import repository as conversations_repository
from conversations.context import build_conversation_context
from conversations.db_models import ConversationMessage
from generation.consent import ConsentRequiredError
from generation.pipeline import generate
from generation.schema_models import GenerationOutcome

router = APIRouter(prefix="/api/conversations", tags=["conversations"])

RECENT_MESSAGE_LIMIT = 4
"""Feature #4: "last 3-4 messages, not full history" — 4 messages is 2 user/assistant
turns, a practical middle of that stated range."""


class SeedConversationRequest(BaseModel):
    seed_query: str = Field(min_length=1, max_length=4000)
    seed_outcome: GenerationOutcome
    """The GenerationOutcome the frontend already received from its own prior
    POST /api/query call — this route persists it, it does not re-generate it. No
    consent check here: nothing is sent to an LLM provider by this route."""


class ConversationResponse(BaseModel):
    conversation_id: str


@router.post("", response_model=ConversationResponse, status_code=201)
def create_conversation(
    request: SeedConversationRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ConversationResponse:
    conv = conversations_repository.create_conversation(db, user_id=user.user_id)
    conversations_repository.add_message(
        db,
        user_id=user.user_id,
        conversation_id=conv.conversation_id,
        role="user",
        content=request.seed_query,
    )
    conversations_repository.add_message(
        db,
        user_id=user.user_id,
        conversation_id=conv.conversation_id,
        role="assistant",
        content=request.seed_outcome.model_dump_json(),
    )
    return ConversationResponse(conversation_id=conv.conversation_id)


class FollowupRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4000)
    consent_confirmed: bool = False
    """Same per-request consent flag /api/query uses — Feature #4 doesn't add a second
    consent concept. The frontend sends the same session-scoped value it's already
    tracking (ConsentNotice, acknowledged once per browser session)."""
    state_override: str | None = None


@router.post("/{conversation_id}/messages", response_model=GenerationOutcome)
def submit_followup(
    conversation_id: str,
    request: FollowupRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> GenerationOutcome:
    """Same isolation check as every other user-scoped route in this app: a caller can
    only ever reach their own conversation, never by conversation_id alone."""
    conv = conversations_repository.get_conversation(
        db, user_id=user.user_id, conversation_id=conversation_id
    )
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    recent = conversations_repository.list_recent_messages(
        db, user_id=user.user_id, conversation_id=conversation_id, limit=RECENT_MESSAGE_LIMIT
    )
    context = build_conversation_context(recent)

    try:
        outcome = generate(
            request.query,
            db,
            consent_confirmed=request.consent_confirmed,
            state_override=request.state_override,
            user_id=user.user_id,
            conversation_context=context,
        )
    except ConsentRequiredError as e:
        raise HTTPException(status_code=403, detail=str(e)) from e
    except DocumentConsentRequiredError as e:
        raise HTTPException(status_code=403, detail=str(e)) from e

    conversations_repository.add_message(
        db,
        user_id=user.user_id,
        conversation_id=conversation_id,
        role="user",
        content=request.query,
    )
    conversations_repository.add_message(
        db,
        user_id=user.user_id,
        conversation_id=conversation_id,
        role="assistant",
        content=outcome.model_dump_json(),
    )
    return outcome


class MessageResponse(BaseModel):
    role: str
    query: str | None = None
    outcome: GenerationOutcome | None = None
    created_at: str


def _message_response(msg: ConversationMessage) -> MessageResponse:
    if msg.role == "user":
        return MessageResponse(
            role="user", query=msg.content, created_at=msg.created_at.isoformat()
        )
    return MessageResponse(
        role="assistant",
        outcome=GenerationOutcome.model_validate_json(msg.content),
        created_at=msg.created_at.isoformat(),
    )


@router.get("/{conversation_id}/messages", response_model=list[MessageResponse])
def list_messages(
    conversation_id: str,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[MessageResponse]:
    conv = conversations_repository.get_conversation(
        db, user_id=user.user_id, conversation_id=conversation_id
    )
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    messages = conversations_repository.list_messages(
        db, user_id=user.user_id, conversation_id=conversation_id
    )
    return [_message_response(m) for m in messages]
