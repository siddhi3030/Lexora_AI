"""
Cross-user data-isolation tests for Feature #4 (multi-turn conversation),
plus the context-bounding and citation-gate-independence exit criteria —
same real-DB, real-HTTP-layer approach as
tests/test_document_isolation.py, not mocked at the isolation boundary.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from accounts.db_models import User
from accounts.rls import CURRENT_USER_SETTING, set_current_user
from app.main import app
from conversations import repository as conversations_repository
from generation.providers import GenerationRequest
from ingestion.db import get_session


def _unique_email(label: str) -> str:
    return f"conv-test-{label}-{uuid.uuid4().hex[:8]}@example.com"


def _all_route_paths(fastapi_app: object) -> set[str]:
    paths: set[str] = set()
    for route in getattr(fastapi_app, "routes", []):
        path = getattr(route, "path", None)
        if path is not None:
            paths.add(path)
        nested_router = getattr(route, "original_router", None)
        if nested_router is not None:
            paths |= _all_route_paths(nested_router)
    return paths


@pytest.fixture
def two_users() -> Iterator[tuple[TestClient, str, TestClient, str]]:
    client_a = TestClient(app)
    client_b = TestClient(app)
    email_a, email_b = _unique_email("a"), _unique_email("b")

    resp_a = client_a.post(
        "/api/auth/register", json={"email": email_a, "password": "correct-horse-a"}
    )
    resp_b = client_b.post(
        "/api/auth/register", json={"email": email_b, "password": "correct-horse-b"}
    )
    assert resp_a.status_code == 201, resp_a.text
    assert resp_b.status_code == 201, resp_b.text
    user_a_id = resp_a.json()["user_id"]
    user_b_id = resp_b.json()["user_id"]

    yield client_a, user_a_id, client_b, user_b_id

    session = get_session()
    try:
        for uid in (user_a_id, user_b_id):
            user = session.get(User, uid)
            if user is not None:
                session.delete(user)
        session.commit()
    finally:
        session.close()


_SEED_OUTCOME = {
    "kind": "answer",
    "abstain_reason": None,
    "answer": {
        "escalation_required": False,
        "answer_id": "ans_seed",
        "jurisdiction": {
            "country": "IN",
            "state": "Maharashtra",
            "forum": None,
            "confidence": "medium",
        },
        "issue_tags": [],
        "answer_type": "legal_information",
        "summary": "Seed answer for testing.",
        "sources": [],
        "limitations": [],
        "next_steps": [],
        "risk_level": "low",
    },
}


def _seed_conversation(client: TestClient) -> str:
    resp = client.post(
        "/api/conversations",
        json={"seed_query": "What is a contract of indemnity?", "seed_outcome": _SEED_OUTCOME},
    )
    assert resp.status_code == 201, resp.text
    conversation_id: str = resp.json()["conversation_id"]
    return conversation_id


# ---- 1. Route-enumeration / cross-user access -------------------------------


def test_conversation_routes_deny_cross_user_access(
    two_users: tuple[TestClient, str, TestClient, str],
) -> None:
    client_a, _user_a_id, client_b, _user_b_id = two_users

    all_paths = _all_route_paths(app)
    conv_paths = {p for p in all_paths if p.startswith("/api/conversations")}
    assert conv_paths == {
        "/api/conversations",
        "/api/conversations/{conversation_id}/messages",
    }

    conversation_id = _seed_conversation(client_a)

    # GET messages — B must not be able to read A's conversation.
    get_resp = client_b.get(f"/api/conversations/{conversation_id}/messages")
    assert get_resp.status_code == 404, get_resp.text

    # POST a follow-up — B must not be able to post into A's conversation.
    post_resp = client_b.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"query": "What if they refuse?", "consent_confirmed": True},
    )
    assert post_resp.status_code == 404, post_resp.text

    # Confirm A can still access their own conversation.
    own_resp = client_a.get(f"/api/conversations/{conversation_id}/messages")
    assert own_resp.status_code == 200, own_resp.text
    assert len(own_resp.json()) == 2  # seed_query + seed_outcome


# ---- 2. Repository unit test -------------------------------------------------


def test_repository_get_conversation_returns_none_for_wrong_user(
    two_users: tuple[TestClient, str, TestClient, str],
) -> None:
    client_a, user_a_id, _client_b, user_b_id = two_users
    conversation_id = _seed_conversation(client_a)

    session = get_session()
    try:
        set_current_user(session, user_a_id)
        assert (
            conversations_repository.get_conversation(
                session, user_id=user_a_id, conversation_id=conversation_id
            )
            is not None
        )

        session.rollback()
        set_current_user(session, user_b_id)
        assert (
            conversations_repository.get_conversation(
                session, user_id=user_b_id, conversation_id=conversation_id
            )
            is None
        )
    finally:
        session.rollback()
        session.close()


# ---- 3. RLS-bypass test ------------------------------------------------------


def test_rls_blocks_cross_user_conversation_access_even_bypassing_the_repository_layer(
    two_users: tuple[TestClient, str, TestClient, str],
) -> None:
    client_a, user_a_id, _client_b, user_b_id = two_users
    conversation_id = _seed_conversation(client_a)

    session = get_session()
    try:
        session.execute(
            text(f"SELECT set_config('{CURRENT_USER_SETTING}', :uid, true)"), {"uid": user_b_id}
        )
        rows = session.execute(
            text("SELECT conversation_id FROM conversations WHERE conversation_id = :cid"),
            {"cid": conversation_id},
        ).fetchall()
        assert rows == []

        session.rollback()
        session.execute(
            text(f"SELECT set_config('{CURRENT_USER_SETTING}', :uid, true)"), {"uid": user_a_id}
        )
        rows_owner = session.execute(
            text("SELECT conversation_id FROM conversations WHERE conversation_id = :cid"),
            {"cid": conversation_id},
        ).fetchall()
        assert len(rows_owner) == 1
    finally:
        session.rollback()
        session.close()


def test_rls_policy_is_forced_on_conversation_tables() -> None:
    session = get_session()
    try:
        rows = session.execute(
            text(
                "SELECT relrowsecurity, relforcerowsecurity FROM pg_class "
                "WHERE relname IN ('conversations', 'conversation_messages')"
            )
        ).fetchall()
        assert len(rows) == 2
        for row_security, force_security in rows:
            assert row_security is True
            assert force_security is True
    finally:
        session.close()


# ---- 4. Context-bounding test ------------------------------------------------


def test_list_recent_messages_bounds_to_the_stated_limit(
    two_users: tuple[TestClient, str, TestClient, str],
) -> None:
    """Exit criteria: a 6+ turn conversation must not balloon context unbounded —
    list_recent_messages must return only the last N (RECENT_MESSAGE_LIMIT=4), not the
    full history, and in chronological order."""
    client_a, user_a_id, _client_b, _user_b_id = two_users
    conversation_id = _seed_conversation(client_a)  # 2 messages already (seed pair)

    session = get_session()
    try:
        # Add 4 more messages (2 more user/assistant turns) — 6 total.
        for i in range(2):
            conversations_repository.add_message(
                session,
                user_id=user_a_id,
                conversation_id=conversation_id,
                role="user",
                content=f"Follow-up question {i}",
            )
            session.commit()
            set_current_user(session, user_a_id)
            conversations_repository.add_message(
                session,
                user_id=user_a_id,
                conversation_id=conversation_id,
                role="assistant",
                content=json.dumps({"kind": "abstained", "abstain_reason": None, "answer": None}),
            )
            session.commit()
            set_current_user(session, user_a_id)

        all_messages = conversations_repository.list_messages(
            session, user_id=user_a_id, conversation_id=conversation_id
        )
        assert len(all_messages) == 6

        recent = conversations_repository.list_recent_messages(
            session, user_id=user_a_id, conversation_id=conversation_id, limit=4
        )
        assert len(recent) == 4
        # Chronological order (not reverse) and genuinely the LAST 4, not the first 4.
        assert [m.message_id for m in recent] == [m.message_id for m in all_messages[-4:]]
        assert recent[0].created_at <= recent[-1].created_at
    finally:
        session.close()


# ---- 5. Real follow-up + independent citation gate ---------------------------


class _StubFollowupProvider:
    """When `quotes` is None, extracts a guaranteed-real, guaranteed-verbatim substring
    directly from whatever the pipeline actually retrieved for THIS turn (parsed out of
    the real prompt text) rather than a hardcoded guess of what src_1 will be — the
    point of this test is that retrieval re-ran fresh, so asserting against a value
    computed from that same fresh retrieval is the correct thing to assert against, not
    a brittle guess of exact chunk boundaries from a different session."""

    name = "stub"
    model = "stub-model-v1"

    def __init__(self, quotes: list[dict] | None) -> None:
        self._quotes = quotes

    def generate(self, request: GenerationRequest, schema: type) -> str:  # noqa: ARG002
        quotes = self._quotes
        if quotes is None:
            marker = "Text: "
            start = request.user_content.index(marker, request.user_content.index("[1]")) + len(
                marker
            )
            real_text = request.user_content[start : start + 300].split("<<<END_SOURCE_TEXT")[0]
            verbatim_excerpt = real_text.strip()[:40]
            quotes = [{"source_id": "src_1", "quoted_passage": verbatim_excerpt}]
        return json.dumps(
            {
                "forum": "Consumer Disputes Redressal Commission",
                "summary": "A follow-up answer grounded in the retrieved source.",
                "quotes": quotes,
                "limitations": ["This is general legal information, not legal advice."],
                "next_steps": [],
                "risk_level": "low",
            }
        )


def test_followup_produces_a_real_scoped_answer_with_fresh_retrieval(
    two_users: tuple[TestClient, str, TestClient, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    client_a, _user_a_id, _client_b, _user_b_id = two_users
    conversation_id = _seed_conversation(client_a)

    # quotes=None: the stub quotes back a real, verbatim excerpt of whatever this
    # turn's OWN fresh retrieval actually returned — proves retrieval ran fresh for
    # this turn (the seed turn carried zero real sources, so this can't be leftover).
    monkeypatch.setattr(
        "generation.pipeline.default_providers", lambda: [_StubFollowupProvider(None)]
    )

    resp = client_a.post(
        f"/api/conversations/{conversation_id}/messages",
        json={
            "query": "What if the promisor refuses to indemnify, I am in Mumbai?",
            "consent_confirmed": True,
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["kind"] == "answer"
    assert body["answer"]["escalation_required"] is False
    assert len(body["answer"]["sources"]) == 1

    # The follow-up must be persisted as two new messages (3rd and 4th).
    messages_resp = client_a.get(f"/api/conversations/{conversation_id}/messages")
    assert messages_resp.status_code == 200
    assert len(messages_resp.json()) == 4


def test_followup_citation_gate_independently_rejects_a_bad_quote(
    two_users: tuple[TestClient, str, TestClient, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Exit criteria: citation validation applies independently to every new answer — a
    follow-up's citations get checked fresh, not inherited or waved through because the
    seed turn's citations (there were none) were fine."""
    client_a, _user_a_id, _client_b, _user_b_id = two_users
    conversation_id = _seed_conversation(client_a)

    monkeypatch.setattr(
        "generation.pipeline.default_providers",
        lambda: [
            _StubFollowupProvider(
                [
                    {
                        "source_id": "src_1",
                        "quoted_passage": "this text is fabricated and not in the source",
                    }
                ]
            )
        ],
    )

    resp = client_a.post(
        f"/api/conversations/{conversation_id}/messages",
        json={
            "query": "What if the promisor refuses to indemnify, I am in Mumbai?",
            "consent_confirmed": True,
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    # Both regeneration attempts get the same fabricated quote from the stub, so the gate
    # must reject both and the pipeline must abstain rather than ship an unverified quote.
    assert body["kind"] == "abstained"
    assert body["abstain_reason"] == "citation_verification_failed"
