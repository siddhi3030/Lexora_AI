import json

import pytest

from generation.clause_diff import diff_documents
from generation.compare import (
    DocumentComparison,
    ModelGeneratedComparisonNarrative,
    _build_user_content,
    compare_documents,
)
from generation.providers import GenerationRequest

DOC_A = "1. Rent: Rs. 15,000 per month.\n2. Pets: No pets allowed."
DOC_B_CHANGED = "1. Rent: Rs. 18,000 per month.\n2. Pets: No pets allowed."


def _valid_narrative_json() -> str:
    return json.dumps(
        {
            "comparison_summary": "The two documents differ in rent amount.",
            "risk_shifts": ["Document B's rent is higher, increasing tenant cost."],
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


class _NeverCalledProvider:
    name = "never-called"
    model = "x"

    def generate(self, request: GenerationRequest, schema: type) -> str:  # noqa: ARG002
        raise AssertionError("no LLM call should happen when the deterministic diff is empty")


def test_no_differences_makes_zero_llm_calls_and_returns_a_deterministic_result() -> None:
    """The root-cause fix: comparing identical documents must never reach a model at all —
    there is nothing to describe, and nothing for a model to (mis)report."""
    result = compare_documents(
        document_a_id="doc_a",
        document_a_filename="a.txt",
        document_b_id="doc_b",
        document_b_filename="b.txt",
        text_a=DOC_A,
        text_b=DOC_A,
        providers=[_NeverCalledProvider()],
    )
    assert result.only_in_a == []
    assert result.only_in_b == []
    assert result.changed == []
    assert result.risk_shifts == []
    assert "no differences found" in result.comparison_summary.lower()


def test_wrap_untrusted_is_applied_to_the_deterministic_diff_content() -> None:
    diff = diff_documents(DOC_A, DOC_B_CHANGED)
    content = _build_user_content(diff)
    assert "<<<CLAUSES_ONLY_IN_A>>>" in content
    assert "<<<CLAUSES_ONLY_IN_B>>>" in content
    assert "<<<CHANGED_CLAUSES>>>" in content
    assert "Rs. 18,000" in content


def test_compare_documents_returns_code_computed_diff_and_model_written_narrative() -> None:
    provider = _StubProvider([_valid_narrative_json()])
    result = compare_documents(
        document_a_id="doc_a",
        document_a_filename="a.txt",
        document_b_id="doc_b",
        document_b_filename="b.txt",
        text_a=DOC_A,
        text_b=DOC_B_CHANGED,
        providers=[provider],
    )

    assert isinstance(result, DocumentComparison)
    assert result.document_a_id == "doc_a"
    assert result.document_a_filename == "a.txt"
    assert result.document_b_id == "doc_b"
    assert result.document_b_filename == "b.txt"
    # only_in_a/only_in_b/changed are code-computed from the real clause diff, not the
    # (stubbed) model response — this is the actual fix, checked directly.
    assert result.only_in_a == []
    assert result.only_in_b == []
    assert len(result.changed) == 1
    assert "Rs. 15,000" in result.changed[0]
    assert "Rs. 18,000" in result.changed[0]
    # comparison_summary/risk_shifts are the model's prose, from the stub.
    assert result.comparison_summary == "The two documents differ in rent amount."
    assert result.risk_shifts == ["Document B's rent is higher, increasing tenant cost."]
    assert "not legal advice" in result.disclaimer


def test_model_cannot_fabricate_only_in_a_only_in_b_or_changed() -> None:
    """Even if a stubbed/compromised model returned extra fields, ModelGeneratedComparisonNarrative
    only has comparison_summary/risk_shifts — there is no field for the model to populate
    only_in_a/only_in_b/changed with, structurally, not just by convention."""
    assert set(ModelGeneratedComparisonNarrative.model_fields) == {
        "comparison_summary",
        "risk_shifts",
    }


def test_compare_documents_retries_once_on_invalid_schema_then_succeeds() -> None:
    provider = _StubProvider(["not valid json", _valid_narrative_json()])
    result = compare_documents(
        document_a_id="doc_a",
        document_a_filename="a.txt",
        document_b_id="doc_b",
        document_b_filename="b.txt",
        text_a=DOC_A,
        text_b=DOC_B_CHANGED,
        providers=[provider],
    )
    assert result.comparison_summary == "The two documents differ in rent amount."
    assert len(provider.calls) == 2


def test_compare_documents_raises_after_repeated_invalid_schema() -> None:
    provider = _StubProvider(["not valid json", "still not valid"])
    with pytest.raises(RuntimeError, match="Comparison failed schema validation"):
        compare_documents(
            document_a_id="doc_a",
            document_a_filename="a.txt",
            document_b_id="doc_b",
            document_b_filename="b.txt",
            text_a=DOC_A,
            text_b=DOC_B_CHANGED,
            providers=[provider],
        )
