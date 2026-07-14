"""
Sync SQLAlchemy engine for ingestion — a separate concern from the FastAPI
app's async engine (app/config.py), which ingestion CLI runs don't share a
process with. Reads the same DATABASE_URL env var / .env file and swaps the
driver to the sync psycopg3 dialect; falls back to the docker-compose
credentials from Phase 4 if unset.

Two roles, two engines (Feature #5): `DATABASE_URL` (default, `get_engine`/
`get_session`) connects as `lexora_app`, a genuinely non-superuser,
non-BYPASSRLS Postgres role — this is what every regular query in the app
uses, and it's the ONLY way accounts/rls.py's Row-Level Security policies
have any effect at all. `ADMIN_DATABASE_URL` (`get_admin_engine`) connects
as `lexora`, the Postgres bootstrap superuser created by the official
Docker image's POSTGRES_USER — used only for schema-changing setup
(create_all_tables, apply_row_level_security), never for regular request
handling.

This split exists because of a real bug found writing Feature #5's
isolation tests: Postgres superusers unconditionally bypass Row-Level
Security, regardless of FORCE ROW LEVEL SECURITY — not a config option,
not overridable. `lexora` is specifically the Postgres bootstrap role
(`POSTGRES_USER` in docker-compose.yml), and Postgres refuses to ever
strip SUPERUSER from that specific role
(`ALTER ROLE lexora NOSUPERUSER` -> "the bootstrap user must have the
SUPERUSER attribute"). So RLS could never do anything at all until queries
ran as a genuinely different, non-superuser role — see
db/init.sh for where `lexora_app` is created and granted privileges.
"""

from __future__ import annotations

import os
from pathlib import Path

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from ingestion.db_models import Base

_DEFAULT_URL = "postgresql://lexora_app:lexora_app@localhost:5432/lexora"
_DEFAULT_ADMIN_URL = "postgresql://lexora:lexora@localhost:5432/lexora"


def _load_dotenv_value(var_name: str) -> str | None:
    env_path = Path(__file__).parent.parent / ".env"
    if not env_path.exists():
        return None
    for line in env_path.read_text().splitlines():
        if line.strip().startswith(f"{var_name}="):
            return line.split("=", 1)[1].strip()
    return None


def _to_sync_dialect(raw: str) -> str:
    # app/config.py's default uses the asyncpg dialect; ingestion (and
    # everything built on this module) runs synchronously via psycopg3.
    return raw.replace("postgresql+asyncpg://", "postgresql+psycopg://").replace(
        "postgresql://", "postgresql+psycopg://", 1
    )


def sync_database_url() -> str:
    raw = os.environ.get("DATABASE_URL") or _load_dotenv_value("DATABASE_URL") or _DEFAULT_URL
    return _to_sync_dialect(raw)


def admin_database_url() -> str:
    raw = (
        os.environ.get("ADMIN_DATABASE_URL")
        or _load_dotenv_value("ADMIN_DATABASE_URL")
        or _DEFAULT_ADMIN_URL
    )
    return _to_sync_dialect(raw)


_engine: Engine | None = None
_admin_engine: Engine | None = None


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = create_engine(sync_database_url(), future=True)
    return _engine


def get_admin_engine() -> Engine:
    global _admin_engine
    if _admin_engine is None:
        _admin_engine = create_engine(admin_database_url(), future=True)
    return _admin_engine


def get_session() -> Session:
    return sessionmaker(bind=get_engine(), future=True)()


def create_all_tables() -> None:
    """
    Creates the ingestion tables (and enables pgvector) if they don't exist
    yet. Idempotent — safe to call on every CLI invocation. Runs as the
    admin (superuser) role: CREATE EXTENSION and CREATE TABLE both need
    privileges `lexora_app` deliberately doesn't have.
    """
    engine = get_admin_engine()
    with engine.begin() as conn:
        conn.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS vector")
    Base.metadata.create_all(engine)
