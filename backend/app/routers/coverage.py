"""
GET /api/coverage — what Lexora's ingested corpus actually contains,
queried live from the real `documents` table on every request. This
project has been bitten more than once by a hardcoded Act list drifting
out of sync with what's actually ingested (the mockup, the schema doc,
the backlog all had this problem) — this endpoint exists specifically so
the frontend never needs its own copy of "the Acts" to keep in sync.

`coming_soon` is NOT backed by a documents-table query — there's no
"planned ingestion" table, and inventing one just to avoid a two-line
constant here would be over-engineering for a single roadmap fact. It's
a single small constant, updated by hand when the roadmap actually
changes (e.g. once a state Rent Control Act is really ingested, remove
it from here — it'll then show up in `current` automatically, with zero
frontend changes). Keeping it here rather than in frontend code means
there is still exactly one place to update, not two.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.deps import get_db
from ingestion.db_models import Document

router = APIRouter(prefix="/api", tags=["coverage"])

# Deliberately named plainly (no Act name promised) per the kickoff's
# instruction not to name unbuilt things as if they were scoped/committed
# beyond what's actually true: state Rent Control law is a real, deliberate
# next-scope item (03_INDIA_SOURCE_MAP.md, 10_PHASE2_COWORK_KICKOFF_PROMPT.md)
# but no specific state Act has been selected or started yet.
_COMING_SOON: list[str] = [
    "Landlord-tenant / state rent law (state-by-state)",
]


class CoverageResponse(BaseModel):
    current: list[str]
    coming_soon: list[str]


@router.get("/coverage", response_model=CoverageResponse)
def get_coverage(db: Annotated[Session, Depends(get_db)]) -> CoverageResponse:
    titles = db.scalars(
        select(Document.act_short_title)
        .where(Document.is_current.is_(True), Document.is_parse_complete.is_(True))
        .distinct()
        .order_by(Document.act_short_title)
    ).all()
    return CoverageResponse(current=list(titles), coming_soon=_COMING_SOON)
