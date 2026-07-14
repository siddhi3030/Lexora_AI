"""
POST /api/query — the real endpoint the frontend calls.

Chains exactly what Phases 6-8 already built, in the order
`generation/pipeline.py` already enforces: state check -> rule-based scope
classification/escalation -> Phase 6 hybrid retrieval -> abstention ->
Phase 8 consent gate -> Phase 7 generation -> citation gate. Feature #5
adds `include_personal_documents`, resolved through `get_optional_current_user`
so a logged-out caller (no session cookie) still gets exactly the same
public-only behavior this route has always had — `user_id` is simply
`None` for them, and `generate()` never touches personal-document search
at all in that case.
"""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from accounts.consent import DocumentConsentRequiredError
from accounts.db_models import User
from app.deps import get_db, get_optional_current_user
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
    include_personal_documents: bool = False
    """Feature #5: opt-in per request, driven by a visible frontend toggle — never
    automatic just because the caller happens to be logged in."""


@router.post("/query", response_model=GenerationOutcome)
def submit_query(
    request: QueryRequest,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User | None, Depends(get_optional_current_user)],
) -> GenerationOutcome:
    try:
        return generate(
            request.query,
            db,
            consent_confirmed=request.consent_confirmed,
            state_override=request.state_override,
            user_id=user.user_id if user else None,
            include_personal_documents=request.include_personal_documents,
        )
    except ConsentRequiredError as e:
        raise HTTPException(status_code=403, detail=str(e)) from e
    except DocumentConsentRequiredError as e:
        raise HTTPException(status_code=403, detail=str(e)) from e
