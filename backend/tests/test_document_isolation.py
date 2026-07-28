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
    # below, this still confirms at least the known ones are present —
    # extend the id_scoped checks list below if this count ever changes.
    # Feature #3 added /api/documents/{document_id}/summarize; Part A
    # (consent copy fix) added /api/documents/consent (GET+POST, same
    # path); Features #7/#6 added /api/documents/summarize (batch) and
    # /api/documents/compare — all three are account-scoped-by-body, not
    # document_id-in-the-URL-scoped, so none are in id_scoped_paths.
    assert document_paths == {
        "/api/documents",
        "/api/documents/consent",
        "/api/documents/summarize",
        "/api/documents/compare",
        "/api/documents/{document_id}",
        "/api/documents/{document_id}/summarize",
    }
    assert id_scoped_paths == {
        "/api/documents/{document_id}",
        "/api/documents/{document_id}/summarize",
    }

    document_id = _upload_text_document(
        client_a, filename="lease.txt", content="This lease is between landlord and tenant."
    )

    # GET /api/documents/{id} (download) — B must not be able to read A's document.
    get_resp = client_b.get(f"/api/documents/{document_id}")
    assert get_resp.status_code == 404, get_resp.text

    # POST /api/documents/{id}/summarize (Feature #3) — B must not be able to
    # summarize A's document. get_document's 404 must fire before any LLM
    # call, so this stays fast/repeatable with no real network call.
    summarize_resp = client_b.post(f"/api/documents/{document_id}/summarize")
    assert summarize_resp.status_code == 404, summarize_resp.text

    # POST /api/documents/summarize (Feature #7, batch) — same, B naming A's
    # document_id in a batch request must 404 before any LLM call.
    batch_resp = client_b.post("/api/documents/summarize", json={"document_ids": [document_id]})
    assert batch_resp.status_code == 404, batch_resp.text

    # POST /api/documents/compare (Feature #6) — B naming A's document_id
    # (in either position) must 404 before any LLM call.
    compare_resp = client_b.post(
        "/api/documents/compare",
        json={"document_id_a": document_id, "document_id_b": document_id},
    )
    assert compare_resp.status_code == 404, compare_resp.text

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


# ---- 5. Summarize route isolation (Feature #3) ------------------------------
# Feature #5's route-enumeration test above already covers this route, but
# the kickoff explicitly asked for isolation to be confirmed for this new
# endpoint specifically, not assumed to inherit protection just because the
# tables are the same — this is that explicit, standalone proof.


class _StubSummaryProvider:
    name = "stub"
    model = "stub-model-v1"

    def generate(self, request: GenerationRequest, schema: type) -> str:  # noqa: ARG002
        return json.dumps(
            {
                "summary": "This is a stubbed summary for isolation testing.",
                "obligations": ["Stubbed obligation."],
                "deadlines": ["Stubbed deadline."],
                "risk_flags": ["Stubbed risk flag."],
            }
        )


def test_summarize_route_denies_cross_user_access(
    two_users: tuple[TestClient, str, TestClient, str],
) -> None:
    client_a, _user_a_id, client_b, _user_b_id = two_users
    document_id = _upload_text_document(
        client_a,
        filename="agreement.txt",
        content="This agreement requires the tenant to pay rent by the 5th of each month.",
    )

    # B never reaches the LLM call at all — get_document's 404 fires first,
    # so this needs no stubbed provider and makes no real network call.
    resp = client_b.post(f"/api/documents/{document_id}/summarize")
    assert resp.status_code == 404, resp.text


def test_summarize_route_works_for_the_owning_user(
    two_users: tuple[TestClient, str, TestClient, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    client_a, _user_a_id, _client_b, _user_b_id = two_users
    document_id = _upload_text_document(
        client_a,
        filename="agreement.txt",
        content="This agreement requires the tenant to pay rent by the 5th of each month.",
    )

    monkeypatch.setattr("generation.summarize.default_providers", lambda: [_StubSummaryProvider()])
    resp = client_a.post(f"/api/documents/{document_id}/summarize")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["document_id"] == document_id
    assert body["filename"] == "agreement.txt"
    assert body["obligations"] == ["Stubbed obligation."]
    assert body["deadlines"] == ["Stubbed deadline."]
    assert body["risk_flags"] == ["Stubbed risk flag."]
    assert "not legal advice" in body["disclaimer"]


class _AlwaysFailsProvider:
    name = "stub-failing"
    model = "stub-model-v1"

    def generate(self, request: GenerationRequest, schema: type) -> str:  # noqa: ARG002
        raise RuntimeError("stubbed provider outage")


def test_summarize_route_returns_503_not_raw_500_when_all_providers_fail(
    two_users: tuple[TestClient, str, TestClient, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Found live: a real Groq TPM rate limit during manual testing made
    every provider in generate_summary's fallback chain fail, and
    documents.py had no handler for the resulting RuntimeError — it hit
    FastAPI's default handler and came back as a raw 500 with no JSON
    body, which the frontend showed as an unhelpful generic failure.
    documents.py's _generate_or_503 helper now catches that and returns a
    clear 503 instead; this proves it end-to-end rather than just at the
    unit level."""
    client_a, _user_a_id, _client_b, _user_b_id = two_users
    document_id = _upload_text_document(
        client_a,
        filename="agreement.txt",
        content="This agreement requires the tenant to pay rent by the 5th of each month.",
    )

    monkeypatch.setattr("generation.summarize.default_providers", lambda: [_AlwaysFailsProvider()])
    resp = client_a.post(f"/api/documents/{document_id}/summarize")
    assert resp.status_code == 503, resp.text
    assert "try again" in resp.json()["detail"].lower()


# ---- 6. Batch summarize / compare isolation (Features #7/#6) ---------------
# Feature #7/#6's routes reuse the same _get_document_or_404 helper as
# Feature #3's route above, but the kickoff explicitly asked for isolation
# to be confirmed for these new endpoints specifically, including the
# MIXED-ownership case for compare (one document you own, one you don't) —
# not just "both not owned", which is a weaker test.


def test_batch_summarize_route_denies_any_unowned_document_in_the_list(
    two_users: tuple[TestClient, str, TestClient, str],
) -> None:
    client_a, _user_a_id, client_b, _user_b_id = two_users
    doc_a = _upload_text_document(client_a, filename="a1.txt", content="Document A, owned by A.")

    # B has one of their own documents too — the batch request mixes it
    # with A's, which must still fail the WHOLE batch closed.
    doc_b = _upload_text_document(client_b, filename="b1.txt", content="Document B, owned by B.")

    resp = client_b.post("/api/documents/summarize", json={"document_ids": [doc_b, doc_a]})
    assert resp.status_code == 404, resp.text


def test_compare_route_denies_mixed_ownership(
    two_users: tuple[TestClient, str, TestClient, str],
) -> None:
    """The specific case the kickoff called out: comparing your OWN document
    against one you don't own must 404, not return a partial result or leak
    that the other document_id exists."""
    client_a, _user_a_id, client_b, _user_b_id = two_users
    doc_a = _upload_text_document(client_a, filename="a1.txt", content="Document A, owned by A.")
    doc_b = _upload_text_document(client_b, filename="b1.txt", content="Document B, owned by B.")

    resp = client_b.post(
        "/api/documents/compare", json={"document_id_a": doc_b, "document_id_b": doc_a}
    )
    assert resp.status_code == 404, resp.text

    # Reversed position too — the unowned id could be either field.
    resp2 = client_b.post(
        "/api/documents/compare", json={"document_id_a": doc_a, "document_id_b": doc_b}
    )
    assert resp2.status_code == 404, resp2.text
