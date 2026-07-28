"""
The reduced schemas the LLM actually fills for Document Scan & Risk
Flagging — same split as generation/model_content.py: the model writes
prose/analysis, code supplies anything that must be exact (source
metadata, code-verified citations). Two calls, not one:

1. ModelScanFacts: read the (OCR'd or directly extracted) document once
   and pull out a plain description of it, plus a short list of candidate
   concerns worth legal-research follow-up. Nothing here needs grounding
   in statute text — it's describing the user's own uploaded document,
   the same category of task as generation/summarize.py's obligations/
   deadlines/risk_flags, which also never cite external law.

2. ModelScanFlags: given the candidate concerns AND the real retrieved
   statute passages for each one (from the same hybrid_search +
   citation-verification gate every other answer in this app goes
   through — see generation/citation_gate.py), write one grounded flag
   per concern it can actually support with a real quote. A concern the
   model can't ground in what it was given is simply omitted, never
   filled with an invented citation.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class ModelScanConcern(BaseModel):
    clause_text: str
    """A short, verbatim-from-the-document excerpt naming the specific term/clause of concern."""
    concern_description: str
    """Plain-language explanation of why this might matter, without yet citing any law."""
    search_query: str
    """A short, neutral legal-research query capturing the concern (e.g. "landlord entering
    rented premises without notice") — this is what actually gets searched against Lexora's
    real statute corpus. It is not itself a citation and needs no verification."""


class ModelScanFacts(BaseModel):
    document_type: str
    """E.g. "eviction notice", "rental agreement", "employment letter", "consumer notice",
    "other" — the model's best plain description, not a controlled enum; downstream code never
    branches on this value, it is purely descriptive for the consumer reading it."""
    summary: str
    parties: list[str]
    key_dates: list[str]
    amounts: list[str]
    deadlines: list[str]
    candidate_concerns: list[ModelScanConcern]


class ModelScanFlag(BaseModel):
    concern_index: int
    """0-based index into the candidate_concerns list this flag grounds — ties the two LLM
    calls together without re-sending clause_text/concern_description a second time."""
    source_id: str
    quoted_passage: str
    explanation: str
    """Plain-language "why this matters", grounded in the cited passage — not legal advice on
    what to do about it (same describe-don't-advise boundary as generation/summarize.py)."""
    severity: Literal["low", "medium", "high"]


class ModelScanFlags(BaseModel):
    flags: list[ModelScanFlag]
