"""
Minimal in-process rate limiter. 06_COMPLIANCE_SAFETY_CHECKLIST.md's OWASP
mapping calls for rate limiting against "unbounded consumption" — no route
in this app enforced that before Document Scan & Risk Flagging, since
every existing route either required a logged-in session (naturally
bounded by account creation friction) or was cheap (a handful of local
DB/embedding calls). This feature is the first anonymous, no-login route
that can trigger OCR plus up to three LLM calls per request, so it's the
first to actually need this.

Deliberately process-local (a plain dict, no Redis) — consistent with
05_TECH_ARCHITECTURE.md's $0-budget, single-machine Docker Compose
deployment target (ADR-004): this app runs as one uvicorn process, not a
multi-worker/multi-instance fleet, so a per-process counter is the whole
system's real state, not an approximation of it. It would under-count
across a real multi-instance deployment — out of scope for this
prototype, and the same "revisit if this ever needs to scale" caveat
already applies to the rest of the $0 architecture.
"""

from __future__ import annotations

import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

_WINDOW_SECONDS = 600.0
_MAX_REQUESTS_PER_WINDOW = 5
"""Deliberately tight: each request can cost OCR plus up to three LLM calls against a
free-tier quota shared with every other feature in this app (Gemini's 20 req/day observed
limit, backlog L15) — generous enough for a real user to actually use the feature, tight
enough that one client can't quietly exhaust the day's shared quota on its own."""

_request_log: dict[str, deque[float]] = defaultdict(deque)


def _client_key(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def rate_limit_scan_document(request: Request) -> None:
    now = time.monotonic()
    key = _client_key(request)
    log = _request_log[key]

    while log and now - log[0] > _WINDOW_SECONDS:
        log.popleft()

    if len(log) >= _MAX_REQUESTS_PER_WINDOW:
        retry_after = int(_WINDOW_SECONDS - (now - log[0])) + 1
        raise HTTPException(
            status_code=429,
            detail=f"Too many document scans from this client — try again in {retry_after}s.",
            headers={"Retry-After": str(retry_after)},
        )

    log.append(now)
