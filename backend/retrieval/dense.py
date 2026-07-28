"""
Dense (semantic) retrieval: pgvector cosine-distance search over the
embedding column populated by retrieval/embed.py. Embeddings are stored
normalized (retrieval/embeddings.py), so cosine distance and inner-product
ranking agree — cosine is used because pgvector's `<=>` operator is the
most legible for that.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ingestion.db_models import Chunk, Document
from retrieval.embeddings import embed_query


@dataclass
class DenseHit:
    chunk_id: str
    score: float
    """Cosine similarity in [-1, 1] (1 = identical direction); higher is better."""
    chunk: Chunk


def dense_search(
    session: Session, query: str, *, k: int = 10, state: str | None = None
) -> list[DenseHit]:
    """
    state: when given, restricts eligible chunks to national sources
    (`Document.jurisdiction == "IN"`) plus state-specific sources whose
    jurisdiction exactly matches this state (e.g. a Delhi Shops &
    Establishments Act chunk is only eligible for a Delhi query) — see
    retrieval/pipeline.py's hybrid_search docstring for why this exists.
    `state=None` (the default) applies no jurisdiction filter at all, for
    backward compatibility with callers that don't have a confirmed state
    yet (there are currently none in production code — generate() and
    scan_document() both only reach retrieval after their own
    needs_state gate has already resolved a real state).
    """
    query_vector = embed_query(query)
    # pgvector's cosine_distance = 1 - cosine_similarity; convert back so
    # callers work with a "higher is better" score like every other signal
    # in this package.
    distance_col = Chunk.embedding.cosine_distance(query_vector)
    stmt = select(Chunk, distance_col.label("distance"))
    if state is not None:
        stmt = stmt.join(Document, Chunk.doc_id == Document.doc_id).where(
            or_(Document.jurisdiction == "IN", Document.jurisdiction == state)
        )
    stmt = stmt.order_by(distance_col).limit(k)
    rows = session.execute(stmt).all()
    return [
        DenseHit(chunk_id=chunk.chunk_id, score=1.0 - distance, chunk=chunk)
        for chunk, distance in rows
    ]
