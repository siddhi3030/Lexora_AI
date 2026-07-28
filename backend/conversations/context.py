"""
Turns the last N stored ConversationMessage rows into a short text block
for generation/pipeline.py's `conversation_context` parameter — kept
separate from conversations/repository.py (that module only ever queries
the DB; this module has no DB access) and from generation/ (this module
knows about ConversationMessage's storage shape, generation/ doesn't).
"""

from __future__ import annotations

import json

from conversations.db_models import ConversationMessage


def _summarize_assistant_content(raw_content: str) -> str:
    """Best-effort human-readable summary of a stored GenerationOutcome JSON blob — never
    raises: a follow-up must still work even if a stored message somehow can't be parsed,
    since this only affects context quality, not correctness (retrieval and the citation
    gate for the NEW turn are completely independent of this)."""
    try:
        data = json.loads(raw_content)
    except (ValueError, TypeError):
        return "Assistant responded (details unavailable)."

    kind = data.get("kind")
    if kind == "needs_state":
        return "Assistant asked the user which Indian state applies."
    if kind == "abstained":
        return "Assistant could not confidently answer and abstained."
    if kind == "answer":
        answer = data.get("answer") or {}
        if answer.get("escalation_required"):
            escalation = answer.get("escalation") or {}
            return f"Assistant referred the user to outside help: {escalation.get('message', '')}"
        return f"Assistant answered: {answer.get('summary', '')}"
    return "Assistant responded."


def build_conversation_context(messages: list[ConversationMessage]) -> str:
    """`messages` should already be the bounded "last N" slice
    (conversations.repository.list_recent_messages) — this function does not itself
    truncate, so the context-window bound lives in exactly one place."""
    lines = []
    for msg in messages:
        if msg.role == "user":
            lines.append(f"User asked: {msg.content}")
        else:
            lines.append(_summarize_assistant_content(msg.content))
    return "\n".join(lines)
