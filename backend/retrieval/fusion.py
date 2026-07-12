"""Reciprocal Rank Fusion — merges the dense and lexical candidate lists."""

from __future__ import annotations

from dataclasses import dataclass

from ingestion.db_models import Chunk

# Standard RRF constant (Cormack et al.'s original TREC work used 60);
# not tuned further for this corpus size — 572 chunks and single-digit
# candidate-list lengths don't give a meaningful signal to tune against.
RRF_K = 60


@dataclass
class FusedCandidate:
    chunk_id: str
    chunk: Chunk
    rrf_score: float
    sources: list[str]
    """Which retrieval path(s) contributed this candidate, e.g. ["dense", "lexical"]."""


def reciprocal_rank_fusion(
    *ranked_lists: list[tuple[str, Chunk]],
    labels: list[str],
) -> list[FusedCandidate]:
    """
    Each entry in ranked_lists is a list of (chunk_id, chunk) already sorted
    best-first by its own retrieval path. Returns candidates sorted by
    fused RRF score, best first.
    """
    scores: dict[str, float] = {}
    chunks: dict[str, Chunk] = {}
    sources: dict[str, list[str]] = {}

    for label, ranked in zip(labels, ranked_lists, strict=True):
        for rank, (chunk_id, chunk) in enumerate(ranked, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (RRF_K + rank)
            chunks[chunk_id] = chunk
            sources.setdefault(chunk_id, []).append(label)

    fused = [
        FusedCandidate(chunk_id=cid, chunk=chunks[cid], rrf_score=score, sources=sources[cid])
        for cid, score in scores.items()
    ]
    fused.sort(key=lambda c: c.rrf_score, reverse=True)
    return fused
