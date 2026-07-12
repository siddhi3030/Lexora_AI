"""
POST /api/query — the real endpoint Phase 9 wires the frontend to.

Chains exactly what Phases 6-8 already built, in the order
`generation/pipeline.py` already enforces: state check -> rule-based scope
classification/escalation -> Phase 6 hybrid retrieval -> abstention ->
Phase 8 consent gate -> Phase 7 generation -> citation gate. This route
adds no new logic of its own beyond request/response translation and the
one thing that's genuinely new here: turning `ConsentRequiredError` into a
4xx a frontend can branch on, instead of an opaque 500.
"""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.deps import get_db
from generation.consent import ConsentRequiredError
from generation.pipeline import generate
from generation.schema_models import GenerationOutcome

logger = logging.getLogger("lexora.api.query")

router = APIRouter(prefix="/api", tags=["query"])


class QueryRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4000)
    consent_confirmed: bool = False
    """DPDP Act consent (generation/consent.py): must be true before a query reaches a
    third-party LLM provider. The frontend sets this only after its consent notice has
    been acknowledged — see frontend/src/components/consent/ConsentNotice.tsx."""
    state_override: str | None = None
    """Set on the follow-up request after the user answers the state-capture picker."""


@router.post("/query", response_model=GenerationOutcome)
def submit_query(
    request: QueryRequest, db: Annotated[Session, Depends(get_db)]
) -> GenerationOutcome:
    try:
        return generate(
            request.query,
            db,
            consent_confirmed=request.consent_confirmed,
            state_override=request.state_override,
        )
    except ConsentRequiredError as e:
        raise HTTPException(status_code=403, detail=str(e)) from e
