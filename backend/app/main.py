"""
App factory. Phase 9 fills in the real query route on top of Phase 4's
skeleton + health check, now that generation (Phase 7) and safety
(Phase 8) exist to back it.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import health, query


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

    return app


app = create_app()
