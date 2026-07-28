"""
Unit tests for scan/risk_flagging.py — the citation-gated core of
Document Scan & Risk Flagging. Mirrors test_pipeline.py's isolation
style: a stub LLMProvider and a monkeypatched hybrid_search (an
in-memory SearchResponse/Chunk, no real DB or network), since the point
here is proving the retrieval-then-citation-gate wiring, not re-testing
hybrid_search itself (already covered in tests/test_retrieval_pipeline.py
equivalents) or a real LLM's behavior.
"""

from __future__ import annotations

import datetime as dt
import json

import pytest

from generation.providers import GenerationRequest
from ingestion.db_models import Chunk, Document
from retrieval.pipeline import RankedResult, SearchResponse
from scan import risk_flagging
from scan.model_content import ModelScanConcern, ModelScanFacts

REAL_CHUNK_TEXT = (
    "No deduction shall be made from the wages of an employed person except as authorised by "
    "this Act as a fine for acts and omissions specified by the employer."
)


def _make_chunk() -> Chunk:
    doc = Document(
        doc_id="doc_test_v1",
        act_short_title="Payment of Wages Act, 1936",
        jurisdiction="IN",
        source_type="statute",
        citation="Payment of Wages Act, 1936",
        source_url="https://www.indiacode.nic.in/test",
        enactment_date=dt.date(1936, 4, 23),
        effective_date=dt.date(1936, 4, 23),
        effective_date_is_simplified=False,
        practice_areas=["employment_basics"],
        risk_tags=[],
        expected_section_count=1,
        parsed_section_count=1,
        is_parse_complete=True,
        content_hash="testhash",
        supersedes=None,
        is_current=True,
        ingested_at=dt.datetime.now(dt.UTC),
    )
    chunk = Chunk(
        chunk_id="chunk_test_s7",
        doc_id=doc.doc_id,
        section_number="7",
        subsection_number=None,
        section_heading="Deductions which may be made from wages",
        section_path="Payment of Wages Act > Section 7",
        chunk_text=REAL_CHUNK_TEXT,
        citation="Payment of Wages Act, 1936, s. 7",
        source_url="https://www.indiacode.nic.in/test",
        contains_rule_text=True,
        contains_deadline=False,
        contains_exceptions=True,
        content_hash="testhash2",
        embedding=None,
        created_at=dt.datetime.now(dt.UTC),
    )
    chunk.document = doc
    return chunk


def _concern(query: str = "employer deducting wages as a fine") -> ModelScanConcern:
    return ModelScanConcern(
        clause_text="Rs. 500 will be deducted from your wages as a fine for lateness.",
        concern_description="The fine deduction may exceed what the Act allows employers to do.",
        search_query=query,
    )


class _StubFlagsProvider:
    name = "stub"
    model = "stub-model-v1"

    def __init__(self, quoted_passage: str) -> None:
        self._quoted_passage = quoted_passage
        self.call_count = 0

    def generate(self, request: GenerationRequest, schema: type) -> str:  # noqa: ARG002
        self.call_count += 1
        return json.dumps(
            {
                "flags": [
                    {
                        "concern_index": 0,
                        "source_id": "c0_src_1",
                        "quoted_passage": self._quoted_passage,
                        "explanation": "This deduction looks like an unauthorised fine.",
                        "severity": "medium",
                    }
                ]
            }
        )


class _NeverCalledProvider:
    name = "stub-never"
    model = "stub-model-v1"

    def generate(self, request: GenerationRequest, schema: type) -> str:  # noqa: ARG002
        raise AssertionError("LLM provider must not be called when retrieval found nothing")


def test_ground_flags_keeps_a_genuinely_verified_quote(monkeypatch: pytest.MonkeyPatch) -> None:
    chunk = _make_chunk()
    monkeypatch.setattr(
        risk_flagging,
        "hybrid_search",
        lambda session, query, *, top_k, state=None: SearchResponse(  # noqa: ARG005
            query=query,
            results=[
                RankedResult(
                    chunk_id=chunk.chunk_id, chunk=chunk, rerank_score=1.0, fusion_sources=["dense"]
                )
            ],
            abstain=False,
        ),
    )
    provider = _StubFlagsProvider(quoted_passage=REAL_CHUNK_TEXT)

    grounded, dropped = risk_flagging.ground_flags(
        session=None,  # type: ignore[arg-type]
        concerns=[_concern()],
        providers=[provider],
    )

    assert dropped == 0
    assert len(grounded) == 1
    flag = grounded[0]
    assert flag.quoted_passage == REAL_CHUNK_TEXT
    assert flag.source_meta["title"] == chunk.citation
    assert flag.severity == "medium"
    assert provider.call_count == 1  # verified on the first attempt, no retry needed


def test_ground_flags_drops_a_fabricated_quote_after_retry(monkeypatch: pytest.MonkeyPatch) -> None:
    chunk = _make_chunk()
    monkeypatch.setattr(
        risk_flagging,
        "hybrid_search",
        lambda session, query, *, top_k, state=None: SearchResponse(  # noqa: ARG005
            query=query,
            results=[
                RankedResult(
                    chunk_id=chunk.chunk_id, chunk=chunk, rerank_score=1.0, fusion_sources=["dense"]
                )
            ],
            abstain=False,
        ),
    )
    provider = _StubFlagsProvider(quoted_passage="This sentence is not in the real chunk at all.")

    grounded, dropped = risk_flagging.ground_flags(
        session=None,  # type: ignore[arg-type]
        concerns=[_concern()],
        providers=[provider],
    )

    assert grounded == []
    assert dropped == 1
    assert provider.call_count == risk_flagging.MAX_FLAGS_ATTEMPTS  # retried, then gave up


def test_ground_flags_drops_concern_with_no_llm_call_when_retrieval_abstains(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        risk_flagging,
        "hybrid_search",
        lambda session, query, *, top_k, state=None: SearchResponse(  # noqa: ARG005
            query=query, results=[], abstain=True, abstain_reason="no_candidates_retrieved"
        ),
    )

    grounded, dropped = risk_flagging.ground_flags(
        session=None,  # type: ignore[arg-type]
        concerns=[_concern()],
        providers=[_NeverCalledProvider()],
    )

    assert grounded == []
    assert dropped == 1


def test_ground_flags_with_no_concerns_returns_empty_without_calling_hybrid_search(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _fail_if_called(session, query, *, top_k):  # noqa: ARG001
        raise AssertionError("hybrid_search must not be called with zero candidate concerns")

    monkeypatch.setattr(risk_flagging, "hybrid_search", _fail_if_called)

    grounded, dropped = risk_flagging.ground_flags(
        session=None,  # type: ignore[arg-type]
        concerns=[],
        providers=[_NeverCalledProvider()],
    )

    assert grounded == []
    assert dropped == 0


class _StubFactsProvider:
    name = "stub"
    model = "stub-model-v1"

    def __init__(self, num_concerns: int) -> None:
        self._num_concerns = num_concerns

    def generate(self, request: GenerationRequest, schema: type) -> str:  # noqa: ARG002
        return json.dumps(
            {
                "document_type": "eviction notice",
                "summary": "A notice asking the tenant to vacate within 15 days.",
                "parties": ["Landlord: R. Sharma", "Tenant: A. Iyer"],
                "key_dates": ["01/09/2026"],
                "amounts": ["Rs. 50,000"],
                "deadlines": ["15 days"],
                "candidate_concerns": [
                    {
                        "clause_text": f"clause {i}",
                        "concern_description": f"concern {i}",
                        "search_query": f"query {i}",
                    }
                    for i in range(self._num_concerns)
                ],
            }
        )


def test_extract_facts_and_concerns_parses_a_valid_response() -> None:
    facts = risk_flagging.extract_facts_and_concerns(
        "NOTICE TO VACATE ...", providers=[_StubFactsProvider(num_concerns=2)]
    )
    assert isinstance(facts, ModelScanFacts)
    assert facts.document_type == "eviction notice"
    assert len(facts.candidate_concerns) == 2


def test_extract_facts_and_concerns_truncates_excess_candidate_concerns() -> None:
    facts = risk_flagging.extract_facts_and_concerns(
        "NOTICE TO VACATE ...",
        providers=[_StubFactsProvider(num_concerns=risk_flagging.MAX_CANDIDATE_CONCERNS + 5)],
    )
    assert len(facts.candidate_concerns) == risk_flagging.MAX_CANDIDATE_CONCERNS


def test_extract_facts_and_concerns_raises_when_every_provider_fails() -> None:
    class _AlwaysFailsProvider:
        name = "stub-failing"
        model = "stub-model-v1"

        def generate(self, request: GenerationRequest, schema: type) -> str:  # noqa: ARG002
            raise RuntimeError("stubbed provider outage")

    with pytest.raises(RuntimeError):
        risk_flagging.extract_facts_and_concerns("text", providers=[_AlwaysFailsProvider()])
