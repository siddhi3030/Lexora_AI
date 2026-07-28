import json

import pytest

from generation.providers import GenerationRequest
from generation.summarize import (
    DocumentSummary,
    _build_user_content,
    summarize_document,
)


def _valid_summary_json() -> str:
    return json.dumps(
        {
            "summary": "This is a rent agreement between a landlord and tenant.",
            "obligations": ["Tenant must pay rent by the 5th of each month."],
            "deadlines": ["Deposit refunded within 30 days of vacating."],
            "risk_flags": ["Landlord may enter without prior notice."],
        }
    )


class _StubProvider:
    name = "stub"
    model = "stub-model-v1"

    def __init__(self, responses: list[str]) -> None:
        self._responses = list(responses)
        self.calls: list[GenerationRequest] = []

    def generate(self, request: GenerationRequest, schema: type) -> str:  # noqa: ARG002
        self.calls.append(request)
        return self._responses.pop(0)


def test_wrap_untrusted_is_actually_applied_to_document_text() -> None:
    """Exit criteria: wrap_untrusted() must be confirmed applied to document
    content in the summarization prompt — checked directly, not assumed."""
    content = _build_user_content(filename="lease.txt", document_text="secret clause text")
    assert "<<<DOCUMENT_TEXT>>>" in content
    assert "<<<END_DOCUMENT_TEXT>>>" in content
    assert "secret clause text" in content
    # The document text must be structurally inside the delimiters, not just
    # present somewhere in the string.
    start = content.index("<<<DOCUMENT_TEXT>>>")
    end = content.index("<<<END_DOCUMENT_TEXT>>>")
    assert start < content.index("secret clause text") < end


def test_summarize_document_returns_disclaimer_and_model_fields() -> None:
    provider = _StubProvider([_valid_summary_json()])
    result = summarize_document(
        document_id="userdoc_1",
        filename="lease.txt",
        document_text="This lease is between landlord and tenant.",
        providers=[provider],
    )
    assert isinstance(result, DocumentSummary)
    assert result.document_id == "userdoc_1"
    assert result.filename == "lease.txt"
    assert result.obligations == ["Tenant must pay rent by the 5th of each month."]
    assert result.deadlines == ["Deposit refunded within 30 days of vacating."]
    assert result.risk_flags == ["Landlord may enter without prior notice."]
    assert "not legal advice" in result.disclaimer
    assert "sign" in result.disclaimer or "act on" in result.disclaimer


def test_summarize_document_never_advises_prompt_says_describe_not_advise() -> None:
    """The prompt itself must carry the describe-don't-advise instruction —
    checked directly against the system prompt text, not just asserted in a
    docstring."""
    from generation.summarize import _SYSTEM_PROMPT

    assert "never advise" in _SYSTEM_PROMPT.lower() or "must never advise" in _SYSTEM_PROMPT.lower()
    assert "describe" in _SYSTEM_PROMPT.lower()


def test_summarize_document_retries_once_on_invalid_schema_then_succeeds() -> None:
    provider = _StubProvider(["not valid json at all", _valid_summary_json()])
    result = summarize_document(
        document_id="userdoc_1",
        filename="lease.txt",
        document_text="This lease is between landlord and tenant.",
        providers=[provider],
    )
    assert result.summary.startswith("This is a rent agreement")
    assert len(provider.calls) == 2
    # The second attempt's prompt must include the correction telling the
    # model its previous response was invalid.
    assert "did not match the required JSON schema" in provider.calls[1].user_content


def test_summarize_document_raises_after_repeated_invalid_schema() -> None:
    provider = _StubProvider(["not valid json", "still not valid json"])
    with pytest.raises(RuntimeError, match="Summarization failed schema validation"):
        summarize_document(
            document_id="userdoc_1",
            filename="lease.txt",
            document_text="This lease is between landlord and tenant.",
            providers=[provider],
        )


def test_summarize_document_falls_back_to_second_provider_on_failure() -> None:
    class _FailingProvider:
        name = "failing"
        model = "x"

        def generate(self, request: GenerationRequest, schema: type) -> str:  # noqa: ARG002
            raise RuntimeError("provider unavailable")

    working = _StubProvider([_valid_summary_json()])
    result = summarize_document(
        document_id="userdoc_1",
        filename="lease.txt",
        document_text="This lease is between landlord and tenant.",
        providers=[_FailingProvider(), working],
    )
    assert result.document_id == "userdoc_1"
    assert len(working.calls) == 1
