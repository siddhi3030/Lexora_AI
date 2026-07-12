"""
Sync SQLAlchemy engine for ingestion — a separate concern from the FastAPI
app's async engine (app/config.py), which ingestion CLI runs don't share a
process with. Reads the same DATABASE_URL env var / .env file and swaps the
driver to the sync psycopg3 dialect; falls back to the docker-compose
credentials from Phase 4 if unset.
"""

from __future__ import annotations

import os
from pathlib import Path

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from ingestion.db_models import Base

_DEFAULT_URL = "postgresql://lexora:lexora@localhost:5432/lexora"


def _load_dotenv_database_url() -> str | None:
    env_path = Path(__file__).parent.parent / ".env"
    if not env_path.exists():
        return None
    for line in env_path.read_text().splitlines():
        if line.strip().startswith("DATABASE_URL="):
            return line.split("=", 1)[1].strip()
    return None


def sync_database_url() -> str:
    raw = os.environ.get("DATABASE_URL") or _load_dotenv_database_url() or _DEFAULT_URL
    # app/config.py's default uses the asyncpg dialect; ingestion runs
    # synchronously via psycopg3 instead.
    return raw.replace("postgresql+asyncpg://", "postgresql+psycopg://").replace(
        "postgresql://", "postgresql+psycopg://", 1
    )


_engine: Engine | None = None


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = create_engine(sync_database_url(), future=True)
    return _engine


def get_session() -> Session:
    return sessionmaker(bind=get_engine(), future=True)()


def create_all_tables() -> None:
    """
    Creates the ingestion tables (and enables pgvector) if they don't exist
    yet. Idempotent — safe to call on every CLI invocation.
    """
    engine = get_engine()
    with engine.begin() as conn:
        conn.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS vector")
    Base.metadata.create_all(engine)
