"""
Tiny, hand-written, idempotent schema patches for columns added to a
table that already existed in a running deployment — this project
deliberately has no Alembic (ingestion/db.py's docstring), and
`Base.metadata.create_all()` only creates missing *tables*, never adds a
missing *column* to a table that's already there. Each function here
must be safe to call on every startup, same contract as
`create_all_tables()`/`apply_row_level_security()` right next to it in
app/main.py.
"""

from __future__ import annotations

from sqlalchemy import Engine


def apply_pending_migrations(engine: Engine) -> None:
    """Runs as the admin (superuser) role, same as create_all_tables() —
    ALTER TABLE needs privileges lexora_app deliberately doesn't have."""
    with engine.begin() as conn:
        # Part A (consent copy fix): tracks which consent-copy version a
        # user actually confirmed — see accounts/db_models.py's User
        # docstring and accounts/consent.py's CURRENT_DOCUMENT_CONSENT_VERSION.
        conn.exec_driver_sql(
            "ALTER TABLE users ADD COLUMN IF NOT EXISTS document_llm_consent_version INTEGER"
        )
