"""
End-to-end generation pipeline: state check -> retrieval -> abstention ->
scope/escalation -> LLM generation -> citation gate -> GenerationOutcome.

Ordering matches docs/project-context/04_ANSWER_SCHEMA_AND_PROMPTS.md's
GenerationOutcome addendum: state-ambiguity is checked first (mirrors the
frontend checking state before ever fetching an answer), then retrieval,
then retrieval's own abstention gate, then the rule-based scope
classifier — which can short-circuit straight to a deterministic
EscalationAnswer with no LLM call at all — and only then does an LLM ever
get called, for the narrow case of an in-scope query with confident
retrieval.
"""

from __future__ import annotations

import logging
import uuid

from pydantic import ValidationError
from sqlalchemy.orm import Session

from generation.citation_gate import all_verified, verify_quotes
from generation.escalation import build_escalation_answer
from generation.model_content import ModelGeneratedContent
from generation.prompts import SYSTEM_PROMPT, build_developer_prompt, build_user_content
from generation.providers import GenerationRequest, LLMProvider, default_providers
from generation.schema_models import GenerationOutcome, Jurisdiction, Source, StandardAnswer
from generation.scope import classify_scope
from generation.state import detect_state
from retrieval.pipeline import SearchResponse, hybrid_search

logger = logging.getLogger("lexora.generation.pipeline")

MAX_GENERATION_ATTEMPTS = 2


def _call_llm_with_fallback(
    request: GenerationRequest, providers: list[LLMProvider]
) -> tuple[str, str]:
    last_error: Exception | None = None
    for provider in providers:
        try:
            raw = provider.generate(request, ModelGeneratedContent)
            return raw, provider.name
        except Exception as e:  # noqa: BLE001 - deliberately broad: any provider failure should fall back
            logger.warning(
                "provider failed, trying next", extra={"provider": provider.name, "error": str(e)}
            )
            last_error = e
    raise RuntimeError(f"All LLM providers failed. Last error: {last_error}")


def _sources_from_search(search_response: SearchResponse) -> list[dict[str, str]]:
    sources = []
    for i, result in enumerate(search_response.results, start=1):
        chunk = result.chunk
        sources.append(
            {
                "source_id": f"src_{i}",
                "kind": chunk.document.source_type,
                "title": chunk.citation,
                "publisher": "Official central source · India Code",
                "url": chunk.source_url,
                "chunk_text": chunk.chunk_text,
            }
        )
    return sources


def _jurisdiction_confidence(search_response: SearchResponse) -> str:
    if any("citation_exact" in r.fusion_sources for r in search_response.results):
        return "high"
    return "medium"


def _generate_standard_answer(
    *,
    query: str,
    state: str,
    issue_tags: list[str],
    search_response: SearchResponse,
    providers: list[LLMProvider],
) -> tuple[StandardAnswer, str] | None:
    """Returns (answer, provider_name), or None if the citation gate rejected every attempt."""
    retrieved_sources = _sources_from_search(search_response)
    source_by_id = {s["source_id"]: s for s in retrieved_sources}
    real_text_by_id = {s["source_id"]: s["chunk_text"] for s in retrieved_sources}

    developer_prompt = build_developer_prompt(state=state, practice_areas=issue_tags)
    base_user_content = build_user_content(query=query, retrieved_sources=retrieved_sources)

    correction = ""
    provider_used = "unknown"
    for attempt in range(MAX_GENERATION_ATTEMPTS):
        request = GenerationRequest(
            system_prompt=SYSTEM_PROMPT,
            developer_prompt=developer_prompt,
            user_content=base_user_content + correction,
        )
        raw_json, provider_used = _call_llm_with_fallback(request, providers)

        try:
            content = ModelGeneratedContent.model_validate_json(raw_json)
        except ValidationError as e:
            logger.warning(
                "generation attempt produced invalid schema",
                extra={"query": query, "attempt": attempt, "error": str(e)},
            )
            correction = (
                "\n\nYour previous response did not match the required JSON schema "
                f"(error: {e}). Return ONLY a single valid JSON object matching the schema."
            )
            continue

        verifications = verify_quotes(content.quotes, real_text_by_id, query=query)
        if all_verified(verifications):
            sources = [
                Source(
                    source_id=v.source_id,
                    kind=source_by_id[v.source_id]["kind"],  # type: ignore[arg-type]
                    title=source_by_id[v.source_id]["title"],
                    publisher=source_by_id[v.source_id]["publisher"],
                    url=source_by_id[v.source_id]["url"],
                    quoted_passage=v.quoted_passage,
                )
                for v in verifications
            ]
            answer = StandardAnswer(
                escalation_required=False,
                answer_id=f"ans_{uuid.uuid4().hex[:20]}",
                jurisdiction=Jurisdiction(
                    country="IN",
                    state=state,
                    forum=content.forum,
                    confidence=_jurisdiction_confidence(search_response),  # type: ignore[arg-type]
                ),
                issue_tags=issue_tags,
                answer_type="legal_information",
                summary=content.summary,
                sources=sources,
                limitations=content.limitations,
                next_steps=content.next_steps,
                risk_level=content.risk_level,
            )
            return answer, provider_used

        failed = [v for v in verifications if not v.verified]
        logger.warning(
            "citation gate rejected generation attempt",
            extra={"query": query, "attempt": attempt, "failed_count": len(failed)},
        )
        correction = (
            "\n\nThe following quoted_passage values could not be verified as exact "
            "substrings of their cited source's text: "
            f"{[(f.source_id, f.quoted_passage) for f in failed]}. "
            "Fix each one to be an exact verbatim excerpt from that source, or drop it."
        )

    return None


def generate(
    query: str, session: Session, *, state_override: str | None = None
) -> GenerationOutcome:
    state = state_override or detect_state(query)
    if state is None:
        return GenerationOutcome(kind="needs_state")

    scope = classify_scope(query)

    if scope.escalation_required:
        answer = build_escalation_answer(
            reason=scope.escalation_reason or "out_of_scope_practice_area",
            issue_tags=scope.issue_tags,
            state=state,
        )
        return GenerationOutcome(kind="answer", answer=answer)

    search_response = hybrid_search(session, query, top_k=5)
    if search_response.abstain:
        reason = search_response.abstain_reason or "insufficient_retrieval_confidence"
        return GenerationOutcome(kind="abstained", abstain_reason=reason)  # type: ignore[arg-type]

    result = _generate_standard_answer(
        query=query,
        state=state,
        issue_tags=scope.issue_tags,
        search_response=search_response,
        providers=default_providers(),
    )
    if result is None:
        return GenerationOutcome(kind="abstained", abstain_reason="citation_verification_failed")

    standard_answer, provider_used = result
    logger.info("generation succeeded", extra={"query": query, "provider": provider_used})
    return GenerationOutcome(kind="answer", answer=standard_answer)
