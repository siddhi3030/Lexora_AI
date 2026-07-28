"""
Route-level tests for POST /api/scan-document — request/response wiring,
mirroring test_query_router.py's style: scan.scan_document is monkeypatched
(the real pipeline is covered by scan/'s own test suite plus manual live-stack
verification), so this file only confirms the route maps outcomes/errors to
the right HTTP shape, and that the ephemeral/anonymous/rate-limited
properties this feature is specced around actually hold at the HTTP layer.
"""

from __future__ import annotations

import io
from collections import defaultdict, deque
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

import app.ratelimit as ratelimit_module
import app.routers.scan as scan_router
from app.deps import get_db
from app.main import app
from generation.consent import DocumentScanConsentRequiredError
from generation.schema_models import GenerationOutcome
from scan.extraction import NoExtractableTextError

client = TestClient(app)

_PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00"
    b"\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0\x00\x00\x03\x01\x01\x00\x18\xdd\x8d\xb0"
    b"\x00\x00\x00\x00IEND\xaeB`\x82"
)


@pytest.fixture(autouse=True)
def _isolate(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    app.dependency_overrides[get_db] = lambda: iter([None])
    # Every test in this file otherwise shares one rate-limit bucket keyed by
    # TestClient's fixed client host — reset it so tests can't bleed into
    # each other via app/ratelimit.py's process-local state.
    monkeypatch.setattr(ratelimit_module, "_request_log", defaultdict(deque))
    yield
    app.dependency_overrides.clear()


def _post_scan(**form: Any) -> Any:
    files = {"file": ("notice.png", io.BytesIO(_PNG_BYTES), "image/png")}
    return client.post("/api/scan-document", files=files, data=form)


def test_unsupported_content_type_is_rejected_before_scan_document_runs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_scan_document(*args: object, **kwargs: object) -> GenerationOutcome:
        raise AssertionError("should not be called")

    monkeypatch.setattr(scan_router, "scan_document", fake_scan_document)

    files = {"file": ("notice.docx", io.BytesIO(b"whatever"), "application/msword")}
    response = client.post("/api/scan-document", files=files, data={"consent_confirmed": "true"})

    assert response.status_code == 415


def test_oversized_file_is_rejected_before_scan_document_runs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_scan_document(*args: object, **kwargs: object) -> GenerationOutcome:
        raise AssertionError("should not be called")

    monkeypatch.setattr(scan_router, "scan_document", fake_scan_document)

    oversized = b"0" * (10 * 1024 * 1024 + 1)
    files = {"file": ("notice.pdf", io.BytesIO(oversized), "application/pdf")}
    response = client.post("/api/scan-document", files=files, data={"consent_confirmed": "true"})

    assert response.status_code == 413


def test_no_extractable_text_becomes_422(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_extract_scan_text(*args: object, **kwargs: object) -> str:
        raise NoExtractableTextError("No text could be extracted")

    monkeypatch.setattr(scan_router, "extract_scan_text", fake_extract_scan_text)

    response = _post_scan(consent_confirmed="true")

    assert response.status_code == 422


def test_needs_state_outcome_passes_through_as_200(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_scan_document(*args: object, **kwargs: object) -> GenerationOutcome:
        return GenerationOutcome(kind="needs_state")

    monkeypatch.setattr(scan_router, "extract_scan_text", lambda *a, **kw: "some text")
    monkeypatch.setattr(scan_router, "scan_document", fake_scan_document)

    response = _post_scan(consent_confirmed="true")

    assert response.status_code == 200
    assert response.json() == {"kind": "needs_state", "abstain_reason": None, "answer": None}


def test_consent_required_error_becomes_403_not_503(monkeypatch: pytest.MonkeyPatch) -> None:
    """DocumentScanConsentRequiredError is a RuntimeError subclass — this specifically
    guards against the ordering bug found while building this route, where a broad
    `except RuntimeError` catching consent errors before a more specific handler would
    silently turn a 403 into a 503."""

    def fake_scan_document(*args: object, **kwargs: object) -> GenerationOutcome:
        raise DocumentScanConsentRequiredError("consent_confirmed must be true")

    monkeypatch.setattr(scan_router, "extract_scan_text", lambda *a, **kw: "some text")
    monkeypatch.setattr(scan_router, "scan_document", fake_scan_document)

    response = _post_scan(consent_confirmed="false")

    assert response.status_code == 403
    assert "consent_confirmed" in response.json()["detail"]


def test_all_llm_providers_failing_becomes_503(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_scan_document(*args: object, **kwargs: object) -> GenerationOutcome:
        raise RuntimeError("All LLM providers failed. Last error: ...")

    monkeypatch.setattr(scan_router, "extract_scan_text", lambda *a, **kw: "some text")
    monkeypatch.setattr(scan_router, "scan_document", fake_scan_document)

    response = _post_scan(consent_confirmed="true")

    assert response.status_code == 503


def test_no_session_cookie_or_auth_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    """The whole rest of this app requires a logged-in session (AppLayout.tsx gates every
    route) — this feature is the deliberate exception. No Cookie header is sent here at
    all, and the route must still work."""

    def fake_scan_document(*args: object, **kwargs: object) -> GenerationOutcome:
        return GenerationOutcome(kind="needs_state")

    monkeypatch.setattr(scan_router, "extract_scan_text", lambda *a, **kw: "some text")
    monkeypatch.setattr(scan_router, "scan_document", fake_scan_document)

    response = _post_scan(consent_confirmed="true")

    assert response.status_code == 200


def test_rate_limit_blocks_after_the_stated_max_requests(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_scan_document(*args: object, **kwargs: object) -> GenerationOutcome:
        return GenerationOutcome(kind="needs_state")

    monkeypatch.setattr(scan_router, "extract_scan_text", lambda *a, **kw: "some text")
    monkeypatch.setattr(scan_router, "scan_document", fake_scan_document)

    max_requests = ratelimit_module._MAX_REQUESTS_PER_WINDOW
    for _ in range(max_requests):
        assert _post_scan(consent_confirmed="true").status_code == 200

    blocked = _post_scan(consent_confirmed="true")
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers
