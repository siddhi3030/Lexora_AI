"""
Dense (semantic) retrieval: pgvector cosine-distance search over the
embedding column populated by retrieval/embed.py. Embeddings are stored
normalized (retrieval/embeddings.py), so cosine distance and inner-product
ranking agree — cosine is used because pgvector's `<=>` operator is the
most legible for that.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from ingestion.db_models import Chunk
from retrieval.embeddings import embed_query


@dataclass
class DenseHit:
    chunk_id: str
    score: float
    """Cosine similarity in [-1, 1] (1 = identical direction); higher is better."""
    chunk: Chunk


def dense_search(session: Session, query: str, *, k: int = 10) -> list[DenseHit]:
    query_vector = embed_query(query)
    # pgvector's cosine_distance = 1 - cosine_similarity; convert back so
    # callers work with a "higher is better" score like every other signal
    # in this package.
    distance_col = Chunk.embedding.cosine_distance(query_vector)
    rows = session.execute(
        select(Chunk, distance_col.label("distance")).order_by(distance_col).limit(k)
    ).all()
    return [
        DenseHit(chunk_id=chunk.chunk_id, score=1.0 - distance, chunk=chunk)
        for chunk, distance in rows
    ]
