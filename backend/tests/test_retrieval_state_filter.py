"""
State-jurisdiction retrieval filter (2026-07-28 corpus expansion). Real,
live-DB test against the actual ingested Delhi Shops and Establishments
Act, 1954 — this project's first state-level source — mirroring
tests/test_pipeline_language.py's precedent of a real retrieval-parity
test against the live Postgres rather than a synthetic in-memory fixture,
since the whole point here is proving the SQL-level jurisdiction filter
(retrieval/pipeline.py::hybrid_search's `state` parameter) actually
behaves correctly against real data, not just that the Python plumbing
compiles.

Before this filter existed, retrieval was fully jurisdiction-blind: any
chunk could surface for any query regardless of state, which was
harmless while every ingested source was a central Act (uniformly
applicable across India) but became a real correctness risk the moment
a state-specific Act was ingested — a Karnataka query could otherwise be
confidently answered using Delhi-only law with nothing to catch it.
"""

from __future__ import annotations

from ingestion.db import get_session
from retrieval.pipeline import hybrid_search

_DELHI_HOURS_QUERY = "How many hours a day can a shop in Delhi require its employees to work?"


def test_delhi_query_retrieves_delhi_shops_act() -> None:
    session = get_session()
    try:
        response = hybrid_search(session, _DELHI_HOURS_QUERY, top_k=5, state="Delhi")
        assert not response.abstain
        assert any(
            "Delhi Shops and Establishments Act" in r.chunk.citation for r in response.results
        )
    finally:
        session.close()


def test_same_query_with_a_different_state_never_retrieves_the_delhi_shops_act() -> None:
    """The exact same query text, with a different confirmed state, must never surface the
    Delhi-only Act — proving the filter is doing real work, not just coincidentally never
    triggering because the query itself already mentions "Delhi"."""
    session = get_session()
    try:
        response = hybrid_search(session, _DELHI_HOURS_QUERY, top_k=5, state="Karnataka")
        assert not any(
            "Delhi Shops and Establishments Act" in r.chunk.citation for r in response.results
        )
    finally:
        session.close()


def test_no_state_filter_can_still_surface_the_delhi_shops_act() -> None:
    """state=None (the default, backward-compatible path) applies no jurisdiction filter at
    all — confirms the filter is opt-in per call, not a blanket restriction that would make
    the Delhi Shops Act unreachable for callers that don't pass a state."""
    session = get_session()
    try:
        response = hybrid_search(session, _DELHI_HOURS_QUERY, top_k=5)
        assert any(
            "Delhi Shops and Establishments Act" in r.chunk.citation for r in response.results
        )
    finally:
        session.close()


def test_central_act_still_retrievable_alongside_a_state_filter() -> None:
    """A state filter must never accidentally exclude central (jurisdiction="IN") sources —
    only state-scoped documents whose state doesn't match are filtered."""
    session = get_session()
    try:
        response = hybrid_search(
            session, "Can my employer fine me, and how much?", top_k=5, state="Delhi"
        )
        assert not response.abstain
        assert any(r.chunk.document.jurisdiction == "IN" for r in response.results)
    finally:
        session.close()
