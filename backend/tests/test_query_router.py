"""
Route-level tests for POST /api/query — request/response wiring only.
`generation.pipeline.generate` is monkeypatched (real network/DB behavior
is already covered by generation/'s own test suite plus manual live-stack
verification, Phase 9); this file's job is just confirming the route maps
GenerationOutcome/ConsentRequiredError to the right HTTP shape.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

import app.routers.query as query_router
from app.deps import get_db
from app.main import app
from generation.consent import ConsentRequiredError
from generation.schema_models import GenerationOutcome

client = TestClient(app)


@pytest.fixture(autouse=True)
def _override_db() -> Iterator[None]:
    # The route never touches `db` in these tests (generate() itself is
    # monkeypatched), so a plain None stands in fine.
    app.dependency_overrides[get_db] = lambda: iter([None])
    yield
    app.dependency_overrides.clear()


def test_missing_query_field_is_rejected_before_generate_runs(monkeypatch: Any) -> None:
    called = False

    def fake_generate(*args: object, **kwargs: object) -> GenerationOutcome:
        nonlocal called
        called = True
        raise AssertionError("should not be called")

    monkeypatch.setattr(query_router, "generate", fake_generate)

    response = client.post("/api/query", json={})

    assert response.status_code == 422
    assert called is False


def test_consent_required_error_becomes_403(monkeypatch: Any) -> None:
    def fake_generate(*args: object, **kwargs: object) -> GenerationOutcome:
        raise ConsentRequiredError("consent_confirmed must be true")

    monkeypatch.setattr(query_router, "generate", fake_generate)

    response = client.post("/api/query", json={"query": "How often must my employer pay my wages?"})

    assert response.status_code == 403
    assert "consent_confirmed" in response.json()["detail"]


def test_needs_state_outcome_passes_through_as_200(monkeypatch: Any) -> None:
    def fake_generate(*args: object, **kwargs: object) -> GenerationOutcome:
        return GenerationOutcome(kind="needs_state")

    monkeypatch.setattr(query_router, "generate", fake_generate)

    response = client.post(
        "/api/query",
        json={"query": "My landlord won't return my deposit", "consent_confirmed": True},
    )

    assert response.status_code == 200
    assert response.json() == {"kind": "needs_state", "abstain_reason": None, "answer": None}


def test_consent_confirmed_and_state_override_reach_generate(monkeypatch: Any) -> None:
    captured: dict[str, object] = {}

    def fake_generate(query: str, session: object, **kwargs: object) -> GenerationOutcome:
        captured["query"] = query
        captured.update(kwargs)
        return GenerationOutcome(kind="needs_state")

    monkeypatch.setattr(query_router, "generate", fake_generate)

    client.post(
        "/api/query",
        json={
            "query": "some question",
            "consent_confirmed": True,
            "state_override": "Karnataka",
        },
    )

    assert captured == {
        "query": "some question",
        "consent_confirmed": True,
        "state_override": "Karnataka",
        "user_id": None,
        "include_personal_documents": False,
        "preferred_language": "en",
    }


def test_preferred_language_hi_reaches_generate(monkeypatch: Any) -> None:
    captured: dict[str, object] = {}

    def fake_generate(query: str, session: object, **kwargs: object) -> GenerationOutcome:
        captured.update(kwargs)
        return GenerationOutcome(kind="needs_state")

    monkeypatch.setattr(query_router, "generate", fake_generate)

    client.post(
        "/api/query",
        json={"query": "some question", "consent_confirmed": True, "preferred_language": "hi"},
    )

    assert captured["preferred_language"] == "hi"


def test_all_llm_providers_failing_becomes_503_not_a_raw_500(monkeypatch: Any) -> None:
    """Guards the ordering fix directly: ConsentRequiredError/DocumentConsentRequiredError are
    both RuntimeError subclasses, so a naive single `except RuntimeError` would also catch
    them — the specific handlers above must run first. This test exercises the OTHER branch:
    a genuine RuntimeError (e.g. Phase A's translation or generation itself exhausting every
    provider) must still become a clean 503, not an unhandled 500."""

    def fake_generate(*args: object, **kwargs: object) -> GenerationOutcome:
        raise RuntimeError("All LLM providers failed. Last error: ...")

    monkeypatch.setattr(query_router, "generate", fake_generate)

    response = client.post("/api/query", json={"query": "some question", "consent_confirmed": True})

    assert response.status_code == 503
