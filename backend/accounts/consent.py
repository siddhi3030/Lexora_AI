"""
DPDP Act 2023 consent gate for personal-document retrieval — distinct
from generation/consent.py's per-query consent. Sending a user's own
uploaded document content to a third-party LLM provider is a materially
more sensitive data flow than a typed question (a real lease/contract
can carry a user's actual name, address, signature), so
06_COMPLIANCE_SAFETY_CHECKLIST.md section 3's "explicit, itemized"
consent requirement means this gets its own flag — captured once, at
upload time (`User.document_llm_consent_at`, accounts/repository.py),
not silently folded into the existing query-time consent.
"""

from __future__ import annotations


class DocumentConsentRequiredError(RuntimeError):
    """Raised when a personal document would be searched/retrieved without confirmed consent."""


def require_document_consent(document_consent_given: bool) -> None:
    if not document_consent_given:
        raise DocumentConsentRequiredError(
            "This account has not confirmed the document-upload consent yet, so personal "
            "documents cannot be searched or sent to a third-party LLM provider (Gemini/Groq). "
            "Consent is captured once, at upload time — see "
            "docs/project-context/06_COMPLIANCE_SAFETY_CHECKLIST.md section 3."
        )
