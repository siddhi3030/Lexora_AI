"""
DPDP Act 2023 consent gate. 06_COMPLIANCE_SAFETY_CHECKLIST.md: "Consent
capture is explicit, itemized, and separate from general terms of
service." A query's text is personal data under DPDP once it names facts
about the user, so it must not leave Lexora's infrastructure to a
third-party LLM provider (Gemini/Groq) without the user having been told
that and having agreed.

This module enforces that in the one place every query actually flows
through before an LLM call — `generation/pipeline.py` — rather than
trusting a future caller to remember. The consent notice/checkbox itself
is Phase 9's job (frontend wiring to real calls); `consent_confirmed` is
the boolean Phase 9's API layer must obtain from the user and pass
through. Retrieval (local Postgres) and the rule-based scope
classifier/escalation template (no LLM call at all) never send query text
anywhere external, so they are not gated here — only the path that
actually calls a third-party provider is.
"""

from __future__ import annotations


class ConsentRequiredError(RuntimeError):
    """Raised when a query would reach a third-party LLM provider without confirmed consent."""


def require_consent(consent_confirmed: bool) -> None:
    if not consent_confirmed:
        raise ConsentRequiredError(
            "consent_confirmed must be true before a query can be sent to a third-party LLM "
            "provider (Gemini/Groq). The caller must obtain explicit, itemized user consent — "
            "informing them their question text is sent to a third-party AI provider — before "
            "calling generate(). See docs/project-context/06_COMPLIANCE_SAFETY_CHECKLIST.md "
            "section 3 (DPDP Act consent capture)."
        )


class DocumentScanConsentRequiredError(RuntimeError):
    """Raised when an uploaded document would be OCR'd/analyzed without confirmed consent."""


def require_scan_consent(consent_confirmed: bool) -> None:
    """
    Document Scan & Risk Flagging's own itemized consent — distinct from require_consent
    above (general query text) AND from accounts/consent.py's DocumentConsentRequiredError
    (Feature #5's logged-in, permanently-stored document consent). This feature is
    deliberately anonymous and ephemeral (no login, nothing persisted), so there is no
    account row to store a consent timestamp against — the same "explicit, itemized,
    separate from general terms of service" DPDP standard
    (06_COMPLIANCE_SAFETY_CHECKLIST.md section 3) is instead satisfied the same way
    require_consent's query-time consent is: a per-request boolean the frontend can only set
    true after showing the user this feature's own consent notice (a document you upload here
    is OCR'd/read locally, and relevant excerpts may be sent to a third-party LLM provider —
    Gemini/Groq — to identify and ground risk flags; nothing is stored after the response is
    sent).
    """
    if not consent_confirmed:
        raise DocumentScanConsentRequiredError(
            "consent_confirmed must be true before an uploaded document can be scanned. The "
            "caller must obtain explicit, itemized user consent — informing them the document "
            "is read locally (OCR if needed) and relevant excerpts may be sent to a "
            "third-party LLM provider (Gemini/Groq) to identify and ground risk flags, and that "
            "nothing is stored after the response is sent — before calling scan_document(). See "
            "docs/project-context/06_COMPLIANCE_SAFETY_CHECKLIST.md section 3 (DPDP Act consent "
            "capture)."
        )
