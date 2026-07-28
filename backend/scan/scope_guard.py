"""
OCR-resilient escalation fallback for Document Scan & Risk Flagging.

generation/scope.py's classify_scope() is already real, tested, and used
by /api/query — this module does not change it or its behavior for that
path in any way. It exists because OCR (scan/extraction.py) can glue
whole lines together with no spaces at all: found running a real scan
against a synthetic notice, "This notice concerns divorce proceedings"
came back from RapidOCR as one unbroken string,
"Thisnoticeconcernsdivorceproceedingsbetween". Every \\b word-boundary in
classify_scope's regexes silently stops matching once that happens,
which could let a genuinely out-of-scope document (family, immigration,
tax, bankruptcy, criminal) through un-escalated — a materially more
serious failure direction than an over-eager escalation, since this
product's whole safety model requires out-of-scope topics to escalate,
never proceed to substantive analysis (06_COMPLIANCE_SAFETY_CHECKLIST.md,
"Out-of-scope query -> escalation, never a generated substantive
answer").

generation/state.py's detect_state() already does plain substring
matching (no \\b), so it's unaffected by this artifact — only the
escalation check needed a fix.

The fix is scoped to this feature only: derive a boundary-free version of
each of classify_scope's own OUT_OF_SCOPE_PATTERNS at runtime (the same
keyword lists, a single source of truth — never a second, hand-maintained
copy that could drift) and OR it in as a fallback, only when the strict,
already-anchored check found nothing. This can only make the scan feature
escalate MORE often than the strict check alone, never less — matching
generation/scope.py's own stated safe-failure direction ("false positives
[escalating something in-scope] are the safe failure direction, so the
keyword lists lean inclusive"). generation/scope.py itself is never
modified, so /api/query's already-verified behavior is completely
unaffected.
"""

from __future__ import annotations

import re
from functools import lru_cache

from generation.schema_models import EscalationReason
from generation.scope import OUT_OF_SCOPE_PATTERNS, ScopeClassification, classify_scope


@lru_cache
def _boundary_free_patterns() -> dict[str, re.Pattern[str]]:
    return {
        tag: re.compile(pattern.pattern.replace(r"\b", ""), re.IGNORECASE)
        for tag, pattern in OUT_OF_SCOPE_PATTERNS.items()
    }


def classify_scope_ocr_resilient(text: str) -> ScopeClassification:
    strict = classify_scope(text)
    if strict.escalation_required:
        return strict

    fallback_hits = [
        tag for tag, pattern in _boundary_free_patterns().items() if pattern.search(text)
    ]
    if not fallback_hits:
        return strict

    reason: EscalationReason = (
        "criminal_exposure" if "criminal_defense" in fallback_hits else "out_of_scope_practice_area"
    )
    return ScopeClassification(
        issue_tags=fallback_hits, escalation_required=True, escalation_reason=reason
    )
