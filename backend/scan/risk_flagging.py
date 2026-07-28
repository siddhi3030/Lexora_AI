"""
Citation-gated risk flagging for Document Scan & Risk Flagging. Reuses
Lexora's real retrieval and citation-verification gate exactly as
/api/query does (retrieval.pipeline.hybrid_search,
generation.citation_gate.verify_quotes) — a flag is never shipped on the
model's say-so alone.

Two LLM calls, not one, and never more than that (kept to two — one
facts/concerns call plus one batched flags call, with at most one retry
of the second — deliberately, since this app runs entirely on free-tier
LLM quota; a naive design that made one grounding call per candidate
concern would multiply calls per scan and burn through that budget far
faster for no real accuracy gain):

1. extract_facts_and_concerns(): one call. The model describes the
   uploaded document and proposes candidate concerns worth checking
   against real law — no citations yet, nothing to verify.
2. Per concern, hybrid_search() (Phase 6's real dense+lexical+rerank
   pipeline, completely unmodified) runs locally — no LLM call, no
   quota cost. A concern whose retrieval abstains is dropped right here,
   before the model ever sees it: there is nothing to ground it in, so
   there is nothing to ask the model to cite.
3. ground_flags(): one batched call covering every concern that survived
   step 2, each with its own real retrieved passages. verify_quotes()
   (unmodified) checks every returned flag's quote against the real
   chunk text; failures get one corrective retry of the whole batch, then
   are dropped for good — never shipped ungrounded.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from generation.citation_gate import QuoteVerification, verify_quotes
from generation.injection_defense import wrap_untrusted
from generation.model_content import ModelQuote
from generation.providers import GenerationRequest, LLMProvider
from retrieval.pipeline import hybrid_search
from scan.model_content import ModelScanConcern, ModelScanFacts, ModelScanFlag, ModelScanFlags
from scan.prompts import (
    FACTS_SYSTEM_PROMPT,
    FLAGS_SYSTEM_PROMPT,
    build_facts_developer_prompt,
    build_flags_developer_prompt,
    build_flags_user_content,
)

logger = logging.getLogger("lexora.scan.risk_flagging")

MAX_CANDIDATE_CONCERNS = 6
"""Bounds both prompt size and worst-case retrieval fan-out per scan request."""

MAX_FACTS_ATTEMPTS = 2
MAX_FLAGS_ATTEMPTS = 2
"""Same bounded-retry convention as generation/pipeline.py/summarize.py — one corrective retry
on a schema or citation failure, then give up rather than loop indefinitely."""

RETRIEVAL_TOP_K_PER_CONCERN = 3
"""Fewer than /api/query's top_k=5 — each concern is a narrow, specific clause-level question,
not an open consumer query, so a shorter, more precise candidate list is the right shape here."""


@dataclass
class GroundedFlag:
    clause_text: str
    concern: str
    severity: str
    source_id: str
    quoted_passage: str
    source_meta: dict[str, str]
    """kind/title/publisher/url from the real retrieved chunk — same shape
    generation/pipeline.py._sources_from_search produces, so the caller can build a
    generation.schema_models.Source directly from it."""


def _call_with_fallback(
    request: GenerationRequest, providers: list[LLMProvider], schema: type[BaseModel]
) -> str:
    last_error: Exception | None = None
    for provider in providers:
        try:
            return provider.generate(request, schema)
        except Exception as e:  # noqa: BLE001 - any provider failure should fall back
            logger.warning(
                "scan: provider failed, trying next",
                extra={"provider": provider.name, "error": str(e)},
            )
            last_error = e
    raise RuntimeError(f"All LLM providers failed. Last error: {last_error}")


def extract_facts_and_concerns(document_text: str, providers: list[LLMProvider]) -> ModelScanFacts:
    """Raises RuntimeError if every provider fails, or if the model can't produce
    schema-valid output within MAX_FACTS_ATTEMPTS — the caller (app/routers/scan.py) turns
    that into a 503, the same precedent app/routers/documents.py's _generate_or_503 already
    established for this exact failure mode."""
    developer_prompt = build_facts_developer_prompt(max_concerns=MAX_CANDIDATE_CONCERNS)
    user_content = wrap_untrusted("DOCUMENT_TEXT", document_text)

    correction = ""
    last_error: Exception | None = None
    for attempt in range(MAX_FACTS_ATTEMPTS):
        request = GenerationRequest(
            system_prompt=FACTS_SYSTEM_PROMPT,
            developer_prompt=developer_prompt,
            user_content=user_content + correction,
        )
        raw_json = _call_with_fallback(request, providers, ModelScanFacts)
        try:
            facts = ModelScanFacts.model_validate_json(raw_json)
            facts.candidate_concerns = facts.candidate_concerns[:MAX_CANDIDATE_CONCERNS]
            return facts
        except ValidationError as e:
            logger.warning(
                "scan: facts extraction produced invalid schema",
                extra={"attempt": attempt, "error": str(e)},
            )
            correction = (
                "\n\nYour previous response did not match the required JSON schema "
                f"(error: {e}). Return ONLY a single valid JSON object matching the schema."
            )
            last_error = e

    raise RuntimeError(f"Scan fact-extraction failed schema validation twice. Last: {last_error}")


def _sources_for_concern(
    session: Session, concern_index: int, query: str, *, state: str | None = None
) -> list[dict[str, str]]:
    search_response = hybrid_search(session, query, top_k=RETRIEVAL_TOP_K_PER_CONCERN, state=state)
    if search_response.abstain:
        return []
    sources = []
    for i, result in enumerate(search_response.results, start=1):
        chunk = result.chunk
        sources.append(
            {
                "source_id": f"c{concern_index}_src_{i}",
                "kind": chunk.document.source_type,
                "title": chunk.citation,
                "publisher": "Official central source · India Code",
                "url": chunk.source_url,
                "chunk_text": chunk.chunk_text,
            }
        )
    return sources


def ground_flags(
    session: Session,
    concerns: list[ModelScanConcern],
    providers: list[LLMProvider],
    *,
    state: str | None = None,
) -> tuple[list[GroundedFlag], int]:
    """
    Returns (grounded_flags, dropped_concern_count). dropped_concern_count covers every
    candidate concern that never produced a surviving flag, whether because retrieval found
    nothing to ground it in (dropped before any LLM call) or because the model's attempt to
    ground it failed citation verification (dropped after). Both are honest "we could not
    verify this" outcomes, not shown to the user as flags — never silently downgraded to an
    ungrounded one.

    state: threaded through to hybrid_search so a state-specific source (e.g. a Delhi Shops &
    Establishments Act) is only ever grounded against for a scan whose detected/overridden
    state matches — see retrieval/pipeline.py::hybrid_search's docstring.
    """
    concerns_with_sources: list[tuple[ModelScanConcern, list[dict[str, str]]]] = []
    for i, concern in enumerate(concerns):
        sources = _sources_for_concern(session, i, concern.search_query, state=state)
        if sources:
            concerns_with_sources.append((concern, sources))

    dropped_at_retrieval = len(concerns) - len(concerns_with_sources)
    if not concerns_with_sources:
        return [], dropped_at_retrieval

    source_by_id: dict[str, dict[str, str]] = {}
    real_text_by_id: dict[str, str] = {}
    for _concern, sources in concerns_with_sources:
        for src in sources:
            source_by_id[src["source_id"]] = src
            real_text_by_id[src["source_id"]] = src["chunk_text"]

    developer_prompt = build_flags_developer_prompt()
    base_user_content = build_flags_user_content(concerns_with_sources)

    correction = ""
    surviving: list[ModelScanFlag] = []
    verifications: list[QuoteVerification] = []
    for attempt in range(MAX_FLAGS_ATTEMPTS):
        request = GenerationRequest(
            system_prompt=FLAGS_SYSTEM_PROMPT,
            developer_prompt=developer_prompt,
            user_content=base_user_content + correction,
        )
        raw_json = _call_with_fallback(request, providers, ModelScanFlags)
        try:
            parsed = ModelScanFlags.model_validate_json(raw_json)
        except ValidationError as e:
            logger.warning(
                "scan: flag grounding produced invalid schema",
                extra={"attempt": attempt, "error": str(e)},
            )
            correction = (
                "\n\nYour previous response did not match the required JSON schema "
                f"(error: {e}). Return ONLY a single valid JSON object matching the schema."
            )
            continue

        quotes = [
            ModelQuote(source_id=f.source_id, quoted_passage=f.quoted_passage) for f in parsed.flags
        ]
        verifications = verify_quotes(quotes, real_text_by_id, query="document_scan")
        verified_source_ids = {v.source_id for v in verifications if v.verified}
        surviving = [f for f in parsed.flags if f.source_id in verified_source_ids]

        failed = [v for v in verifications if not v.verified]
        if not failed:
            break

        logger.warning(
            "scan: citation gate rejected some flags",
            extra={"attempt": attempt, "failed_count": len(failed)},
        )
        correction = (
            "\n\nThe following quoted_passage values could not be verified as exact "
            "substrings of their cited source's text: "
            f"{[(f.source_id, f.quoted_passage) for f in failed]}. "
            "Fix each one to be an exact verbatim excerpt from that source, or omit that flag."
        )

    grounded: list[GroundedFlag] = []
    for f in surviving:
        if f.source_id not in source_by_id:
            continue
        if not (0 <= f.concern_index < len(concerns_with_sources)):
            logger.warning(
                "scan: flag referenced an out-of-range concern_index, dropping it",
                extra={"concern_index": f.concern_index},
            )
            continue
        grounded.append(
            GroundedFlag(
                clause_text=concerns_with_sources[f.concern_index][0].clause_text,
                concern=f.explanation,
                severity=f.severity,
                source_id=f.source_id,
                quoted_passage=f.quoted_passage,
                source_meta=source_by_id[f.source_id],
            )
        )
    dropped_after_grounding = len(concerns_with_sources) - len(grounded)
    return grounded, dropped_at_retrieval + max(0, dropped_after_grounding)
