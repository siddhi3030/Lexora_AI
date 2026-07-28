"""
Functional tests for Features #7 (multi-document summarize) and #6
(comparison) — not isolation (see tests/test_document_isolation.py's
section 6 for that), but "does the real batch/compare logic actually
work correctly for the owning user." Real DB, real HTTP layer, stubbed
LLM providers (deterministic, no network/quota) — same pattern as
test_document_isolation.py's summarize tests.
"""

from __future__ import annotations

import io
import json
import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from accounts.db_models import User
from app.main import app
from generation.providers import GenerationRequest
from generation.summarize import DocumentSummary
from ingestion.db import get_session


def _unique_email(label: str) -> str:
    return f"batch-compare-test-{label}-{uuid.uuid4().hex[:8]}@example.com"


@pytest.fixture
def user_client() -> Iterator[tuple[TestClient, str]]:
    client = TestClient(app)
    email = _unique_email("solo")
    resp = client.post("/api/auth/register", json={"email": email, "password": "correct-horse"})
    assert resp.status_code == 201, resp.text
    user_id: str = resp.json()["user_id"]
    yield client, user_id
    session = get_session()
    try:
        user = session.get(User, user_id)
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


class _StubSummaryProvider:
    """Returns a summary that echoes back a marker from the prompt, so tests can confirm
    per-document summaries actually correspond to the right document rather than all being
    identical placeholders."""

    name = "stub"
    model = "stub-model-v1"

    def generate(self, request: GenerationRequest, schema: type) -> str:  # noqa: ARG002
        marker = "unknown"
        for line in request.user_content.splitlines():
            if line.startswith("Document filename: "):
                marker = line.removeprefix("Document filename: ")
                break
        return json.dumps(
            {
                "summary": f"Stubbed summary for {marker}.",
                "obligations": [f"Obligation from {marker}."],
                "deadlines": [f"Deadline from {marker}."],
                "risk_flags": [f"Risk flag from {marker}."],
            }
        )


class _StubComparisonProvider:
    """Only ever asked for comparison_summary/risk_shifts prose (generation/compare.py's
    ModelGeneratedComparisonNarrative) — only_in_a/only_in_b/changed are computed by
    generation/clause_diff.py from the documents' real text, not by this stub, per the
    2026-07-28 fix (see generation/compare.py's module docstring for the root cause this
    replaced: diffing two independently-generated, non-deterministic summaries)."""

    name = "stub"
    model = "stub-model-v1"

    def generate(self, request: GenerationRequest, schema: type) -> str:  # noqa: ARG002
        return json.dumps(
            {
                "comparison_summary": "Stubbed comparison summary.",
                "risk_shifts": ["A risk shift."],
            }
        )


# ---- Feature #7: multi-document summarize -----------------------------------


def test_batch_summarize_returns_one_summary_per_document_in_order(
    user_client: tuple[TestClient, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    client, _user_id = user_client
    doc_ids = [
        _upload_text_document(client, filename=f"doc{i}.txt", content=f"Contents of doc {i}.")
        for i in range(3)
    ]
    monkeypatch.setattr("generation.summarize.default_providers", lambda: [_StubSummaryProvider()])

    resp = client.post("/api/documents/summarize", json={"document_ids": doc_ids})
    assert resp.status_code == 200, resp.text
    summaries = resp.json()["summaries"]
    assert len(summaries) == 3
    assert [s["document_id"] for s in summaries] == doc_ids
    for i, s in enumerate(summaries):
        assert s["filename"] == f"doc{i}.txt"
        assert f"doc{i}.txt" in s["summary"]


def test_batch_summarize_enforces_the_stated_max_limit(user_client: tuple[TestClient, str]) -> None:
    """MAX_SUMMARIZE_BATCH = 5 (app/routers/documents.py) — a 6-id request must be rejected by
    request validation before any document lookup or LLM call, even with fake ids."""
    client, _user_id = user_client
    fake_ids = [f"userdoc_nonexistent_{i}" for i in range(6)]
    resp = client.post("/api/documents/summarize", json={"document_ids": fake_ids})
    assert resp.status_code == 422, resp.text


def test_batch_summarize_rejects_empty_list(user_client: tuple[TestClient, str]) -> None:
    client, _user_id = user_client
    resp = client.post("/api/documents/summarize", json={"document_ids": []})
    assert resp.status_code == 422, resp.text


# ---- Feature #6: comparison ---------------------------------------------------


def test_compare_produces_a_real_comparison_shape(
    user_client: tuple[TestClient, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    client, _user_id = user_client
    doc_a = _upload_text_document(client, filename="lease-v1.txt", content="Rent is Rs. 15,000.")
    doc_b = _upload_text_document(client, filename="lease-v2.txt", content="Rent is Rs. 18,000.")

    monkeypatch.setattr("generation.compare.default_providers", lambda: [_StubComparisonProvider()])

    resp = client.post(
        "/api/documents/compare", json={"document_id_a": doc_a, "document_id_b": doc_b}
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["document_a_id"] == doc_a
    assert body["document_a_filename"] == "lease-v1.txt"
    assert body["document_b_id"] == doc_b
    assert body["document_b_filename"] == "lease-v2.txt"
    # comparison_summary/risk_shifts are the (stubbed) model's prose.
    assert body["comparison_summary"] == "Stubbed comparison summary."
    assert body["risk_shifts"] == ["A risk shift."]
    # only_in_a/only_in_b/changed are computed from the documents' REAL text by
    # generation/clause_diff.py, not by the stub — this is the actual fix.
    assert body["only_in_a"] == []
    assert body["only_in_b"] == []
    assert len(body["changed"]) == 1
    assert "Rs. 15,000" in body["changed"][0]
    assert "Rs. 18,000" in body["changed"][0]
    assert "not legal advice" in body["disclaimer"]
    assert "which document is better" in body["disclaimer"]


def test_compare_does_not_call_summarize_document(
    user_client: tuple[TestClient, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Fixed 2026-07-28: compare used to diff two independently-generated
    DocumentSummary objects, which fabricated differences because summarize_document()
    is non-deterministic (see generation/compare.py's module docstring for the real bug
    this replaced). It now diffs the documents' own extracted text directly and never
    calls summarize_document at all."""
    client, _user_id = user_client
    doc_a = _upload_text_document(client, filename="a.txt", content="Document A text.")
    doc_b = _upload_text_document(client, filename="b.txt", content="Document B text.")

    def fail_if_called(*args: object, **kwargs: object) -> DocumentSummary:
        raise AssertionError("compare must not call summarize_document")

    monkeypatch.setattr("app.routers.documents.summarize_document", fail_if_called)
    monkeypatch.setattr("generation.compare.default_providers", lambda: [_StubComparisonProvider()])

    resp = client.post(
        "/api/documents/compare", json={"document_id_a": doc_a, "document_id_b": doc_b}
    )
    assert resp.status_code == 200, resp.text


# ---- Debug-session regression tests (2026-07-28) — the exact 3 reproduction cases -----


def test_compare_identical_documents_reports_zero_differences_with_no_llm_call(
    user_client: tuple[TestClient, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    client, _user_id = user_client
    content = (
        "1. Rent: Rs. 15,000 per month.\n"
        "2. Security Deposit: Rs. 30,000.\n"
        "3. Notice Period: 30 days written notice."
    )
    doc_a = _upload_text_document(client, filename="a.txt", content=content)
    doc_b = _upload_text_document(client, filename="b.txt", content=content)

    def fail_if_called(*args: object, **kwargs: object) -> str:
        raise AssertionError("no LLM call expected when there are zero real differences")

    class _NeverCalledProvider:
        name = "never-called"
        model = "x"

        def generate(self, request: object, schema: type) -> str:  # noqa: ARG002
            fail_if_called()
            return ""

    monkeypatch.setattr("generation.compare.default_providers", lambda: [_NeverCalledProvider()])

    resp = client.post(
        "/api/documents/compare", json={"document_id_a": doc_a, "document_id_b": doc_b}
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["only_in_a"] == []
    assert body["only_in_b"] == []
    assert body["changed"] == []
    assert body["risk_shifts"] == []


def test_compare_single_controlled_change_reports_exactly_that_change(
    user_client: tuple[TestClient, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    client, _user_id = user_client
    doc_a = _upload_text_document(
        client,
        filename="a.txt",
        content=(
            "1. Rent: Rs. 15,000 per month.\n"
            "2. Security Deposit: Rs. 30,000.\n"
            "3. Maintenance: Tenant responsible for routine maintenance."
        ),
    )
    doc_b = _upload_text_document(
        client,
        filename="b.txt",
        content=(
            "1. Rent: Rs. 18,000 per month.\n"
            "2. Security Deposit: Rs. 30,000.\n"
            "3. Maintenance: Tenant responsible for routine maintenance."
        ),
    )
    monkeypatch.setattr("generation.compare.default_providers", lambda: [_StubComparisonProvider()])

    resp = client.post(
        "/api/documents/compare", json={"document_id_a": doc_a, "document_id_b": doc_b}
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["only_in_a"] == []
    assert body["only_in_b"] == []
    assert len(body["changed"]) == 1
    assert "15,000" in body["changed"][0]
    assert "18,000" in body["changed"][0]


def test_compare_inserted_clause_is_reported_as_insertion_not_a_cascade(
    user_client: tuple[TestClient, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    client, _user_id = user_client
    doc_a = _upload_text_document(
        client,
        filename="a.txt",
        content=(
            "1. Rent: Rs. 15,000 per month.\n"
            "2. Security Deposit: Rs. 30,000.\n"
            "3. Notice Period: 30 days written notice.\n"
            "4. Maintenance: Tenant responsible for routine maintenance."
        ),
    )
    doc_b = _upload_text_document(
        client,
        filename="b.txt",
        content=(
            "1. Rent: Rs. 15,000 per month.\n"
            "2. Security Deposit: Rs. 30,000.\n"
            "3. Subletting: Tenant shall not sublet without consent.\n"
            "4. Notice Period: 30 days written notice.\n"
            "5. Maintenance: Tenant responsible for routine maintenance."
        ),
    )
    monkeypatch.setattr("generation.compare.default_providers", lambda: [_StubComparisonProvider()])

    resp = client.post(
        "/api/documents/compare", json={"document_id_a": doc_a, "document_id_b": doc_b}
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["only_in_a"] == []
    assert len(body["only_in_b"]) == 1
    assert "Subletting" in body["only_in_b"][0]
    # The renumbered Notice Period/Maintenance clauses must NOT show up as "changed".
    assert body["changed"] == []
