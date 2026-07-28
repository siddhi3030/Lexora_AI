"""
Jurisdiction-gate tests (Phase 8): forum enforcement and date-currency
surfacing in generation/pipeline.py's `_generate_standard_answer`. Uses an
in-memory Document/Chunk and a stub LLMProvider — no DB, no network,
mirroring how generation/citation_gate.py etc. are tested elsewhere.
"""

from __future__ import annotations

import datetime as dt
import json

from generation.pipeline import (
    _CODE_ON_WAGES_ROLLOUT_LIMITATION,
    _DATE_CURRENCY_LIMITATION_TEMPLATE,
    _FORUM_UNCONFIRMED_LIMITATION,
    _generate_standard_answer,
)
from generation.providers import GenerationRequest
from ingestion.db_models import Chunk, Document
from retrieval.pipeline import RankedResult, SearchResponse

CHUNK_TEXT = "Every employer shall pay wages before the expiry of the seventh day."


def _make_chunk(*, effective_date_is_simplified: bool) -> Chunk:
    doc = Document(
        doc_id="doc_test_v1",
        act_short_title="Payment of Wages Act, 1936",
        jurisdiction="IN",
        source_type="statute",
        citation="Payment of Wages Act, 1936",
        source_url="https://www.indiacode.nic.in/test",
        enactment_date=dt.date(1936, 4, 23),
        effective_date=dt.date(1936, 4, 23),
        effective_date_is_simplified=effective_date_is_simplified,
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
        chunk_id="chunk_test_s5-1",
        doc_id=doc.doc_id,
        section_number="5",
        subsection_number="1",
        section_heading="Time of payment of wages",
        section_path="Payment of Wages Act > Section 5 > Sub-section (1)",
        chunk_text=CHUNK_TEXT,
        citation="Payment of Wages Act, 1936, s. 5(1)",
        source_url="https://www.indiacode.nic.in/test",
        contains_rule_text=True,
        contains_deadline=True,
        contains_exceptions=False,
        content_hash="testhash2",
        embedding=None,
        created_at=dt.datetime.now(dt.UTC),
    )
    chunk.document = doc
    return chunk


def _make_code_on_wages_chunk() -> Chunk:
    doc = Document(
        doc_id="doc_code_on_wages_2019_v1",
        act_short_title="The Code on Wages, 2019",
        jurisdiction="IN",
        source_type="statute",
        citation="The Code on Wages, 2019 (Act No. 29 of 2019)",
        source_url="https://www.indiacode.nic.in/test",
        enactment_date=dt.date(2019, 8, 8),
        effective_date=dt.date(2025, 11, 21),
        effective_date_is_simplified=True,
        practice_areas=["employment_basics"],
        risk_tags=[],
        expected_section_count=1,
        parsed_section_count=1,
        is_parse_complete=True,
        content_hash="testhash3",
        supersedes="doc_payment_of_wages_act_1936_v1",
        is_current=True,
        ingested_at=dt.datetime.now(dt.UTC),
    )
    chunk = Chunk(
        chunk_id="chunk_test_cow_s18-1",
        doc_id=doc.doc_id,
        section_number="18",
        subsection_number="1",
        section_heading="Deductions which may be made from wages",
        section_path="The Code on Wages, 2019 > Section 18 > Sub-section (1)",
        chunk_text="there shall be no deductions from the wages of the employee, except those "
        "as are authorised under this Code.",
        citation="The Code on Wages, 2019, s. 18(1)",
        source_url="https://www.indiacode.nic.in/test",
        contains_rule_text=True,
        contains_deadline=False,
        contains_exceptions=True,
        content_hash="testhash4",
        embedding=None,
        created_at=dt.datetime.now(dt.UTC),
    )
    chunk.document = doc
    return chunk


def _search_response(chunk: Chunk) -> SearchResponse:
    return SearchResponse(
        query="How often must my employer pay my wages?",
        results=[
            RankedResult(
                chunk_id=chunk.chunk_id,
                chunk=chunk,
                rerank_score=None,
                fusion_sources=["citation_exact"],
            )
        ],
        abstain=False,
    )


class _StubProvider:
    name = "stub"
    model = "stub-model-v1"

    def __init__(self, forum: str) -> None:
        self._forum = forum

    def generate(self, request: GenerationRequest, schema: type) -> str:  # noqa: ARG002
        return json.dumps(
            {
                "forum": self._forum,
                "summary": "Wages must be paid within the statutory period.",
                "quotes": [{"source_id": "src_1", "quoted_passage": CHUNK_TEXT}],
                "limitations": ["This is general legal information, not legal advice."],
                "next_steps": ["Contact your District Legal Services Authority."],
                "risk_level": "low",
            }
        )


def test_blank_forum_is_normalized_to_none_and_flagged() -> None:
    chunk = _make_chunk(effective_date_is_simplified=False)
    search_response = _search_response(chunk)

    result = _generate_standard_answer(
        query=search_response.query,
        state="Maharashtra",
        issue_tags=["employment_basics"],
        search_response=search_response,
        personal_results=[],
        providers=[_StubProvider(forum="   ")],
    )

    assert result is not None
    answer, _provider = result
    assert answer.jurisdiction.forum is None
    assert answer.jurisdiction.confidence == "medium"
    assert _FORUM_UNCONFIRMED_LIMITATION in answer.limitations


def test_populated_forum_is_kept_and_not_flagged() -> None:
    chunk = _make_chunk(effective_date_is_simplified=False)
    search_response = _search_response(chunk)

    result = _generate_standard_answer(
        query=search_response.query,
        state="Maharashtra",
        issue_tags=["employment_basics"],
        search_response=search_response,
        personal_results=[],
        providers=[_StubProvider(forum="Labour Commissioner's office")],
    )

    assert result is not None
    answer, _provider = result
    assert answer.jurisdiction.forum == "Labour Commissioner's office"
    assert _FORUM_UNCONFIRMED_LIMITATION not in answer.limitations


def test_simplified_effective_date_adds_date_currency_limitation() -> None:
    chunk = _make_chunk(effective_date_is_simplified=True)
    search_response = _search_response(chunk)

    result = _generate_standard_answer(
        query=search_response.query,
        state="Maharashtra",
        issue_tags=["employment_basics"],
        search_response=search_response,
        personal_results=[],
        providers=[_StubProvider(forum="Labour Commissioner's office")],
    )

    assert result is not None
    answer, _provider = result
    expected = _DATE_CURRENCY_LIMITATION_TEMPLATE.format(title=chunk.citation)
    assert expected in answer.limitations


def test_confirmed_effective_date_adds_no_date_currency_limitation() -> None:
    chunk = _make_chunk(effective_date_is_simplified=False)
    search_response = _search_response(chunk)

    result = _generate_standard_answer(
        query=search_response.query,
        state="Maharashtra",
        issue_tags=["employment_basics"],
        search_response=search_response,
        personal_results=[],
        providers=[_StubProvider(forum="Labour Commissioner's office")],
    )

    assert result is not None
    answer, _provider = result
    assert not any("commencement date" in limitation for limitation in answer.limitations)


class _CodeOnWagesStubProvider:
    """
    Matches this project's "code supplies the facts, model writes prose" pattern: this stub
    stands in for a real model response citing the Code on Wages, 2019, so
    test_code_on_wages_citation_adds_rollout_limitation can prove the rollout-status
    limitation is added deterministically rather than depending on any specific real model
    output — the whole point of the gate is that it doesn't rely on the model volunteering
    this caveat itself (see _CODE_ON_WAGES_ROLLOUT_LIMITATION's own docstring).
    """

    name = "stub"
    model = "stub-model-v1"

    def generate(self, request: GenerationRequest, schema: type) -> str:  # noqa: ARG002
        return json.dumps(
            {
                "forum": "Labour Commissioner's office",
                "summary": "Deductions from wages must be authorised under the Code.",
                "quotes": [
                    {
                        "source_id": "src_1",
                        "quoted_passage": "there shall be no deductions from the wages of the "
                        "employee, except those as are authorised under this Code.",
                    }
                ],
                "limitations": ["This is general legal information, not legal advice."],
                "next_steps": ["Contact your District Legal Services Authority."],
                "risk_level": "low",
            }
        )


def test_code_on_wages_citation_adds_rollout_limitation() -> None:
    chunk = _make_code_on_wages_chunk()
    search_response = _search_response(chunk)

    result = _generate_standard_answer(
        query=search_response.query,
        state="Maharashtra",
        issue_tags=["employment_basics"],
        search_response=search_response,
        personal_results=[],
        providers=[_CodeOnWagesStubProvider()],
    )

    assert result is not None
    answer, _provider = result
    assert _CODE_ON_WAGES_ROLLOUT_LIMITATION in answer.limitations


def test_payment_of_wages_act_citation_alone_adds_no_rollout_limitation() -> None:
    chunk = _make_chunk(effective_date_is_simplified=False)
    search_response = _search_response(chunk)

    result = _generate_standard_answer(
        query=search_response.query,
        state="Maharashtra",
        issue_tags=["employment_basics"],
        search_response=search_response,
        personal_results=[],
        providers=[_StubProvider(forum="Labour Commissioner's office")],
    )

    assert result is not None
    answer, _provider = result
    assert _CODE_ON_WAGES_ROLLOUT_LIMITATION not in answer.limitations
