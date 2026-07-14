"""
Cross-user data-isolation tests for Feature #5 — the highest-priority
part of the whole feature, per its own design doc. Runs against the real
live Postgres (same DB `docker compose up` brings up), not a mock: the
whole point is proving the actual database and the actual repository
layer refuse to leak data, which a fully-mocked test can't demonstrate.

Four required tests, in order:
1. Route-enumeration: every /api/documents route, exercised by two real
   registered users, returns non-leaking (404) responses for cross-user
   access attempts.
2. Repository unit test: get_document(user_id=B, document_id=<A's>) is
   None directly, no HTTP layer involved.
3. RLS-bypass test: raw SQL with B's app.current_user_id set, skipping
   accounts.repository entirely — proves the database itself blocks it.
4. RAG-level test: upload a document as A, ask a semantically-matching
   question as B, assert zero personal-document results/sources leak
   into B's answer. Uses a stubbed LLM provider (deterministic, no
   network/quota) — retrieval isolation is what's under test here, not
   prose generation; a real end-to-end run against live Gemini/Groq was
   also performed manually for this feature (see the phase report),
   which this fast/repeatable pytest version complements, not replaces.
"""

from __future__ import annotations

import io
import json
import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from accounts import repository as accounts_repository
from accounts.db_models import User
from accounts.rls import CURRENT_USER_SETTING, set_current_user
from app.main import app
from generation.pipeline import generate
from generation.providers import GenerationRequest
from ingestion.db import get_session
from retrieval.personal import personal_document_search


def _unique_email(label: str) -> str:
    return f"isolation-test-{label}-{uuid.uuid4().hex[:8]}@example.com"


def _all_route_paths(fastapi_app: object) -> set[str]:
    """
    Recursively walks app.routes, including into included sub-routers —
    this FastAPI version wraps `app.include_router(...)` results as an
    internal `_IncludedRouter` wrapper (not a flat list of `APIRoute`s
    the way older FastAPI/Starlette did), which `app.routes` alone
    doesn't expose paths for directly. A real thing found writing this
    test, not assumed: `getattr(route, "path", "")` against the top-level
    `app.routes` silently returned nothing for every /api/* route.
    """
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
    """Registers two real users via the real HTTP API against the real DB,
    returns (client_a, user_a_id, client_b, user_b_id), and deletes both
    users (cascading to their sessions/documents/chunks) afterward."""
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


def _upload_text_document(client: TestClient, *, filename: str, content: str) -> str:
    response = client.post(
        "/api/documents",
        files={"file": (filename, io.BytesIO(content.encode()), "text/plain")},
        data={"document_consent_confirmed": "true"},
    )
    assert response.status_code == 201, response.text
    document_id: str = response.json()["document_id"]
    return document_id


# ---- 1. Route-enumeration test ---------------------------------------------


def test_all_document_routes_deny_cross_user_access(
    two_users: tuple[TestClient, str, TestClient, str],
) -> None:
    client_a, _user_a_id, client_b, _user_b_id = two_users

    all_paths = _all_route_paths(app)
    document_paths = {p for p in all_paths if p.startswith("/api/documents")}
    id_scoped_paths = {p for p in document_paths if "{document_id}" in p}
    # Sanity check on the enumeration itself: if a future route is added
    # under /api/documents/{document_id} without updating the assertions
    # below, this still confirms at least the two known ones are present —
    # extend the id_scoped checks list below if this count ever changes.
    assert document_paths == {"/api/documents", "/api/documents/{document_id}"}
    assert id_scoped_paths == {"/api/documents/{document_id}"}

    document_id = _upload_text_document(
        client_a, filename="lease.txt", content="This lease is between landlord and tenant."
    )

    # GET /api/documents/{id} (download) — B must not be able to read A's document.
    get_resp = client_b.get(f"/api/documents/{document_id}")
    assert get_resp.status_code == 404, get_resp.text

    # DELETE /api/documents/{id} — B must not be able to delete A's document.
    delete_resp = client_b.delete(f"/api/documents/{document_id}")
    assert delete_resp.status_code == 404, delete_resp.text

    # GET /api/documents (list) — B's list must never contain A's document.
    list_resp = client_b.get("/api/documents")
    assert list_resp.status_code == 200
    assert document_id not in {d["document_id"] for d in list_resp.json()}

    # Confirm A can still access their own document — a 404 for B should
    # mean real isolation, not a route that's just broken for everyone.
    own_get_resp = client_a.get(f"/api/documents/{document_id}")
    assert own_get_resp.status_code == 200


# ---- 2. Repository unit test -----------------------------------------------


def test_repository_get_document_returns_none_for_wrong_user(
    two_users: tuple[TestClient, str, TestClient, str],
) -> None:
    client_a, user_a_id, _client_b, user_b_id = two_users
    document_id = _upload_text_document(
        client_a, filename="contract.txt", content="This contract is confidential."
    )

    session = get_session()
    try:
        # RLS requires app.current_user_id to match whoever is really "logged
        # in" for this session/transaction — set it to match each simulated
        # caller in turn, same as the real app/deps.py::get_current_user does
        # per request. Both layers (repository user_id filter + RLS) end up
        # agreeing on the result here, which is exactly the point of having
        # both: real defense in depth, not one masking a gap in the other.
        set_current_user(session, user_a_id)
        assert (
            accounts_repository.get_document(session, user_id=user_a_id, document_id=document_id)
            is not None
        )

        session.rollback()  # release the transaction-scoped setting
        set_current_user(session, user_b_id)
        assert (
            accounts_repository.get_document(session, user_id=user_b_id, document_id=document_id)
            is None
        )
    finally:
        session.rollback()
        session.close()


# ---- 3. RLS-bypass test -----------------------------------------------------


def test_rls_blocks_cross_user_access_even_bypassing_the_repository_layer(
    two_users: tuple[TestClient, str, TestClient, str],
) -> None:
    """Proves Layer 2 (Postgres RLS) independently of Layer 1 (the repository
    functions) — raw SQL, B's app.current_user_id set, no accounts.repository
    call anywhere in this test."""
    client_a, user_a_id, _client_b, user_b_id = two_users
    document_id = _upload_text_document(
        client_a, filename="notice.txt", content="This is a legal notice."
    )

    session = get_session()
    try:
        # set_config(), not a literal `SET LOCAL x = :uid` — Postgres's SET/SET
        # LOCAL syntax doesn't accept bind parameters at all (a real bug found
        # writing this feature, see accounts/rls.py::set_current_user's
        # docstring); set_config() is a normal, safely-parameterizable function.
        session.execute(
            text(f"SELECT set_config('{CURRENT_USER_SETTING}', :uid, true)"), {"uid": user_b_id}
        )
        rows = session.execute(
            text("SELECT document_id FROM user_documents WHERE document_id = :doc"),
            {"doc": document_id},
        ).fetchall()
        assert rows == []  # RLS silently filters the row out for user B's session

        session.rollback()  # release the transaction-local setting before re-checking as the owner

        session.execute(
            text(f"SELECT set_config('{CURRENT_USER_SETTING}', :uid, true)"), {"uid": user_a_id}
        )
        rows_owner = session.execute(
            text("SELECT document_id FROM user_documents WHERE document_id = :doc"),
            {"doc": document_id},
        ).fetchall()
        assert len(rows_owner) == 1  # same raw query, correct owner, RLS lets it through
    finally:
        session.rollback()
        session.close()


def test_rls_policy_is_forced_not_just_enabled() -> None:
    """The FORCE gotcha (accounts/rls.py's docstring) — regresses to a silent
    no-op if this is ever weakened back to plain ENABLE."""
    session = get_session()
    try:
        rows = session.execute(
            text(
                "SELECT relrowsecurity, relforcerowsecurity FROM pg_class "
                "WHERE relname IN ('user_documents', 'user_document_chunks')"
            )
        ).fetchall()
        assert len(rows) == 2
        for row_security, force_security in rows:
            assert row_security is True
            assert force_security is True
    finally:
        session.close()


# ---- 4. RAG-level test ------------------------------------------------------


class _StubProvider:
    name = "stub"
    model = "stub-model-v1"

    def generate(self, request: GenerationRequest, schema: type) -> str:  # noqa: ARG002
        return json.dumps(
            {
                "forum": "Consumer Disputes Redressal Commission",
                "summary": "This is a stubbed answer for isolation testing.",
                "quotes": [],
                "limitations": ["This is general legal information, not legal advice."],
                "next_steps": [],
                "risk_level": "low",
            }
        )


def test_personal_document_search_never_returns_another_users_chunks(
    two_users: tuple[TestClient, str, TestClient, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    client_a, user_a_id, client_b, user_b_id = two_users
    distinctive_phrase = f"unique-marker-{uuid.uuid4().hex}"
    _upload_text_document(
        client_a,
        filename="my-lease.txt",
        content=(
            f"SECURITY DEPOSIT CLAUSE {distinctive_phrase}: the landlord shall refund the "
            "deposit within thirty days of the tenant vacating the premises."
        ),
    )
    # B is a legitimate document-RAG user too, just about something unrelated —
    # this also puts B's document-upload consent on file, matching how the real
    # consent gate (accounts.consent.require_document_consent) actually works.
    _upload_text_document(
        client_b,
        filename="my-warranty.txt",
        content="This product warranty covers manufacturing defects for one year.",
    )

    session = get_session()
    try:
        # Retrieval boundary, directly: searching AS user A finds it...
        results_as_a = personal_document_search(
            session, "security deposit refund clause", user_id=user_a_id, k=5
        )
        assert any(distinctive_phrase in r.chunk.chunk_text for r in results_as_a)

        # ...searching the SAME query AS user B finds nothing of A's, ever.
        results_as_b = personal_document_search(
            session, "security deposit refund clause", user_id=user_b_id, k=5
        )
        assert results_as_b == []
        assert all(distinctive_phrase not in r.chunk.chunk_text for r in results_as_b)
    finally:
        session.close()

    # Full generate() pipeline, as user B, asking about the same topic —
    # the final answer must cite zero user_document sources at all, since
    # B has none of their own and must never see A's.
    monkeypatch.setattr("generation.pipeline.default_providers", lambda: [_StubProvider()])
    session = get_session()
    try:
        outcome = generate(
            "What does the security deposit clause say, I am in Mumbai?",
            session,
            consent_confirmed=True,
            user_id=user_b_id,
            include_personal_documents=True,
        )
    finally:
        session.close()

    if (
        outcome.kind == "answer"
        and outcome.answer is not None
        and not outcome.answer.escalation_required
    ):
        assert all(s.kind != "user_document" for s in outcome.answer.sources)
