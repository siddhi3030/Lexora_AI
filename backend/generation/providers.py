"""
Vendor-agnostic LLM provider abstraction (ADR: Gemini primary, Groq
fast/fallback — locked, see docs/project-context/05_TECH_ARCHITECTURE.md
and backend/docs/adr/0003). Swapping providers, or which one is primary,
is a config/call-site change — nothing downstream of `generate()` knows
which vendor answered.

Both providers use native structured-output enforcement (not
regex-scraped JSON from free text): Gemini's `response_schema`, Groq's
JSON mode with the schema embedded in the prompt (Groq's JSON-mode
guarantee is "valid JSON", not "matches this exact schema", so the
prompt-embedded schema plus the caller's own Pydantic validation +
bounded retry is what actually enforces the shape for that path).

Fails loudly if a key is missing — never silently degrades to a mock or
skips generation.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from pydantic import BaseModel

_ENV_LOADED = False

# A local UI request must never remain in a loading state indefinitely when
# an upstream provider stalls.  The caller already has a second provider as
# a fallback, so a bounded attempt gives the fallback a chance to answer.
LLM_REQUEST_TIMEOUT_SECONDS = 20


def _load_dotenv_once() -> None:
    """Minimal .env loader, matching ingestion/db.py's approach — no new dependency."""
    global _ENV_LOADED
    if _ENV_LOADED:
        return
    env_path = Path(__file__).parent.parent / ".env"
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                key, _, value = line.partition("=")
                os.environ.setdefault(key.strip(), value.strip())
    _ENV_LOADED = True


class MissingAPIKeyError(RuntimeError):
    pass


def require_env(var_name: str) -> str:
    _load_dotenv_once()
    value = os.environ.get(var_name)
    if not value:
        raise MissingAPIKeyError(
            f"{var_name} is not set. Generation cannot proceed without it — "
            f"see backend/.env.example for what's needed, and backend/.env for "
            f"where the real value goes (gitignored, never commit it)."
        )
    return value


@dataclass
class GenerationRequest:
    system_prompt: str
    developer_prompt: str
    user_content: str


class LLMProvider(Protocol):
    name: str
    model: str

    def generate(self, request: GenerationRequest, schema: type[BaseModel]) -> str:
        """Returns raw JSON text conforming to `schema` (validation happens in the caller)."""
        ...


class GeminiProvider:
    name = "gemini"

    def __init__(self, model: str = "gemini-flash-latest") -> None:
        self.api_key = require_env("GEMINI_API_KEY")
        self.model = model

    def generate(self, request: GenerationRequest, schema: type[BaseModel]) -> str:
        from google import genai
        from google.genai import types

        client = genai.Client(
            api_key=self.api_key,
            http_options=types.HttpOptions(timeout=LLM_REQUEST_TIMEOUT_SECONDS * 1000),
        )
        response = client.models.generate_content(
            model=self.model,
            contents=f"{request.developer_prompt}\n\n{request.user_content}",
            config=types.GenerateContentConfig(
                system_instruction=request.system_prompt,
                response_mime_type="application/json",
                response_schema=schema,
                temperature=0.2,
            ),
        )
        if not response.text:
            raise RuntimeError("Gemini returned an empty response")
        return response.text


class GroqProvider:
    name = "groq"

    def __init__(self, model: str = "llama-3.3-70b-versatile") -> None:
        self.api_key = require_env("GROQ_API_KEY")
        self.model = model

    def generate(self, request: GenerationRequest, schema: type[BaseModel]) -> str:
        from groq import Groq

        client = Groq(
            api_key=self.api_key,
            timeout=LLM_REQUEST_TIMEOUT_SECONDS,
            # The pipeline provides a Gemini/Groq fallback itself. Avoid a
            # second layer of provider retries extending a visible request.
            max_retries=0,
        )
        schema_json = json.dumps(schema.model_json_schema())
        developer_with_schema = (
            f"{request.developer_prompt}\n\n"
            f"Respond with ONLY a single JSON object matching this JSON Schema "
            f"exactly (no markdown fences, no commentary):\n{schema_json}"
        )
        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": request.system_prompt},
                {"role": "user", "content": f"{developer_with_schema}\n\n{request.user_content}"},
            ],
            response_format={"type": "json_object"},
            temperature=0.2,
        )
        content = response.choices[0].message.content
        if not content:
            raise RuntimeError("Groq returned an empty response")
        return content


def default_providers() -> list[LLMProvider]:
    """Primary-then-fallback order, per the locked ADR."""
    return [GeminiProvider(), GroqProvider()]
