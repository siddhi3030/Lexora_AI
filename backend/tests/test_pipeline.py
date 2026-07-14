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
