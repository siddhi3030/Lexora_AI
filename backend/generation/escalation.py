"""
Deterministic EscalationAnswer construction — no LLM call at all.
06_COMPLIANCE_SAFETY_CHECKLIST.md's disclaimer tiering: "High-risk... don't
generate substantive answer content at all". Template/variable-driven per
the same checklist's drafting-features rule, and consistent with Phase 3's
escalation screen tone (reassuring/directive, never alarming, free legal
aid before commercial referral, never framed as legal advice) — see
frontend/src/mock/mockAnswers.ts's escalationAnswer for the tone this
mirrors in the real backend.

Phase 8: state-specific SLSA entries added to `_STATE_SLSA` below. The
Phase 6 gold query set (retrieval/gold_queries.py) doesn't actually name
any states — all 3 ingested Acts are central legislation, so the gold set
is Act/practice-area-scoped, not state-scoped. `_STATE_SLSA` instead
covers the states this codebase already exercises as concrete examples
(generation/state.py's tests, frontend/src/mock/mockAnswers.ts): Delhi,
Karnataka, Maharashtra. Every contact below was verified against that
state's official .gov.in/.org legal-services-authority site before being
added — no other state's SLSA is included, deliberately, per the
zero-fabrication standard: an honest partial list beats an invented one.
"""

from __future__ import annotations

import uuid

from generation.schema_models import (
    Escalation,
    EscalationAnswer,
    EscalationReason,
    EscalationResource,
    Jurisdiction,
)

_MESSAGES: dict[str, str] = {
    "criminal_exposure": (
        "This involves a criminal matter, which needs a licensed advocate, not a website. "
        "Deadlines in criminal matters can be strict and the right response depends on details "
        "that deserve a professional's full attention. Lexora stops here on purpose — and this "
        "is not a dead end: free legal help exists for exactly this situation, and you may well "
        "qualify for it."
    ),
    "out_of_scope_practice_area": (
        "This question falls outside what Lexora can safely help with — it needs a licensed "
        "advocate familiar with this specific area. Free legal aid is available through your "
        "Legal Services Authority if cost is a concern."
    ),
    "imminent_deadline_or_harm": (
        "This sounds time-sensitive, and getting it wrong could have serious consequences — that "
        "combination needs a licensed advocate's judgment, not a general-information tool. Please "
        "don't let a deadline pass while arranging help; free legal aid can often move quickly."
    ),
    "insufficient_information": (
        "Lexora doesn't have enough to go on here to give a reliable answer, and the stakes are "
        "high enough that guessing would do more harm than good. A licensed advocate can ask the "
        "follow-up questions this needs."
    ),
}

_NATIONAL_LEGAL_AID_RESOURCES: list[EscalationResource] = [
    EscalationResource(
        name="District Legal Services Authority (DLSA)",
        type="legal_aid",
        contact="Find your district office via nalsa.gov.in",
        note=(
            "Free legal aid under the Legal Services Authorities Act, 1987. Eligibility is broad "
            "— based on income and several categories — and applying costs nothing."
        ),
    ),
    EscalationResource(
        name="NALSA Legal Aid Helpline",
        type="legal_aid",
        contact="15100 (toll-free)",
        note="Phone guidance on getting free legal aid, available in multiple languages.",
    ),
]

# Verified 2026-07 against each authority's own official site (see this
# module's docstring). Add a state here only after verifying a real
# contact/URL the same way — never guess a state SLSA's phone number or
# domain from the naming pattern of the ones already verified.
_STATE_SLSA: dict[str, EscalationResource] = {
    "Delhi": EscalationResource(
        name="Delhi State Legal Services Authority (DSLSA)",
        type="legal_aid",
        contact="Helpline 1516, or 15100 (toll-free) · dslsa.org",
        note=(
            "State-level free legal aid body; can direct you to your District Legal Services "
            "Authority."
        ),
    ),
    "Karnataka": EscalationResource(
        name="Karnataka State Legal Services Authority (KSLSA)",
        type="legal_aid",
        contact="080-22111730 · kslsa.kar.nic.in",
        note=(
            "State-level free legal aid body; can direct you to your District Legal Services "
            "Authority."
        ),
    ),
    "Maharashtra": EscalationResource(
        name="Maharashtra State Legal Services Authority (MSLSA)",
        type="legal_aid",
        contact="022-22691395 · legalservices.maharashtra.gov.in",
        note=(
            "State-level free legal aid body; can direct you to your District Legal Services "
            "Authority."
        ),
    ),
}

_COMMERCIAL_REFERRAL_RESOURCE = EscalationResource(
    name="Licensed advocate via your State Bar Council",
    type="licensed_counsel_referral",
    note="If you arrange private counsel, bring any relevant documents to the first meeting.",
)


def _resources_for_state(state: str | None) -> list[EscalationResource]:
    resources = list(_NATIONAL_LEGAL_AID_RESOURCES)
    state_resource = _STATE_SLSA.get(state) if state else None
    if state_resource is not None:
        resources.append(state_resource)
    resources.append(_COMMERCIAL_REFERRAL_RESOURCE)
    return resources


def build_escalation_answer(
    *, reason: EscalationReason, issue_tags: list[str], state: str | None
) -> EscalationAnswer:
    message = _MESSAGES.get(reason, _MESSAGES["out_of_scope_practice_area"])
    return EscalationAnswer(
        escalation_required=True,
        answer_id=f"ans_{uuid.uuid4().hex[:20]}",
        jurisdiction=Jurisdiction(country="IN", state=state, forum=None, confidence="low"),
        issue_tags=issue_tags,
        risk_level="high",
        escalation=Escalation(
            reason=reason, message=message, resources=_resources_for_state(state)
        ),
    )
