"""
Parser for short, flat "numbered provision" legal texts that don't have
statute_parser.py's "ARRANGEMENT OF SECTIONS" table of contents to anchor
against and have no Chapter/Part hierarchy — delegated legislation
(Rules) and an individual Order/Schedule carved out of a much larger
Code. Used for two sources in the 2026-07-28 corpus expansion:

- the Consumer Protection (E-Commerce) Rules, 2020's 8 Rules
- the Code of Civil Procedure, 1908's Order XXXVII (Summary Procedure),
  whose 7 Rules are extracted from the much larger CPC document by
  ingestion/sources.py before this parser ever sees the text (this
  parser has no idea a bigger Code exists around them)

Unlike statute_parser's sequential-anchor-against-TOC approach (necessary
for a 100+ section Act, where a mis-anchored footnote could otherwise
silently swallow a real section), a short, flat document's own numbered
provisions are supplied directly by the caller as a verified (number,
heading) list rather than auto-extracted from a table of contents — both
of this parser's real sources are short enough that this list was
prepared by reading the actual source text once, not guessed. The
boundary-finding logic itself (anchor_sections) is the same proven code
statute_parser.py uses, reused rather than duplicated.
"""

from __future__ import annotations

from ingestion.statute_parser import (
    ParseResult,
    Section,
    TocEntry,
    anchor_sections,
    normalize_whitespace,
)


def parse_rules(
    full_text: str,
    entries: list[tuple[str, str]],
    *,
    title: str,
    root_label: str,
    unit_label: str = "Rule",
) -> ParseResult:
    """
    entries: ordered (number, heading) pairs, verified against the real source text.
    root_label: prefixed onto every entry's section_path (e.g. "CPC Order XXXVII (Summary
    Procedure)" or "Consumer Protection (E-Commerce) Rules, 2020"), playing the same role
    statute_parser.py's Chapter does.
    unit_label: "Rule" by default — both of this parser's real sources are delegated
    legislation/a Code's Order, cited as "rules" in real Indian legal drafting, not
    "sections" (statute_parser.py's TocEntry.unit_label default).
    """
    toc = [
        TocEntry(
            number=num,
            heading=heading,
            omitted=False,
            chapter=root_label,
            part=None,
            unit_label=unit_label,
        )
        for num, heading in entries
    ]
    body = normalize_whitespace(full_text)
    sections, missing = anchor_sections(body, toc)

    return ParseResult(act_title=title, toc=toc, sections=sections, missing=missing)


__all__ = ["ParseResult", "Section", "parse_rules"]
