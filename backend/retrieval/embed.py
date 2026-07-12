"""
Backfills the `chunks.embedding` column for every row that doesn't have
one yet. Idempotent and safe to re-run: only NULL-embedding rows are
selected, so a partial/interrupted run just picks up where it left off,
and a full re-run after this phase's initial backfill is a no-op.
"""

from __future__ import annotations

from sqlalchemy import select

from ingestion.db import get_session
from ingestion.db_models import Chunk
from retrieval.embeddings import embed_passages

BATCH_SIZE = 32


def populate_embeddings() -> tuple[int, int]:
    """Returns (embedded_count, remaining_null_count_before_this_call)."""
    session = get_session()
    try:
        rows = session.scalars(select(Chunk).where(Chunk.embedding.is_(None))).all()
        remaining = len(rows)
        embedded = 0

        for start in range(0, len(rows), BATCH_SIZE):
            batch = rows[start : start + BATCH_SIZE]
            vectors = embed_passages([r.chunk_text for r in batch])
            for row, vector in zip(batch, vectors, strict=True):
                row.embedding = vector
            session.commit()
            embedded += len(batch)

        return embedded, remaining
    finally:
        session.close()


if __name__ == "__main__":
    embedded, remaining = populate_embeddings()
    print(f"embedded {embedded} chunks (were {remaining} with NULL embedding before this run)")
