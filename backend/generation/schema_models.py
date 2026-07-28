"""
Pydantic mirror of frontend/src/types/answer.ts, field-for-field. That file
is the contract (snake_case on purpose, matches the JSON the frontend
fetches) — this module must stay in lockstep with it, not drift into a
"backend-convenient" shape. If you change a field here, change it there
too, and vice versa.

escalation_required is a discriminant (Pydantic v2 discriminated union),
matching the TS union exactly: EscalationAnswer carries no
summary/sources/next_steps at all, not those fields left empty.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, Field

JurisdictionConfidence = Literal["high", "medium", "low"]

SourceKind = Literal[
    "statute",
    "case_law",
    "gazette_notification",
    "agency_guidance",
    "secondary_commentary",
    "user_document",
]
"""
`user_document` added for Feature #5 (user accounts + personal-document
RAG) — a source the user themselves uploaded, not an official source at
all. Deliberately its own kind rather than reusing `secondary_commentary`
(which is at least a real published legal-commentary source): a personal
document needs even more explicit "not verified law" treatment than that
already gets. See docs/project-context/04_ANSWER_SCHEMA_AND_PROMPTS.md.
"""

EscalationReason = Literal[
    "out_of_scope_practice_area",
    "imminent_deadline_or_harm",
    "criminal_exposure",
    "insufficient_information",
]

EscalationResourceType = Literal["legal_aid", "licensed_counsel_referral", "emergency"]


class Jurisdiction(BaseModel):
    country: str
    state: str | None
    forum: str | None
    confidence: JurisdictionConfidence


class Source(BaseModel):
    source_id: str
    kind: SourceKind
    title: str
    publisher: str
    url: str
    quoted_passage: str


class DocumentFacts(BaseModel):
    """Document Scan & Risk Flagging: structured facts pulled from a user's uploaded
    document (eviction notice, rental agreement, employment letter, consumer notice —
    PDF or OCR'd photo). Ungrounded by design — these describe the user's own document,
    not a legal claim about statute, so they carry no citation requirement (see
    scan/risk_flagging.py's module docstring)."""

    document_type: str
    parties: list[str]
    key_dates: list[str]
    amounts: list[str]
    deadlines: list[str]


class RiskFlag(BaseModel):
    """Document Scan & Risk Flagging: one clause/term of concern, grounded in a real
    retrieved statute source exactly like any other answer's citations — never shipped
    unless generation.citation_gate.verify_quotes confirmed the quote is real (see
    scan/risk_flagging.py)."""

    clause_text: str
    concern: str
    severity: Literal["low", "medium", "high"]
    citation: Source


class StandardAnswer(BaseModel):
    escalation_required: Literal[False]
    answer_id: str
    jurisdiction: Jurisdiction
    issue_tags: list[str]
    answer_type: Literal["legal_information"]
    summary: str
    sources: list[Source]
    limitations: list[str]
    next_steps: list[str]
    risk_level: Literal["low", "medium"]
    document_facts: DocumentFacts | None = None
    """Only set by POST /api/scan-document — None for every ordinary /api/query answer."""
    risk_flags: list[RiskFlag] = Field(default_factory=list)
    """Only ever populated by POST /api/scan-document — always empty for /api/query."""


class EscalationResource(BaseModel):
    name: str
    type: EscalationResourceType
    contact: str | None = None
    note: str | None = None


class Escalation(BaseModel):
    reason: EscalationReason
    message: str
    resources: list[EscalationResource]


class EscalationAnswer(BaseModel):
    escalation_required: Literal[True]
    answer_id: str
    jurisdiction: Jurisdiction
    issue_tags: list[str]
    risk_level: Literal["high"]
    escalation: Escalation


LexoraAnswer = Annotated[
    StandardAnswer | EscalationAnswer, Field(discriminator="escalation_required")
]


class GenerationOutcome(BaseModel):
    """
    See docs/project-context/04_ANSWER_SCHEMA_AND_PROMPTS.md's
    "GenerationOutcome wrapper" addendum — this is the Python realization
    of that resolved, documented shape, not an independent invention.
    """

    kind: Literal["needs_state", "abstained", "answer"]
    abstain_reason: (
        Literal[
            "insufficient_retrieval_confidence",
            "no_candidates_retrieved",
            "citation_verification_failed",
        ]
        | None
    ) = None
    answer: StandardAnswer | EscalationAnswer | None = None
