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

from accounts import repository as accounts_repository
from accounts.consent import require_document_consent
from generation.audit import log_audit_event
from generation.citation_gate import all_verified, verify_quotes
from generation.consent import require_consent
from generation.escalation import build_escalation_answer
from generation.injection_defense import detect_injection_attempt
from generation.model_content import ModelGeneratedContent
from generation.prompts import SYSTEM_PROMPT, build_developer_prompt, build_user_content
from generation.providers import GenerationRequest, LLMProvider, default_providers
from generation.schema_models import GenerationOutcome, Jurisdiction, Source, StandardAnswer
from generation.scope import classify_scope
from generation.state import detect_state
from retrieval.personal import PersonalRankedResult, personal_document_search
from retrieval.pipeline import SearchResponse, hybrid_search
from services.translation import (
    LanguageCode,
    detect_language,
    translate_for_display,
    translate_to_english,
)

logger = logging.getLogger("lexora.generation.pipeline")

MAX_GENERATION_ATTEMPTS = 2

_LOW_RISK_DISCLAIMER = "This is general legal information, not legal advice."
_MEDIUM_RISK_DISCLAIMER_ADDITION = (
    "Procedures and deadlines vary by state and forum; verify with the cited state/court "
    "materials before acting."
)


def _disclaimer_for_risk(risk_level: str) -> str:
    """Disclaimer tiering, 04_ANSWER_SCHEMA_AND_PROMPTS.md — computed deterministically from
    risk_level for the audit log rather than scraped from the model's free-text limitations."""
    if risk_level == "medium":
        return f"{_LOW_RISK_DISCLAIMER} {_MEDIUM_RISK_DISCLAIMER_ADDITION}"
    return _LOW_RISK_DISCLAIMER


def _call_llm_with_fallback(
    request: GenerationRequest, providers: list[LLMProvider]
) -> tuple[str, LLMProvider]:
    last_error: Exception | None = None
    for provider in providers:
        try:
            raw = provider.generate(request, ModelGeneratedContent)
            return raw, provider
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


def _personal_sources_from_search(
    results: list[PersonalRankedResult], *, start_index: int
) -> list[dict[str, str]]:
    """
    Feature #5 (user accounts + personal-document RAG). Continues the same
    `src_N` numbering sequence as `_sources_from_search` (start_index is
    `len(public_sources) + 1`) so `build_user_content`'s prompt numbering
    and the citation gate's source_id lookups work identically regardless
    of a source's origin — no separate code path for personal sources
    anywhere downstream of this function.
    """
    sources = []
    for i, result in enumerate(results, start=start_index):
        chunk = result.chunk
        sources.append(
            {
                "source_id": f"src_{i}",
                "kind": "user_document",
                "title": chunk.document.filename,
                "publisher": "Your uploaded document — not an official source",
                "url": f"/api/documents/{chunk.document_id}",
                "chunk_text": chunk.chunk_text,
            }
        )
    return sources


def _date_currency_flags(search_response: SearchResponse) -> dict[str, bool]:
    """
    source_id -> effective_date_is_simplified, keyed the same way
    `_sources_from_search` assigns source_ids. Kept out of
    `_sources_from_search`'s dict (rather than adding a mixed-type value
    there) since Source has no date field in the locked frontend contract
    (04_ANSWER_SCHEMA_AND_PROMPTS.md) — this only ever feeds a limitations
    string, never the schema itself.
    """
    return {
        f"src_{i}": result.chunk.document.effective_date_is_simplified
        for i, result in enumerate(search_response.results, start=1)
    }


def _jurisdiction_confidence(search_response: SearchResponse, *, forum: str | None) -> str:
    # Forum gate (Phase 8): a query where the model couldn't ground a real
    # forum in the retrieved sources shouldn't be reported "high" confidence
    # even if the state itself came from an exact citation match — forum is
    # part of what a consumer needs to act on the answer.
    if forum is None:
        return "medium"
    if any("citation_exact" in r.fusion_sources for r in search_response.results):
        return "high"
    return "medium"


_DATE_CURRENCY_LIMITATION_TEMPLATE = (
    "{title}'s exact commencement date for this provision could not be confirmed from the "
    "ingested source text (a simplified date is used internally) — if timing matters for your "
    "situation, confirm the provision was in force on the relevant date before relying on it."
)

_FORUM_UNCONFIRMED_LIMITATION = (
    "The specific court, commission, or authority for this matter could not be confirmed from "
    "the retrieved sources — confirm the correct forum with your District Legal Services "
    "Authority before filing anywhere."
)

_PERSONAL_DOCUMENT_LIMITATION = (
    "This answer draws on a document you uploaded, not verified official law — Lexora does not "
    "check your own documents for accuracy the way it verifies retrieved statute text."
)

_CODE_ON_WAGES_ROLLOUT_LIMITATION = (
    "The Code on Wages, 2019 was centrally notified in November 2025, but state-level rules "
    "operationalizing it are unevenly adopted as of mid-2026 — the Payment of Wages Act, 1936 "
    "may still be the operative law in states that haven't finalized their own rules yet. "
    "Confirm which one actually applies in your state with your local labour department or "
    "District Legal Services Authority before relying on either source alone."
)
"""
Added ingesting the Code on Wages, 2019 (2026-07-28 corpus expansion) — a
deterministic limitation, not left to the model's own judgment. Verified
for real, not assumed: SYSTEM_PROMPT's existing "If sources conflict, say
so explicitly" instruction does NOT reliably surface this specific
caveat on its own, because the Code on Wages and the Payment of Wages
Act don't textually contradict each other on the retrieved provisions
(both say deductions must be justified, etc.) — there's no conflicting
TEXT for the model to notice, only a rollout-currency fact that lives
outside either source's own words. Mirrors this function's existing
_DATE_CURRENCY_LIMITATION_TEMPLATE / _PERSONAL_DOCUMENT_LIMITATION
gates: code guarantees the caveat is stated whenever it's actually
relevant, rather than hoping the model volunteers it.
"""


def _generate_standard_answer(
    *,
    query: str,
    state: str,
    issue_tags: list[str],
    search_response: SearchResponse,
    personal_results: list[PersonalRankedResult],
    providers: list[LLMProvider],
    conversation_context: str | None = None,
) -> tuple[StandardAnswer, LLMProvider] | None:
    """Returns (answer, provider used), or None if the citation gate rejected every attempt."""
    public_sources = _sources_from_search(search_response)
    personal_sources = _personal_sources_from_search(
        personal_results, start_index=len(public_sources) + 1
    )
    retrieved_sources = public_sources + personal_sources
    source_by_id = {s["source_id"]: s for s in retrieved_sources}
    real_text_by_id = {s["source_id"]: s["chunk_text"] for s in retrieved_sources}
    date_simplified_by_id = _date_currency_flags(search_response)

    developer_prompt = build_developer_prompt(state=state, practice_areas=issue_tags)
    base_user_content = build_user_content(
        query=query, retrieved_sources=retrieved_sources, conversation_context=conversation_context
    )

    correction = ""
    provider_used: LLMProvider | None = None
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

            # Forum gate (Phase 8): the model's `forum` is unverified free
            # text (unlike quotes, nothing checks it against the retrieved
            # sources) — an empty/whitespace value is a real "couldn't
            # confirm" signal, not a value to pass through silently. Never
            # let a blank string stand in for a forum the model didn't
            # actually establish.
            forum = content.forum.strip() or None

            limitations = list(content.limitations)
            if forum is None:
                limitations.append(_FORUM_UNCONFIRMED_LIMITATION)

            # Date-currency gate (Phase 8): flag every relied-upon source
            # whose effective_date is a simplified fallback (L1,
            # 11_KNOWN_LIMITATIONS_BACKLOG.md) rather than a confirmed
            # per-provision commencement date.
            for v in verifications:
                if date_simplified_by_id.get(v.source_id):
                    limitations.append(
                        _DATE_CURRENCY_LIMITATION_TEMPLATE.format(
                            title=source_by_id[v.source_id]["title"]
                        )
                    )

            # Feature #5: flag once, plainly, whenever any relied-upon source
            # is the user's own uploaded document rather than official law.
            if any(source_by_id[v.source_id]["kind"] == "user_document" for v in verifications):
                limitations.append(_PERSONAL_DOCUMENT_LIMITATION)

            # Code on Wages, 2019 rollout gate (2026-07-28 corpus expansion):
            # flag the mixed central/state rollout status whenever this Code
            # is actually relied upon — see _CODE_ON_WAGES_ROLLOUT_LIMITATION's
            # own docstring for why this can't be left to the prompt alone.
            if any(
                source_by_id[v.source_id]["title"].startswith("The Code on Wages, 2019")
                for v in verifications
            ):
                limitations.append(_CODE_ON_WAGES_ROLLOUT_LIMITATION)

            answer = StandardAnswer(
                escalation_required=False,
                answer_id=f"ans_{uuid.uuid4().hex[:20]}",
                jurisdiction=Jurisdiction(
                    country="IN",
                    state=state,
                    forum=forum,
                    confidence=_jurisdiction_confidence(  # type: ignore[arg-type]
                        search_response, forum=forum
                    ),
                ),
                issue_tags=issue_tags,
                answer_type="legal_information",
                summary=content.summary,
                sources=sources,
                limitations=limitations,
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


def _translate_standard_answer_for_display(
    answer: StandardAnswer, target_language: LanguageCode
) -> StandardAnswer:
    """
    Phase A (Hindi support). Translates exactly `summary`, `limitations`, and
    `next_steps` — nothing else. `sources` (and therefore every
    `quoted_passage`/`title` in it) is passed through completely untouched;
    see this function's one caller for why that's non-negotiable. One
    translate_for_display() call per string rather than batching the list
    fields into a single call: correctness over efficiency for a first
    pass — batching risks a model reordering or merging list items, which
    a plain string-in/string-out call structurally cannot do. Worth
    revisiting if per-answer translation call volume becomes a real
    quota concern (see services/translation.py's own docstring on the
    $0-budget quota tradeoffs already being tracked for this feature).
    """
    return answer.model_copy(
        update={
            "summary": translate_for_display(answer.summary, target_language),
            "limitations": [
                translate_for_display(item, target_language) for item in answer.limitations
            ],
            "next_steps": [
                translate_for_display(item, target_language) for item in answer.next_steps
            ],
        }
    )


def generate(
    query: str,
    session: Session,
    *,
    consent_confirmed: bool = False,
    state_override: str | None = None,
    user_id: str | None = None,
    include_personal_documents: bool = False,
    conversation_context: str | None = None,
    preferred_language: LanguageCode = "en",
) -> GenerationOutcome:
    """
    consent_confirmed: must be explicitly true before this call is allowed to reach a
    third-party LLM provider (see generation/consent.py) — defaults false so a caller
    that forgets to pass it fails closed. Not required for the escalation or abstention
    branches below, since neither of those ever calls an LLM. Phase A (Hindi support)
    means this is no longer strictly true for every path: query translation (below) also
    reaches a third-party provider (Groq, via services/translation.py) whenever the query
    itself isn't English, so require_consent() is checked there too, before translation
    runs — not deferred to the single later check this function had before, which was
    only ever reached once retrieval/state/scope were already done.

    preferred_language: which language the ANSWER should be translated into for display
    (services/translation.py's translate_for_display) — independent of what language the
    QUERY was written in, which is detected from the query text itself, never trusted from
    this parameter alone (a user can type in either language regardless of their UI
    language preference). Retrieval and generation always run against English text
    regardless of either language: the corpus is English-only, and hybrid lexical matching
    (section numbers, case names) depends on that — see this function's own body for
    exactly where translation happens.

    user_id / include_personal_documents (Feature #5): personal-document search is
    opt-in per request, not automatic just because a user is logged in — the caller
    (app/routers/query.py) only sets `include_personal_documents=True` when the
    frontend's own toggle is on, so the behavior is visible to the user, never silent.
    When it's True, this function resolves the account's document-upload consent
    (accounts.repository, `User.document_llm_consent_at`) itself — the caller cannot
    bypass that check by passing a bool of its own, unlike `consent_confirmed` above,
    which is legitimately per-request state the caller owns.

    conversation_context (Feature #4): an optional short text summary of the last few
    turns of a conversation, built by conversations.context.build_conversation_context()
    and passed in by app/routers/conversations.py — this function itself has no idea
    what a "conversation" is, doesn't load history, doesn't bound how many turns are
    included, and doesn't persist anything; it only ever includes whatever string it's
    handed in the prompt (see generation/prompts.py). Retrieval below always runs fresh
    against the current `query` regardless of this parameter — no chunk-caching or
    reuse of a prior turn's retrieval exists anywhere in this function, on purpose: a
    follow-up must not blindly inherit stale context.
    """
    detected_query_language = detect_language(query)
    english_query = query
    if detected_query_language != "en":
        # Translation itself is a third-party LLM call (Groq) — gated by the same DPDP
        # consent flag as generation, checked here because this happens before ANY of the
        # state/scope/retrieval steps below, all of which need English text to work
        # correctly on a non-English query in the first place.
        require_consent(consent_confirmed)
        english_query = translate_to_english(query, detected_query_language)

    injection_scan = detect_injection_attempt(english_query)
    if injection_scan.flagged:
        logger.warning(
            "possible prompt-injection attempt detected in query",
            extra={"categories": injection_scan.matched_categories},
        )

    def _audit(
        outcome_kind: str,
        *,
        escalation_required: bool,
        abstain_reason: str | None = None,
        provider: LLMProvider | None = None,
        retrieval_source_ids: list[str] | None = None,
        citations_shown: list[str] | None = None,
        disclaimer_shown: str | None = None,
    ) -> None:
        log_audit_event(
            query=query,
            outcome_kind=outcome_kind,
            escalation_required=escalation_required,
            abstain_reason=abstain_reason,
            provider=provider.name if provider else None,
            model=provider.model if provider else None,
            retrieval_source_ids=retrieval_source_ids,
            citations_shown=citations_shown,
            disclaimer_shown=disclaimer_shown,
            injection_flagged=injection_scan.flagged,
            injection_categories=injection_scan.matched_categories,
        )

    state = state_override or detect_state(english_query)
    if state is None:
        _audit("needs_state", escalation_required=False)
        return GenerationOutcome(kind="needs_state")

    scope = classify_scope(english_query)

    if scope.escalation_required:
        answer = build_escalation_answer(
            reason=scope.escalation_reason or "out_of_scope_practice_area",
            issue_tags=scope.issue_tags,
            state=state,
        )
        _audit(
            "answer",
            escalation_required=True,
            disclaimer_shown=answer.escalation.message,
        )
        return GenerationOutcome(kind="answer", answer=answer)

    search_response = hybrid_search(session, english_query, top_k=5, state=state)

    # Feature #5: personal-document search is a separate call against a
    # separate function (retrieval.personal.personal_document_search) that
    # only ever runs for the authenticated user's own chunks — hybrid_search
    # above is completely untouched by this feature's existence, so a
    # logged-out (or opted-out) query behaves exactly as it always has.
    personal_results: list[PersonalRankedResult] = []
    if include_personal_documents and user_id is not None:
        user = accounts_repository.get_user(session, user_id)
        require_document_consent(user)
        personal_results = personal_document_search(session, english_query, user_id=user_id, k=5)

    # Public retrieval abstaining doesn't end the query if the user's own
    # document found something usable — but the low-confidence public
    # results that triggered the abstention are dropped, not smuggled into
    # the prompt anyway just because a personal source exists alongside them.
    if search_response.abstain:
        if not personal_results:
            reason = search_response.abstain_reason or "insufficient_retrieval_confidence"
            _audit(
                "abstained",
                escalation_required=False,
                abstain_reason=reason,
                retrieval_source_ids=[c.chunk_id for c in personal_results],
            )
            return GenerationOutcome(kind="abstained", abstain_reason=reason)  # type: ignore[arg-type]
        effective_search_response = SearchResponse(query=english_query, results=[], abstain=False)
    else:
        effective_search_response = search_response

    retrieved_ids = [f"src_{i}" for i in range(1, len(effective_search_response.results) + 1)] + [
        c.chunk_id for c in personal_results
    ]

    # Consent gate (DPDP Act 2023): only the branch below actually sends
    # query text to a third-party LLM provider — everything above this
    # point is local (state detection, rule-based scope classification,
    # retrieval against our own Postgres). Enforced here so it cannot be
    # bypassed by a caller that reaches this far without consent. Already
    # checked once above for a non-English query (before translation) —
    # idempotent, and still the only check reached at all for an English one.
    require_consent(consent_confirmed)

    result = _generate_standard_answer(
        query=english_query,
        state=state,
        issue_tags=scope.issue_tags,
        search_response=effective_search_response,
        personal_results=personal_results,
        providers=default_providers(),
        conversation_context=conversation_context,
    )
    if result is None:
        _audit(
            "abstained",
            escalation_required=False,
            abstain_reason="citation_verification_failed",
            retrieval_source_ids=retrieved_ids,
        )
        return GenerationOutcome(kind="abstained", abstain_reason="citation_verification_failed")

    standard_answer, provider_used = result

    # Phase A (Hindi support): translate ONLY summary/limitations/next_steps for display —
    # sources[].quoted_passage and sources[].title are NEVER translated, in any code path.
    # Translating a quoted passage would break the citation-verification guarantee, since
    # the displayed text would no longer literally match what was retrieved and verified
    # (04_ANSWER_SCHEMA_AND_PROMPTS.md / 06_COMPLIANCE_SAFETY_CHECKLIST.md). A display-
    # translation failure falls back to the English answer rather than failing the whole
    # request — the substantive, citation-verified answer already succeeded; losing it
    # over a display-layer translation failing would be strictly worse for the user than
    # showing it in English.
    if preferred_language != "en":
        try:
            standard_answer = _translate_standard_answer_for_display(
                standard_answer, preferred_language
            )
        except RuntimeError as e:
            logger.warning(
                "display translation failed, showing English answer instead",
                extra={"error": str(e), "target_language": preferred_language},
            )

    logger.info("generation succeeded", extra={"query": query, "provider": provider_used.name})
    _audit(
        "answer",
        escalation_required=False,
        provider=provider_used,
        retrieval_source_ids=retrieved_ids,
        citations_shown=[s.source_id for s in standard_answer.sources],
        disclaimer_shown=_disclaimer_for_risk(standard_answer.risk_level),
    )
    return GenerationOutcome(kind="answer", answer=standard_answer)
