"""
Deterministic clause-level diffing for Document Comparison (Feature #6).

Splits each document into an ordered list of clauses (numbered-list-aware,
with a paragraph-split fallback), then aligns clauses between the two
documents using difflib's sequence matching — not a freeform LLM
comparison and not a naive positional/line diff. Aligning on normalized
clause CONTENT (with any leading clause number stripped, not the number
itself) is what makes an inserted or removed clause register as exactly
that, rather than cascading into "changed" for every clause that follows
it once the numbering shifts.

Real bug this replaces (found running this feature's own debug session,
2026-07-28): compare_documents() previously diffed two independently
LLM-generated DocumentSummary objects, never the documents' actual text.
Because summarize_document() is not deterministic (temperature=0.2, free
prose), two summaries of the SAME unchanged clause came back worded
differently across separate calls — and the comparison step, seeing only
that wording difference, reported a risk_shift/change that did not exist
in the source documents at all. Running one single-controlled-change test
case three times in a row produced three different sets of reported
differences, including fabricated ones on completely unchanged clauses —
confirming the freeform-LLM-on-summaries design was the root cause, not a
prompt-wording or threshold issue. This module does the factual diffing
instead: no LLM call, so no non-determinism, and every reported
difference traces to an exact clause-text comparison, not a model's
opinion of two paraphrases.
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass

_NUMBERED_CLAUSE = re.compile(r"^[ \t]*(\d{1,3})[.)][ \t]+", re.MULTILINE)


def split_into_clauses(text: str) -> list[str]:
    """
    Numbered-list-aware: most contracts/notices number their clauses
    ("1. Rent: ...", "2. Security Deposit: ..."). Splitting on that
    boundary keeps each clause as one unit regardless of later
    renumbering — the number itself is stripped before comparison (see
    _normalize) so a shifted number never looks like a text change on its
    own. Falls back to blank-line paragraph splitting for documents with
    no numbered clauses (e.g. a plain notice letter).
    """
    stripped = text.strip()
    if not stripped:
        return []

    matches = list(_NUMBERED_CLAUSE.finditer(stripped))
    if len(matches) >= 2:
        clauses = []
        for i, m in enumerate(matches):
            start = m.start()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(stripped)
            clause = stripped[start:end].strip()
            if clause:
                clauses.append(clause)
        return clauses

    paragraphs = [p.strip() for p in re.split(r"\n[ \t]*\n", stripped)]
    return [p for p in paragraphs if p]


def _normalize(clause: str) -> str:
    """Strips the leading clause number/label and collapses whitespace, so alignment is
    based on content, not position or numbering."""
    without_number = _NUMBERED_CLAUSE.sub("", clause, count=1)
    return re.sub(r"\s+", " ", without_number).strip().lower()


@dataclass
class ClauseDiff:
    only_in_a: list[str]
    """Clause text present in document A with no counterpart in B."""
    only_in_b: list[str]
    """Clause text present in document B with no counterpart in A."""
    changed: list[tuple[str, str]]
    """(clause_in_a, clause_in_b) pairs aligned to the same position but with different text."""
    unchanged_count: int

    @property
    def has_differences(self) -> bool:
        return bool(self.only_in_a or self.only_in_b or self.changed)


def diff_documents(text_a: str, text_b: str) -> ClauseDiff:
    clauses_a = split_into_clauses(text_a)
    clauses_b = split_into_clauses(text_b)
    normalized_a = [_normalize(c) for c in clauses_a]
    normalized_b = [_normalize(c) for c in clauses_b]

    matcher = difflib.SequenceMatcher(None, normalized_a, normalized_b, autojunk=False)
    only_in_a: list[str] = []
    only_in_b: list[str] = []
    changed: list[tuple[str, str]] = []
    unchanged_count = 0

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            unchanged_count += i2 - i1
        elif tag == "delete":
            only_in_a.extend(clauses_a[i1:i2])
        elif tag == "insert":
            only_in_b.extend(clauses_b[j1:j2])
        elif tag == "replace":
            # Pair up same-position replacements 1:1 where counts match (the common case:
            # one clause edited into another); any count mismatch degrades to reporting
            # the extras as pure additions/removals rather than guessing a pairing.
            a_slice = clauses_a[i1:i2]
            b_slice = clauses_b[j1:j2]
            paired = min(len(a_slice), len(b_slice))
            for k in range(paired):
                changed.append((a_slice[k], b_slice[k]))
            only_in_a.extend(a_slice[paired:])
            only_in_b.extend(b_slice[paired:])

    return ClauseDiff(
        only_in_a=only_in_a, only_in_b=only_in_b, changed=changed, unchanged_count=unchanged_count
    )
