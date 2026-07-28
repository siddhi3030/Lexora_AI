"""
End-to-end hybrid retrieval: dense + lexical -> RRF fusion -> cross-encoder
rerank -> abstention check. This is the module Phase 7 (generation) will
call; it stops at ranked chunks, never touches prompting or the answer
schema (that's explicitly out of scope for this phase).

Citation-exact matches (see retrieval/lexical.py's citation_lookup) are
treated as authoritative and placed above the reranked results, not blended
into the reranker's ranking. This was a real bug found while testing this
phase, not a design chosen up front: the cross-encoder reliably under-scores
citation-lookup-shaped queries like "Section 15(3) of the Wages Act" (see
ADR-006) enough that it buried an exact section match below unrelated
sections after reranking. An exact section-number match from the database's
own section_number column is ground truth, not a fuzzy signal a reranker
should get to override.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from ingestion.db_models import Chunk
from retrieval.dense import dense_search
from retrieval.embeddings import rerank
from retrieval.fusion import reciprocal_rank_fusion
from retrieval.lexical import citation_lookup, full_text_search

# Empirically set from real cross-encoder scores on this corpus (see
# backend/docs/adr/0006-abstention-threshold.md for the full data): clearly
# relevant query/passage pairs scored -5.7 to +4.5; clearly irrelevant
# pairs (topic genuinely absent from the corpus, e.g. landlord-tenant
# queries against contract-agency text) clustered tightly around -11.2.
# -8.0 sits with real margin on both sides of that gap.
ABSTENTION_THRESHOLD = -8.0

FUSION_CANDIDATE_K = 20
"""How many candidates each of dense/full-text contributes before fusion+rerank."""


@dataclass
class RankedResult:
    chunk_id: str
    chunk: Chunk
    rerank_score: float | None
    """None for citation-exact matches, which bypass reranking entirely."""
    fusion_sources: list[str]
    """Which path(s) surfaced this candidate: "citation_exact", "dense", "full_text"."""


@dataclass
class SearchResponse:
    query: str
    results: list[RankedResult]
    abstain: bool
    abstain_reason: str | None = None


def hybrid_search(
    session: Session, query: str, *, top_k: int = 5, state: str | None = None
) -> SearchResponse:
    """
    state: restricts retrieval to national sources plus state-specific sources whose
    jurisdiction matches this state — see retrieval/dense.py::dense_search's docstring for the
    exact semantics. Added when a state-specific source (e.g. a Delhi Shops & Establishments
    Act) was first ingested: without this, a state-scoped document could surface for any
    state's query, since retrieval was otherwise fully jurisdiction-blind. `state=None` (the
    default) applies no filter, for backward compatibility with any caller that hasn't been
    updated to pass one — in production code, generate() and scan_document() always pass a
    real, already-confirmed state by the time they call this (their own needs_state gate runs
    first), so this is never silently skipped on a real request.
    """
    citation_hits = citation_lookup(session, query, k=top_k, state=state)
    citation_chunk_ids = {h.chunk_id for h in citation_hits}

    results: list[RankedResult] = [
        RankedResult(
            chunk_id=h.chunk_id, chunk=h.chunk, rerank_score=None, fusion_sources=["citation_exact"]
        )
        for h in citation_hits
    ]

    remaining_slots = max(0, top_k - len(results))
    if remaining_slots > 0:
        dense_hits = [
            h
            for h in dense_search(session, query, k=FUSION_CANDIDATE_K, state=state)
            if h.chunk_id not in citation_chunk_ids
        ]
        text_hits = [
            h
            for h in full_text_search(session, query, k=FUSION_CANDIDATE_K, state=state)
            if h.chunk_id not in citation_chunk_ids
        ]

        fused = reciprocal_rank_fusion(
            [(h.chunk_id, h.chunk) for h in dense_hits],
            [(h.chunk_id, h.chunk) for h in text_hits],
            labels=["dense", "full_text"],
        )

        if fused:
            candidates = fused[: FUSION_CANDIDATE_K * 2]
            rerank_scores = rerank(query, [c.chunk.chunk_text for c in candidates])
            reranked = sorted(
                zip(candidates, rerank_scores, strict=True), key=lambda pair: pair[1], reverse=True
            )[:remaining_slots]
            results.extend(
                RankedResult(
                    chunk_id=c.chunk_id, chunk=c.chunk, rerank_score=score, fusion_sources=c.sources
                )
                for c, score in reranked
            )

    if citation_hits:
        # An exact section-number match is ground truth — no confidence
        # question to abstain over.
        return SearchResponse(query=query, results=results, abstain=False)

    if not results:
        return SearchResponse(
            query=query, results=[], abstain=True, abstain_reason="no_candidates_retrieved"
        )

    top_score = results[0].rerank_score
    if top_score is None or top_score < ABSTENTION_THRESHOLD:
        return SearchResponse(
            query=query,
            results=results,
            abstain=True,
            abstain_reason="insufficient_retrieval_confidence",
        )

    return SearchResponse(query=query, results=results, abstain=False)
