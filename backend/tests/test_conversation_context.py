import datetime as dt
import json

from conversations.context import build_conversation_context
from conversations.db_models import ConversationMessage


def _msg(role: str, content: str) -> ConversationMessage:
    return ConversationMessage(
        message_id="msg_x",
        conversation_id="conv_x",
        user_id="user_x",
        role=role,
        content=content,
        created_at=dt.datetime.now(dt.UTC),
    )


def _answer_json(summary: str) -> str:
    return json.dumps(
        {
            "kind": "answer",
            "abstain_reason": None,
            "answer": {
                "escalation_required": False,
                "answer_id": "ans_1",
                "jurisdiction": {
                    "country": "IN",
                    "state": "Maharashtra",
                    "forum": None,
                    "confidence": "medium",
                },
                "issue_tags": [],
                "answer_type": "legal_information",
                "summary": summary,
                "sources": [],
                "limitations": [],
                "next_steps": [],
                "risk_level": "low",
            },
        }
    )


def test_build_conversation_context_formats_user_and_assistant_turns() -> None:
    messages = [
        _msg("user", "What is a contract of indemnity?"),
        _msg("assistant", _answer_json("It is a contract to save someone from loss.")),
    ]
    context = build_conversation_context(messages)
    assert "User asked: What is a contract of indemnity?" in context
    assert "Assistant answered: It is a contract to save someone from loss." in context


def test_build_conversation_context_handles_needs_state() -> None:
    needs_state_json = json.dumps({"kind": "needs_state", "abstain_reason": None, "answer": None})
    context = build_conversation_context([_msg("assistant", needs_state_json)])
    assert "which Indian state" in context


def test_build_conversation_context_handles_abstained() -> None:
    context = build_conversation_context(
        [
            _msg(
                "assistant",
                json.dumps(
                    {
                        "kind": "abstained",
                        "abstain_reason": "insufficient_retrieval_confidence",
                        "answer": None,
                    }
                ),
            )
        ]
    )
    assert "abstained" in context.lower()


def test_build_conversation_context_handles_escalation() -> None:
    escalation_json = json.dumps(
        {
            "kind": "answer",
            "abstain_reason": None,
            "answer": {
                "escalation_required": True,
                "answer_id": "ans_2",
                "jurisdiction": {
                    "country": "IN",
                    "state": "Delhi",
                    "forum": None,
                    "confidence": "medium",
                },
                "issue_tags": ["criminal_defense"],
                "risk_level": "high",
                "escalation": {
                    "reason": "criminal_exposure",
                    "message": "Please contact DLSA.",
                    "resources": [],
                },
            },
        }
    )
    context = build_conversation_context([_msg("assistant", escalation_json)])
    assert "Please contact DLSA." in context


def test_build_conversation_context_never_raises_on_garbage_content() -> None:
    context = build_conversation_context([_msg("assistant", "not valid json at all")])
    assert "Assistant responded" in context


def test_build_conversation_context_empty_list_is_empty_string() -> None:
    assert build_conversation_context([]) == ""
