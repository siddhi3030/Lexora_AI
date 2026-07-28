"""
Postgres Row-Level Security — Layer 2 of the two-layer isolation design
(Layer 1 is accounts/repository.py's mandatory-keyword-only `user_id`).
Applied idempotently after table creation so even a bug in application
code — a repository function called wrong, a future endpoint that
bypasses the repository layer — still can't leak one user's documents to
another: the database itself refuses.

FORCE ROW LEVEL SECURITY is required, not just ENABLE: Postgres exempts
the table owner from its own RLS policies by default, and the app's own
DB role (`lexora`) owns these tables since it created them — without
FORCE, the policy below would silently do nothing for the app's own
connections, which is the only case that actually matters here. A real,
non-obvious gotcha, not a defensive-but-unnecessary extra line.

`current_setting(..., true)` (the second, `missing_ok` argument) returns
NULL instead of raising if `app.current_user_id` was never set on this
connection — `user_id = NULL` is never true in SQL, so an unset session
variable fails CLOSED (matches zero rows) rather than erroring out or,
worse, matching everything.
"""

from __future__ import annotations

from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

_RLS_TABLES = (
    "user_documents",
    "user_document_chunks",
    # Feature #4 (multi-turn conversation) — same isolation pattern,
    # added here rather than a second RLS-application mechanism.
    "conversations",
    "conversation_messages",
)

CURRENT_USER_SETTING = "app.current_user_id"


def apply_row_level_security(engine: Engine) -> None:
    with engine.begin() as conn:
        for table in _RLS_TABLES:
            conn.execute(text(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY"))
            conn.execute(text(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY"))
            policy_name = f"{table}_isolation"
            exists = conn.execute(
                text("SELECT 1 FROM pg_policies WHERE tablename = :table AND policyname = :policy"),
                {"table": table, "policy": policy_name},
            ).scalar_one_or_none()
            if exists is None:
                conn.execute(
                    text(
                        f"CREATE POLICY {policy_name} ON {table} "
                        f"USING (user_id = current_setting('{CURRENT_USER_SETTING}', true))"
                    )
                )


def set_current_user(session: Session, user_id: str) -> None:
    """Thin, named wrapper (rather than callers writing raw SQL inline) so there's
    exactly one place that knows the session-variable name — used by
    app/deps.py::get_current_user. Scoped to the current transaction only
    (the third `set_config` argument, `is_local=true`, behaves like SET LOCAL),
    which is why get_db's commit/rollback-per-request lifecycle (app/deps.py)
    matters: this must be set and used within the same transaction, never
    across a connection-pool reuse boundary.

    Uses `set_config()`, not a literal `SET LOCAL ... = :uid` statement — a
    real bug found writing this feature's tests: Postgres's `SET`/`SET LOCAL`
    syntax does not accept bind parameters at all (`SET LOCAL x = $1` is a
    syntax error, full stop), so the natural-looking parameterized version
    doesn't run. `set_config()` is a normal function call and accepts bind
    parameters like anything else — the safe way to do this, not a workaround."""
    session.execute(
        text(f"SELECT set_config('{CURRENT_USER_SETTING}', :uid, true)"), {"uid": user_id}
    )
