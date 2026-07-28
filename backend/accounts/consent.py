"""
DPDP Act 2023 consent gate for personal-document use — distinct from
generation/consent.py's per-query consent. Sending a user's own uploaded
document content to a third-party LLM provider is a materially more
sensitive data flow than a typed question (a real lease/contract can
carry a user's actual name, address, signature), so
06_COMPLIANCE_SAFETY_CHECKLIST.md section 3's "explicit, itemized"
consent requirement means this gets its own flag — captured once, at
upload time (`User.document_llm_consent_at`, accounts/repository.py),
not silently folded into the existing query-time consent.

Versioned (Part A fix): the original copy only disclosed the
query-relevant-excerpts flow (retrieval.personal.personal_document_search).
Feature #3 added a second, materially different flow — summarization
sends the ENTIRE document, unconditionally, not triggered by or scoped to
a question — which the original wording never disclosed. DPDP's
explicit-itemized standard means a user who clicked "I agree" to the
narrower, original copy has not actually consented to the broader one; a
stored `document_llm_consent_at` from before this version therefore no
longer counts as current consent, even though it's non-NULL, until the
user actually sees CURRENT_CONSENT_COPY and confirms it again.
"""

from __future__ import annotations

from accounts.db_models import User

CURRENT_DOCUMENT_CONSENT_VERSION = 2
"""
Bump this — and CURRENT_CONSENT_COPY below — again the next time a
genuinely new data flow is added that this copy doesn't already honestly
describe. Comparison/multi-document summarization (Features #6/#7) are
deliberately NOT treated as a new flow requiring version 3: both send a
user's own already-uploaded document(s) in full for a plain-language
document-analysis task, the same character of disclosure "the complete
document is sent when I request a plain-language summary or comparison
of it" already covers — not a new category the way summarization's
whole-document flow was new relative to query-time excerpts.
"""

CURRENT_CONSENT_COPY = (
    "Documents I upload may be sent to a third-party AI provider (Google Gemini, or Groq) in "
    "two ways: (1) relevant excerpts are sent when they help answer a question I ask, and "
    "(2) the complete document is sent when I request a plain-language summary or comparison "
    "of it."
)
"""The literal copy shown in the frontend consent checkbox — kept here, not just in the
frontend, so backend and frontend can never independently drift on what version N actually
said. frontend/src/components/documents/DocumentsModal.tsx renders this string verbatim."""


class DocumentConsentRequiredError(RuntimeError):
    """Raised when a personal document would be searched, summarized, or compared without
    confirmed, current-version consent."""


def is_document_consent_current(user: User | None) -> bool:
    return (
        user is not None
        and user.document_llm_consent_at is not None
        and user.document_llm_consent_version == CURRENT_DOCUMENT_CONSENT_VERSION
    )


def require_document_consent(user: User | None) -> None:
    if not is_document_consent_current(user):
        raise DocumentConsentRequiredError(
            "This account has not confirmed the current document-upload consent notice, so "
            "personal documents cannot be searched, summarized, compared, or otherwise sent to "
            "a third-party LLM provider (Gemini/Groq). See "
            "docs/project-context/06_COMPLIANCE_SAFETY_CHECKLIST.md section 3."
        )
