"""
Document Scan & Risk Flagging's top-level orchestration — scan_document()
is this feature's equivalent of generation/pipeline.py's generate(), and
deliberately mirrors its gate ordering exactly (state check -> rule-based
scope classification/escalation -> consent -> generation), reusing the
same GenerationOutcome wrapper the frontend already knows how to render
(04_ANSWER_SCHEMA_AND_PROMPTS.md's "GenerationOutcome wrapper" addendum).

Unlike /api/query, this endpoint's own logic never abstains: fact
extraction (document_facts) is not a legal claim requiring citation
grounding — it just describes the user's own uploaded document, the same
category of task generation/summarize.py already does ungrounded — so it
succeeds independently of whether any risk flag can be grounded. An
individual candidate concern that can't be grounded in a real retrieved
source is dropped (scan/risk_flagging.py), never the whole response;
risk_flags legitimately being [] is a normal, honest outcome, not a
degraded one, and is surfaced via a limitations entry rather than hidden.
`abstained` therefore stays structurally available on this endpoint's
GenerationOutcome (unchanged from /api/query's) but is not organically
reachable from this function's own logic — the same relationship
/api/query itself has with `needs_state` (also not fired by every input).

Phase B (Hindi document scan, 2026-07-28) added translation at both ends,
mirroring generation/pipeline.py's generate() exactly: if the OCR'd
document text isn't English, it's translated to English (consent-gated,
same as a non-English query) before ANY of state detection, scope
classification, or risk-flagging ever sees it — those stay completely
unaware of what language the source document was in, same as Phase A's
guarantee for query text. On the way out, document_facts and each risk
flag's clause_text/concern are translated for display into the caller's
preferred_language; each risk flag's `citation` (the verified statute
quote) is NEVER translated, in any code path — same non-negotiable rule
as Phase A's sources[].quoted_passage, for the same reason: translating a
verified quote breaks the citation-verification guarantee this project
treats as a hard blocking gate (06_COMPLIANCE_SAFETY_CHECKLIST.md).
"""

from __future__ import annotations

import logging
import uuid

from sqlalchemy.orm import Session

from generation.consent import require_scan_consent
from generation.escalation import build_escalation_answer
from generation.injection_defense import detect_injection_attempt
from generation.providers import default_providers
from generation.schema_models import (
    DocumentFacts,
    GenerationOutcome,
    Jurisdiction,
    RiskFlag,
    Source,
    StandardAnswer,
)
from generation.state import detect_state
from scan.risk_flagging import extract_facts_and_concerns, ground_flags
from scan.scope_guard import classify_scope_ocr_resilient
from services.translation import (
    LanguageCode,
    detect_language,
    translate_for_display,
    translate_to_english,
)

logger = logging.getLogger("lexora.scan.pipeline")

_BASE_DISCLAIMER = "This is general legal information, not legal advice."
_DOCUMENT_SCAN_LIMITATION = (
    "This describes and flags terms in the document you uploaded — it is not a review of "
    "whether the document itself is valid, enforceable, or the correct one for your situation."
)
_DROPPED_CONCERNS_LIMITATION_TEMPLATE = (
    "Lexora identified {count} additional potential concern(s) in this document but could not "
    "verify them against an official cited source, so they are not shown — an unverifiable flag "
    "is withheld rather than shown without a real citation."
)
_NO_CONCERNS_LIMITATION = (
    "Lexora did not identify any clauses in this document to check against its official "
    "sources — this does not mean the document has no risks, only that none were flagged here."
)


def _translate_scan_answer_for_display(
    answer: StandardAnswer, target_language: LanguageCode
) -> StandardAnswer:
    """
    Same non-negotiable rule as generation/pipeline.py's
    _translate_standard_answer_for_display (Phase A): summary,
    limitations, next_steps, document_facts, and each risk flag's
    clause_text/concern all describe the user's own uploaded document or
    are model-written prose, so they're translated for display same as
    everything else. risk_flags[].citation (a Source: quoted_passage,
    title) is NEVER translated, in any code path — it's a verified
    statute quote, and translating it would break the citation-
    verification guarantee the same way translating sources[].quoted_passage
    would in Phase A.
    """
    translated_facts = answer.document_facts
    if translated_facts is not None:
        translated_facts = translated_facts.model_copy(
            update={
                "document_type": translate_for_display(
                    translated_facts.document_type, target_language
                ),
                "parties": [
                    translate_for_display(p, target_language) for p in translated_facts.parties
                ],
                "key_dates": [
                    translate_for_display(d, target_language) for d in translated_facts.key_dates
                ],
                "amounts": [
                    translate_for_display(a, target_language) for a in translated_facts.amounts
                ],
                "deadlines": [
                    translate_for_display(d, target_language) for d in translated_facts.deadlines
                ],
            }
        )

    translated_flags = [
        flag.model_copy(
            update={
                "clause_text": translate_for_display(flag.clause_text, target_language),
                "concern": translate_for_display(flag.concern, target_language),
            }
        )
        for flag in answer.risk_flags
    ]

    return answer.model_copy(
        update={
            "summary": translate_for_display(answer.summary, target_language),
            "limitations": [
                translate_for_display(item, target_language) for item in answer.limitations
            ],
            "next_steps": [
                translate_for_display(item, target_language) for item in answer.next_steps
            ],
            "document_facts": translated_facts,
            "risk_flags": translated_flags,
        }
    )


def scan_document(
    document_text: str,
    session: Session,
    *,
    consent_confirmed: bool = False,
    state_override: str | None = None,
    preferred_language: LanguageCode = "en",
) -> GenerationOutcome:
    """
    consent_confirmed: must be explicitly true before this call is allowed to reach a
    third-party LLM provider (generation/consent.py's require_scan_consent) — defaults false
    so a caller that forgets to pass it fails closed. Not required for the escalation or
    needs_state branches below, since neither ever calls an LLM. Translation (below) also
    reaches a third-party provider whenever the document itself isn't English, so consent is
    checked there too, before translation runs — same precedent as generation/pipeline.py's
    generate().

    preferred_language: which language document_facts/risk_flags should be translated into
    for display — independent of what language the document itself was written in, which is
    detected from the OCR'd text (services.translation.detect_language), not trusted from
    this parameter. Risk-flagging always runs against English text regardless: the statute
    corpus is English-only, and scan/scope_guard.py's escalation patterns are English-authored.
    """
    detected_document_language = detect_language(document_text)
    english_text = document_text
    if detected_document_language != "en":
        # Translation is itself a third-party LLM call (Groq) — gated by the same DPDP
        # consent flag as generation, checked here because this happens before ANY of the
        # state/scope/risk-flagging steps below, all of which need English text to work
        # correctly on a non-English document in the first place.
        require_scan_consent(consent_confirmed)
        english_text = translate_to_english(document_text, detected_document_language)

    injection_scan = detect_injection_attempt(english_text)
    if injection_scan.flagged:
        logger.warning(
            "possible prompt-injection attempt detected in scanned document text",
            extra={"categories": injection_scan.matched_categories},
        )

    state = state_override or detect_state(english_text)
    if state is None:
        return GenerationOutcome(kind="needs_state")

    scope = classify_scope_ocr_resilient(english_text)
    if scope.escalation_required:
        escalation_answer = build_escalation_answer(
            reason=scope.escalation_reason or "out_of_scope_practice_area",
            issue_tags=scope.issue_tags,
            state=state,
        )
        return GenerationOutcome(kind="answer", answer=escalation_answer)

    # Consent gate (DPDP Act 2023): only the branch below actually sends document content to
    # a third-party LLM provider — state detection and rule-based scope classification above
    # are local and never leave this process, so consent isn't required to reach them.
    # Already checked once above for a non-English document (before translation) —
    # idempotent, and still the only check reached at all for an English one.
    require_scan_consent(consent_confirmed)

    providers = default_providers()
    facts = extract_facts_and_concerns(english_text, providers)
    grounded_flags, dropped_count = ground_flags(
        session, facts.candidate_concerns, providers, state=state
    )

    limitations = [_BASE_DISCLAIMER, _DOCUMENT_SCAN_LIMITATION]
    if dropped_count:
        limitations.append(_DROPPED_CONCERNS_LIMITATION_TEMPLATE.format(count=dropped_count))
    elif not facts.candidate_concerns:
        limitations.append(_NO_CONCERNS_LIMITATION)

    risk_flags = [
        RiskFlag(
            clause_text=flag.clause_text,
            concern=flag.concern,
            severity=flag.severity,  # type: ignore[arg-type]
            citation=Source(
                source_id=flag.source_id,
                kind=flag.source_meta["kind"],  # type: ignore[arg-type]
                title=flag.source_meta["title"],
                publisher=flag.source_meta["publisher"],
                url=flag.source_meta["url"],
                quoted_passage=flag.quoted_passage,
            ),
        )
        for flag in grounded_flags
    ]

    answer = StandardAnswer(
        escalation_required=False,
        answer_id=f"ans_{uuid.uuid4().hex[:20]}",
        jurisdiction=Jurisdiction(country="IN", state=state, forum=None, confidence="medium"),
        issue_tags=scope.issue_tags,
        answer_type="legal_information",
        summary=facts.summary,
        sources=[rf.citation for rf in risk_flags],
        limitations=limitations,
        next_steps=[
            "Contact your District Legal Services Authority (free) if you're unsure how to "
            "respond to this document.",
        ],
        risk_level="medium" if risk_flags else "low",
        document_facts=DocumentFacts(
            document_type=facts.document_type,
            parties=facts.parties,
            key_dates=facts.key_dates,
            amounts=facts.amounts,
            deadlines=facts.deadlines,
        ),
        risk_flags=risk_flags,
    )

    # Phase B (Hindi document scan): translate document_facts/risk_flags for display only —
    # risk_flags[].citation is never touched, in any code path (see
    # _translate_scan_answer_for_display's docstring). A display-translation failure falls
    # back to the English answer rather than failing the whole request, same precedent as
    # generate()'s own fallback: the substantive, citation-verified answer already succeeded.
    if preferred_language != "en":
        try:
            answer = _translate_scan_answer_for_display(answer, preferred_language)
        except RuntimeError as e:
            logger.warning(
                "scan: display translation failed, showing English answer instead",
                extra={"error": str(e), "target_language": preferred_language},
            )

    return GenerationOutcome(kind="answer", answer=answer)
