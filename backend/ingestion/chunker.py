"""
Turns a parsed Section into one or more chunk records.

Hierarchy target is Chapter > Part > Section > Sub-section (not flat text).
Chapter/Part/Section come from statute_parser's TocEntry.section_path
already. Sub-section splitting is attempted here: when a section's body has
a clean, sequential "(1) ... (2) ... (3) ..." top-level enumeration (the
standard Indian drafting style), each sub-section becomes its own chunk
with the hierarchy extended one level. Sections without that clean pattern
(most short sections, definitions, single-sentence rules) become a single
chunk at Section granularity — reported honestly as such, not padded out
with a fake sub-section level.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ingestion.statute_parser import FOOTNOTE_OPENING, Section

# Only a top-level, sequentially-numbered "(1)", "(2)", ... run counts as
# real sub-section structure — this avoids false splits on cross-references
# like "clause (a) of sub-section (2)" appearing mid-sentence, since those
# don't form a clean 1,2,3... sequence starting at the section's own text.
_SUBSECTION_MARKER = re.compile(r"\((\d+)\)")

_DEADLINE_WORDS = re.compile(
    r"\b(within|days?|months?|years?|weeks?|forthwith|immediately|prescribed period|"
    r"limitation|before the expiry|notice period)\b",
    re.IGNORECASE,
)
_EXCEPTION_WORDS = re.compile(
    r"\b(provided that|except|unless|save as|notwithstanding|other than|shall not apply)\b",
    re.IGNORECASE,
)
_RULE_WORDS = re.compile(
    r"\b(shall|must|is entitled|is liable|is required|is bound|it is unlawful|"
    r"no person shall|every employer|every person)\b",
    re.IGNORECASE,
)

# Amendment-history footnotes are printed inline in these PDFs, numbered
# like real sections but living inside a section's own body text (e.g.
# "1. Subs. by Act 38 of 1982, s. 2 (w.e.f. 15-10-1982)."). statute_parser's
# sequential anchor match keeps these from being mistaken for section
# boundaries (using the same FOOTNOTE_OPENING vocabulary), but a footnote
# can still land *inside* an already-sliced section's body rather than at
# its boundary — left alone, this editorial/amendment-history text would
# end up quoted as if it were substantive rule text. Stripped here,
# line-by-line, before chunking.
_FOOTNOTE_LINE = re.compile(
    r"(?m)^\s*\d{1,3}\*?\.\s+" + FOOTNOTE_OPENING + r".*$",
    re.IGNORECASE,
)

# Some India Code state-Act PDFs are annotated editions, not bare Act text —
# found ingesting the Delhi Shops and Establishments Act, 1954 for real: 27
# separate case-law commentary blocks, each introduced by a standalone
# "COMMENTS" heading line, are interleaved section-by-section into the
# extracted text (e.g. section 8's real ~700-character rule text was
# followed by ~4,500 characters of case citations and judicial commentary
# under exactly this heading). Left in, that commentary would be presented
# with the same citation kind/title as the Act's own primary text — a real
# citation-accuracy problem, not a formatting nit, given this project's
# non-negotiable that citations must trace to real PRIMARY source text.
# Every section's body is truncated at the first standalone "COMMENTS" line;
# harmless for every other source, which never contains one.
_COMMENTS_HEADING = re.compile(r"(?m)^\s*COMMENTS\s*$")


def _strip_editorial_noise(text: str) -> str:
    stripped = _FOOTNOTE_LINE.sub("", text)
    comments_match = _COMMENTS_HEADING.search(stripped)
    if comments_match:
        stripped = stripped[: comments_match.start()]
    return re.sub(r"\n{2,}", "\n", stripped).strip()


@dataclass
class Chunk:
    section_number: str
    subsection_number: str | None
    section_path: str
    text: str
    contains_rule_text: bool
    contains_deadline: bool
    contains_exceptions: bool


def _find_subsection_spans(body: str) -> list[tuple[int, str, int]]:
    """Returns [(start_offset, label, end_offset), ...] for a clean 1,2,3,... run."""
    candidates = [(m.start(), m.group(1)) for m in _SUBSECTION_MARKER.finditer(body)]
    if not candidates:
        return []

    # Walk forward looking for the first "(1)", then require immediately
    # increasing integers (not necessarily adjacent matches, but in order
    # with no skipped/out-of-order numbers) to count as real structure.
    sequence: list[tuple[int, str]] = []
    expected = 1
    for offset, num in candidates:
        if int(num) == expected:
            sequence.append((offset, num))
            expected += 1

    if len(sequence) < 2:
        return []  # a single "(1)" with no "(2)" isn't a real enumeration

    spans = []
    for i, (offset, num) in enumerate(sequence):
        end = sequence[i + 1][0] if i + 1 < len(sequence) else len(body)
        spans.append((offset, num, end))
    return spans


def _labels_for(text: str) -> tuple[bool, bool, bool]:
    return (
        bool(_RULE_WORDS.search(text)),
        bool(_DEADLINE_WORDS.search(text)),
        bool(_EXCEPTION_WORDS.search(text)),
    )


def chunk_section(section: Section) -> list[Chunk]:
    body = _strip_editorial_noise(section.body)
    spans = _find_subsection_spans(body)

    if not spans:
        rule, deadline, exception = _labels_for(body)
        return [
            Chunk(
                section_number=section.number,
                subsection_number=None,
                section_path=section.section_path,
                text=body,
                contains_rule_text=rule,
                contains_deadline=deadline,
                contains_exceptions=exception,
            )
        ]

    # Preamble text before "(1)" (the section's chapeau, e.g. "Every employer
    # shall be responsible for—") is prepended to each sub-section chunk so
    # each one reads standalone rather than needing its sibling for context.
    preamble = body[: spans[0][0]].strip()

    chunks = []
    for offset, num, end in spans:
        sub_text = body[offset:end].strip()
        full_text = f"{preamble} {sub_text}".strip() if preamble else sub_text
        rule, deadline, exception = _labels_for(full_text)
        chunks.append(
            Chunk(
                section_number=section.number,
                subsection_number=num,
                section_path=f"{section.section_path} > Sub-section ({num})",
                text=full_text,
                contains_rule_text=rule,
                contains_deadline=deadline,
                contains_exceptions=exception,
            )
        )
    return chunks
