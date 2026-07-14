"""
Personal-document retrieval — the ONLY code that touches
`user_document_chunks` (Layer 1 isolation, same pattern as
accounts/repository.py: `user_id` is a mandatory keyword-only argument,
and this function calls `set_current_user` itself as its first action so
Layer 2 — Postgres RLS, accounts/rls.py — is engaged automatically too,
not left as a step a caller has to remember separately).
Deliberately kept structurally separate from retrieval/pipeline.py's
`hybrid_search()`, which stays completely unchanged and continues to
search only the shared public `chunks` table — unauthenticated/no-account
queries are entirely unaffected by this feature's existence, and there is
no code path by which a query for one user could reach another's
document chunks through the public search functions (dense_search/
full_text_search never see user_document_chunks at all).

Dense-only, not hybrid: a per-user document set is typically small (a
handful of uploads, not a 587-chunk statute corpus), so lexical/citation-
exact search doesn't add much, and keeping this simple avoids forcing
personal and public embeddings through one unified ranking pass for a
first version — generation/pipeline.py merges the two labeled result
sets after each is independently ranked.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from accounts.db_models import UserDocumentChunk
from accounts.rls import set_current_user
from retrieval.embeddings import embed_query, rerank

PERSONAL_CANDIDATE_K = 20
PERSONAL_ABSTENTION_THRESHOLD = -8.0
"""Same empirically-derived threshold as retrieval/pipeline.py's public search
(ADR-006) — same reranker model, same corpus-independent score meaning."""


@dataclass
class PersonalRankedResult:
    chunk_id: str
    chunk: UserDocumentChunk
    rerank_score: float


def personal_document_search(
    session: Session, query: str, *, user_id: str, k: int = 5
) -> list[PersonalRankedResult]:
    set_current_user(session, user_id)
    query_vector = embed_query(query)
    distance_col = UserDocumentChunk.embedding.cosine_distance(query_vector)
    candidates = list(
        session.execute(
            select(UserDocumentChunk)
            .where(UserDocumentChunk.user_id == user_id)
            .order_by(distance_col)
            .limit(PERSONAL_CANDIDATE_K)
        ).scalars()
    )
    if not candidates:
        return []

    scores = rerank(query, [c.chunk_text for c in candidates])
    ranked = sorted(zip(candidates, scores, strict=True), key=lambda pair: pair[1], reverse=True)
    return [
        PersonalRankedResult(chunk_id=c.chunk_id, chunk=c, rerank_score=score)
        for c, score in ranked[:k]
        if score >= PERSONAL_ABSTENTION_THRESHOLD
    ]
