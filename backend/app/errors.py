"""
Shared route-level error handling. generate_or_503 started as
app/routers/documents.py's private _generate_or_503 (summarize/compare
raise a bare RuntimeError when every LLM provider fails — e.g. a
free-tier rate limit hit on both Gemini and Groq — and left uncaught that
surfaced as a raw, bodyless 500 the frontend showed as a generic "Request
failed (500)"); promoted here once app/routers/scan.py became a second
real caller with the exact same failure mode, rather than duplicating it.
"""

from __future__ import annotations

from collections.abc import Callable

from fastapi import HTTPException


def generate_or_503[T, **P](fn: Callable[P, T], *args: P.args, **kwargs: P.kwargs) -> T:
    try:
        return fn(*args, **kwargs)
    except RuntimeError as e:
        raise HTTPException(
            status_code=503,
            detail="Couldn't generate this right now — the AI provider is unavailable or "
            "rate-limited. Please try again in a moment.",
        ) from e
