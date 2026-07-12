"""
Quote-and-cite validation gate. THE highest-priority code in this phase
(06_COMPLIANCE_SAFETY_CHECKLIST.md: "Citation verification is a hard
blocking gate... every citation Lexora surfaces must trace to a retrieved
source from the ingestion pipeline — never generate a citation from
parametric memory").

Verification is a normalized substring check, not fuzzy/approximate
matching — approximate matching would defeat the entire point of this
gate. Normalization only absorbs whitespace/quote-character/amendment-
bracket drift that can happen even when a model is genuinely copying text
verbatim (smart vs. straight quotes, multiple spaces from chunk extraction
artifacts, the inline `N[...]` amendment-history marker PDFs print around
text inserted by a later amendment — see ingestion/chunker.py's docstring
and 11_KNOWN_LIMITATIONS_BACKLOG.md's L2); it does not forgive a paraphrase
or a materially different quote.

The amendment-bracket case was a real, reproducible failure found running
Phase 9's live end-to-end verification, not anticipated up front: Groq
(fallback provider) consistently "cleaned up" a real chunk's
`1[industrial or other establishment]` into a quote reading
`industrial or other establishment` — a faithful, correct quote of the
actual legal text, but not a literal substring of the stored chunk_text,
so the gate was rejecting genuine quotes. Stripping the bracket *marker*
(not its contents) for comparison is the same category of normalization
as the existing whitespace/quote-character handling, not a loosening of
the "no paraphrase" rule — the words being compared are identical either
way.

Failures are logged with full detail (query, source_id, both the claimed
and real text) — this list is exactly what an audit trail needs, per the
project brief's "every answer reproducible from logs" requirement.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass

from generation.model_content import ModelQuote

logger = logging.getLogger("lexora.citation_gate")

_WHITESPACE_RUN = re.compile(r"\s+")
_QUOTE_CHARS = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})
_AMENDMENT_BRACKET_OPEN = re.compile(r"\d{1,3}\[")


def _normalize(text: str) -> str:
    text = text.translate(_QUOTE_CHARS)
    text = _AMENDMENT_BRACKET_OPEN.sub("", text)
    text = text.replace("]", "")
    return _WHITESPACE_RUN.sub(" ", text).strip()


@dataclass
class QuoteVerification:
    source_id: str
    quoted_passage: str
    verified: bool
    failure_reason: str | None = None
    """"unknown_source_id" or "not_a_substring_of_retrieved_text"."""


def verify_quotes(
    quotes: list[ModelQuote], real_chunk_text_by_source_id: dict[str, str], *, query: str
) -> list[QuoteVerification]:
    results = []
    for q in quotes:
        real_text = real_chunk_text_by_source_id.get(q.source_id)

        if real_text is None:
            logger.warning(
                "citation_gate: unknown source_id",
                extra={
                    "query": query,
                    "source_id": q.source_id,
                    "quoted_passage": q.quoted_passage,
                    "known_source_ids": list(real_chunk_text_by_source_id),
                },
            )
            results.append(
                QuoteVerification(
                    source_id=q.source_id,
                    quoted_passage=q.quoted_passage,
                    verified=False,
                    failure_reason="unknown_source_id",
                )
            )
            continue

        verified = _normalize(q.quoted_passage) in _normalize(real_text)
        if not verified:
            logger.warning(
                "citation_gate: quote not found in retrieved source text",
                extra={
                    "query": query,
                    "source_id": q.source_id,
                    "quoted_passage": q.quoted_passage,
                    "real_chunk_text": real_text,
                },
            )
        results.append(
            QuoteVerification(
                source_id=q.source_id,
                quoted_passage=q.quoted_passage,
                verified=verified,
                failure_reason=None if verified else "not_a_substring_of_retrieved_text",
            )
        )
    return results


def all_verified(results: list[QuoteVerification]) -> bool:
    return len(results) > 0 and all(r.verified for r in results)
