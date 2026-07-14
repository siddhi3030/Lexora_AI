"""
Request-scoped DB session dependency for FastAPI routes, plus the
session-cookie -> authenticated-user dependencies Feature #5 needs.

`get_db` now commits on a clean request and rolls back on an exception —
this changed from Phase 9's version, which only ever closed the session.
That was fine while `/api/query` was purely read-only, but Feature #5's
account/session/document writes need an actual commit somewhere, and
`Session.close()` alone rolls back any uncommitted work rather than
persisting it. Doing it here, once, means no router has to remember to
call `db.commit()` itself.
"""

from __future__ import annotations

from collections.abc import Generator
from typing import Annotated

from fastapi import Cookie, Depends, HTTPException
from sqlalchemy.orm import Session

from accounts import repository as accounts_repository
from accounts.db_models import User
from accounts.rls import set_current_user
from ingestion.db import get_session

SESSION_COOKIE_NAME = "lexora_session"


def get_db() -> Generator[Session, None, None]:
    db = get_session()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def get_current_user(
    db: Annotated[Session, Depends(get_db)],
    lexora_session: Annotated[str | None, Cookie()] = None,
) -> User:
    """Hard-requires a valid session — routes needing auth depend on this, not
    `get_optional_current_user`. Also sets the RLS session variable
    (accounts/rls.py) for this request's transaction, so every document-touching
    repository call after this dependency resolves is DB-enforced, not just
    application-code-enforced."""
    if lexora_session is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    user = accounts_repository.get_user_by_session_token(db, lexora_session)
    if user is None:
        raise HTTPException(status_code=401, detail="Session expired or invalid")
    set_current_user(db, user.user_id)
    return user


def get_optional_current_user(
    db: Annotated[Session, Depends(get_db)],
    lexora_session: Annotated[str | None, Cookie()] = None,
) -> User | None:
    """For routes that work whether or not the caller is logged in (e.g. /api/query,
    which must keep answering public questions for anonymous users exactly as
    before Feature #5 existed)."""
    if lexora_session is None:
        return None
    user = accounts_repository.get_user_by_session_token(db, lexora_session)
    if user is not None:
        set_current_user(db, user.user_id)
    return user
