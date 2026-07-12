"""
Quote-and-cite validation gate. THE highest-priority code in this phase
(06_COMPLIANCE_SAFETY_CHECKLIST.md: "Citation verification is a hard
blocking gate... every citation Lexora surfaces must trace to a retrieved
source from the ingestion pipeline — never generate a citation from
parametric memory").

Verification is a normalized substring check, not fuzzy/approximate
matching — approximate matching would defeat the entire point of this
gate. Normalization only absorbs whitespace/quote-character drift that
can happen even when a model is genuinely copying text verbatim (smart
vs. straight quotes, multiple spaces from chunk extraction artifacts);
it does not forgive a paraphrase or a materially different quote.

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


def _normalize(text: str) -> str:
    text = text.translate(_QUOTE_CHARS)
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
