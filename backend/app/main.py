"""
App factory. Phase 9 filled in the real query route on top of Phase 4's
skeleton + health check; Feature #5 adds account/session/document tables
and routes on top of that.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Importing these registers User/UserSession/UserDocument/UserDocumentChunk
# and Conversation/ConversationMessage on the shared SQLAlchemy metadata
# (ingestion.db_models.Base) BEFORE create_all_tables() runs below — table
# classes only get picked up by Base.metadata.create_all() once Python
# has actually executed their class bodies, which importing the module
# does as a side effect.
import accounts.db_models  # noqa: F401
import conversations.db_models  # noqa: F401
from accounts.migrations import apply_pending_migrations
from accounts.rls import apply_row_level_security
from app.config import get_settings
from app.routers import auth, coverage, documents, health, query, scan
from app.routers import conversations as conversations_router
from ingestion.db import create_all_tables, get_admin_engine


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Lexora API", version="0.1.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router)
    app.include_router(query.router)
    app.include_router(auth.router)
    app.include_router(documents.router)
    app.include_router(scan.router)
    app.include_router(coverage.router)
    app.include_router(conversations_router.router)

    # Idempotent on every startup — matches create_all_tables()'s own
    # "safe to call repeatedly" contract, and means a fresh `docker
    # compose up` needs no separate manual migration step for accounts.
    # Both run as the admin (superuser) role: CREATE TABLE, ENABLE ROW
    # LEVEL SECURITY, and CREATE POLICY all need privileges the regular
    # app role (lexora_app) deliberately doesn't have.
    create_all_tables()
    apply_pending_migrations(get_admin_engine())
    apply_row_level_security(get_admin_engine())

    return app


app = create_app()
