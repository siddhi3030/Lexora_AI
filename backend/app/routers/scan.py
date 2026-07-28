"""
POST /api/scan-document — Document Scan & Risk Flagging.

Explicitly ephemeral, per this feature's scope: no login required, and
nothing about the upload is ever persisted. `raw` (the uploaded bytes)
and `text` (the extracted/OCR'd text) are plain local variables that
exist only for the duration of this one request — this module never
imports accounts.repository or any other persistence layer, and never
opens a write transaction. Contrast with app/routers/documents.py's
upload_document, which is Feature #5's deliberately-persistent,
logged-in-only counterpart; this route is not built on top of it and
does not touch its tables.

Rate-limited (app/ratelimit.py) since, unlike every other route in this
app, it's reachable with no login and can trigger OCR plus several LLM
calls per request — the "unbounded consumption" OWASP control
06_COMPLIANCE_SAFETY_CHECKLIST.md's AI-security table already calls for,
newly actually enforced here.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.deps import get_db
from app.ratelimit import rate_limit_scan_document
from generation.consent import DocumentScanConsentRequiredError
from generation.schema_models import GenerationOutcome
from scan.extraction import ALLOWED_SCAN_CONTENT_TYPES, NoExtractableTextError, extract_scan_text
from scan.pipeline import scan_document
from services.translation import LanguageCode

router = APIRouter(prefix="/api", tags=["scan"])

MAX_SCAN_UPLOAD_BYTES = 10 * 1024 * 1024
"""Matches Feature #5's upload cap (app/routers/documents.py) — a prototype-reasonable limit,
not a hard product decision, kept consistent across the app's two upload surfaces."""


@router.post(
    "/scan-document",
    response_model=GenerationOutcome,
    dependencies=[Depends(rate_limit_scan_document)],
)
def scan_document_route(
    db: Annotated[Session, Depends(get_db)],
    file: UploadFile,
    consent_confirmed: Annotated[bool, Form()] = False,
    state_override: Annotated[str | None, Form()] = None,
    preferred_language: Annotated[LanguageCode, Form()] = "en",
) -> GenerationOutcome:
    content_type = file.content_type or ""
    if content_type not in ALLOWED_SCAN_CONTENT_TYPES:
        raise HTTPException(
            status_code=415,
            detail=f"{content_type!r} is not supported — only PDF, JPEG, PNG, and WebP are "
            "accepted.",
        )

    raw = file.file.read()
    if len(raw) > MAX_SCAN_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds the 10MB upload limit.")

    try:
        text = extract_scan_text(raw, content_type)
    except NoExtractableTextError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e

    try:
        return scan_document(
            text,
            db,
            consent_confirmed=consent_confirmed,
            state_override=state_override,
            preferred_language=preferred_language,
        )
    except DocumentScanConsentRequiredError as e:
        # Must be caught before the generic RuntimeError branch below —
        # DocumentScanConsentRequiredError IS a RuntimeError subclass, and
        # Python matches except clauses in order, so this more specific
        # case has to come first or it would be masked as a 503.
        raise HTTPException(status_code=403, detail=str(e)) from e
    except RuntimeError as e:
        # All LLM providers failed (or the model couldn't produce schema-valid output
        # after retrying) — same failure mode/precedent as app/errors.py's
        # generate_or_503, inlined here rather than reused because that helper's
        # single broad `except RuntimeError` would otherwise catch the consent
        # error above too.
        raise HTTPException(
            status_code=503,
            detail="Couldn't generate this right now — the AI provider is unavailable or "
            "rate-limited. Please try again in a moment.",
        ) from e
