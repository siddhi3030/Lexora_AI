"""
Request-scoped DB session dependency for FastAPI routes.

Reuses `ingestion.db.get_session` (a plain sync SQLAlchemy session over the
psycopg3 dialect) rather than introducing a parallel async engine.
`app/config.py`'s `database_url` setting was written with the asyncpg
dialect for a future async layer that Phase 6/7/8 never actually built —
every real DB-touching module (retrieval, generation, ingestion, and their
tests) already standardized on `ingestion.db`'s sync session, so routes
match that rather than adding a second, inconsistent DB access path. Route
handlers below are plain `def`, not `async def` — FastAPI runs sync
handlers in a threadpool, which is the correct way to mix a sync session
with an async framework without blocking the event loop.
"""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy.orm import Session

from ingestion.db import get_session


def get_db() -> Generator[Session, None, None]:
    db = get_session()
    try:
        yield db
    finally:
        db.close()
