"""
Runtime settings, loaded from environment / .env. No secrets have defaults;
see .env.example for the variables a local run needs.
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = Field(
        default="postgresql+asyncpg://lexora:lexora@localhost:5432/lexora",
        alias="DATABASE_URL",
    )
    gemini_api_key: str | None = Field(default=None, alias="GEMINI_API_KEY")
    groq_api_key: str | None = Field(default=None, alias="GROQ_API_KEY")
    document_encryption_key: str | None = Field(default=None, alias="DOCUMENT_ENCRYPTION_KEY")
    """Base64-encoded 32 random bytes for AES-256-GCM (accounts/security.py). Also
    read directly from the environment by accounts/security.py itself (matching
    generation/providers.py's self-contained .env-loading pattern) — declared here
    too so it shows up in Settings for anything that wants it via get_settings()."""

    # Comma-separated in the environment; the Vite dev server's origin is the
    # default so local frontend/backend integration works with zero setup.
    cors_allowed_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174",
        alias="CORS_ALLOWED_ORIGINS",
    )

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_allowed_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
