"""
Section-aware parser for India Code central Act PDFs.

Design note (Phase 5 lessons carried forward — see the phase report for the
full story): a naive "number at line start" regex over a statute's body
text is unreliable for two independent reasons that both bit the discarded
first attempt:

1. Amendment footnotes are themselves numbered "1.", "2.", ... and reset
   per page, so they collide with a plain `^\\d+\\.` heading regex.
2. Section headings terminate inconsistently — most are followed by an
   em-dash before the body ("Rule-making power.—(1) ..."), but not
   reliably every one, and extraction whitespace varies too
   ("loss .—" has a stray space the source text doesn't).

The fix used here doesn't try to out-guess punctuation at all. Every Act's
PDF opens with an authoritative "ARRANGEMENT OF SECTIONS" table of contents
listing every section number in order (including numbers marked
`[Repealed.]` / `[Omitted]`, which have no body). We treat that list as
ground truth and do a **sequential anchor match**: walk the body text
top-to-bottom, and accept a `<number>.` line as a real section start only
when `<number>` is the *next expected* number from the TOC, in order. This
is immune to trailing punctuation (we never look at it) and immune to
footnote noise (a footnote's number essentially never equals the specific
next section number we're waiting for, since section numbers only advance
forward once matched).

The TOC is also where chapter/part hierarchy lives (e.g. "CHAPTER I / OF
THE COMMUNICATION, ACCEPTANCE AND REVOCATION OF PROPOSALS" followed by its
section numbers, sometimes with a finer sub-heading like "Void agreements"
in between) — a line-based scan over the TOC builds `section_path` for
every entry from this, rather than flattening everything to just a number.

If the scan finishes without placing every non-omitted TOC entry, that is
surfaced as a real gap (`ParseResult.missing`) — never silently dropped.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# ARRANG(E)MENT OF SECTIONS — the "E" is made optional because the Sale of
# Goods Act, 1930's own India Code PDF has a genuine typo in its own
# printed heading ("ARRANGMENT OF SECTIONS", missing the "E"), found
# ingesting that Act for real, not anticipated up front. Tolerating it here
# is safer than requiring every source PDF to be typo-free.
_TOC_HEADER = re.compile(r"ARRANG(?:E)?MENT OF SECTIONS", re.IGNORECASE)
_WS_RUN = re.compile(r"[ \t]+")
_OMITTED_MARKER = re.compile(r"^\[(repealed|omitted)\.?\]", re.IGNORECASE)
_ENTRY_LINE = re.compile(r"^(\d+[A-Z]?)\.\s+(.+)$")
_CHAPTER_LINE = re.compile(r"^CHAPTER\s+([IVXLCDM]+|\d+[A-Z]?)\b\.?\s*$", re.IGNORECASE)
_NOISE_LINE = re.compile(r"^(_{3,}|SECTIONS)$", re.IGNORECASE)

# Amendment-footnote openings. Shared with ingestion/chunker.py's
# _strip_footnotes (which removes whole footnote LINES from already-sliced
# section bodies) — here the same vocabulary guards section-BOUNDARY
# detection itself. A footnote can be numbered exactly the section number
# the sequential scan is currently waiting for (footnotes reset per page,
# and print at the page bottom — i.e. textually *before* the next page's
# real section heading), which number-sequencing alone doesn't catch: e.g.
# real Payment of Wages Act text had a footnote "4. The words [...] omitted
# by Act 51 of 1970..." positioned before the real section 4 heading, which
# without this guard gets matched as section 4 itself, leaving the actual
# section empty. The fix doesn't depend on ordering — it excludes anything
# footnote-shaped from ever being a candidate boundary in the first place.
FOOTNOTE_OPENING = (
    r"(?:Subs\.|Ins\.|Rep\.|Omitted\b|Added\b|Renumbered\b|Substituted\b|"
    r"The words?\b|The Act has been extended|Explanation renumbered|See\b)"
)


@dataclass
class TocEntry:
    number: str
    heading: str
    omitted: bool
    chapter: str | None
    part: str | None
    unit_label: str = "Section"
    """"Section" for a standard Act; "Rule" for delegated legislation or a Code's Order (see
    ingestion/rules_parser.py) — these are genuinely different citation units in Indian legal
    drafting, not interchangeable wording."""

    @property
    def section_path(self) -> str:
        pieces = [p for p in (self.chapter, self.part) if p]
        pieces.append(f"{self.unit_label} {self.number}")
        return " > ".join(pieces)


@dataclass
class Section:
    number: str
    heading: str
    body: str
    """Raw text from this section's heading line up to (not including) the next section's."""
    section_path: str


@dataclass
class ParseResult:
    act_title: str
    toc: list[TocEntry]
    sections: list[Section]
    missing: list[str] = field(default_factory=list)

    @property
    def expected_total(self) -> int:
        """Non-omitted TOC entries — the real completeness target."""
        return sum(1 for e in self.toc if not e.omitted)

    @property
    def is_complete(self) -> bool:
        return not self.missing and len(self.sections) == self.expected_total


def normalize_whitespace(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return _WS_RUN.sub(" ", text)


def _parse_toc_lines(toc_text: str) -> list[TocEntry]:
    """
    Line-based scan building chapter/part hierarchy. Lines are one of:
      - "CHAPTER <roman>" — starts a new chapter; the following non-entry
        line(s) up to the next entry/chapter are the chapter's title.
      - a bare title-ish line (not a chapter, not an entry, not noise) —
        treated as a "part" label scoped until the next chapter/part/entry,
        accumulated across consecutive lines (part titles sometimes wrap).
      - "<number>. <heading>" — a TOC entry, tagged with current chapter/part.

    Two structural quirks are filtered out here, not treated as chapter/part
    labels:
      - bare page-number lines (page breaks land mid-TOC)
      - period-terminated bare lines, e.g. section 1 in the Contract Act
        lists "Extent." / "Commencement." / "Saving." as its own unlabeled
        sub-clauses in the TOC — these belong to the section above them, not
        to whatever section comes next. Genuine part labels observed across
        all three Acts ("Void agreements", "Time and place for performance")
        never end in a period, which is what distinguishes them here.
    """
    entries: list[TocEntry] = []
    current_chapter: str | None = None
    # True for an ALL-CAPS stand-in like "PRELIMINARY", not a real "CHAPTER n"
    chapter_is_pseudo = False
    pseudo_chapter_has_entries = False
    current_part: str | None = None
    pending_part: list[str] = []
    pending_chapter_title: list[str] = []
    awaiting_chapter_title = False

    def flush_pending_part() -> None:
        nonlocal current_part, pending_part
        if pending_part:
            current_part = " ".join(pending_part)
            pending_part = []

    for raw_line in toc_text.splitlines():
        line = raw_line.strip()
        if not line or _NOISE_LINE.match(line) or line.isdigit():
            continue

        chapter_m = _CHAPTER_LINE.match(line)
        if chapter_m:
            current_chapter = f"Chapter {chapter_m.group(1)}"
            chapter_is_pseudo = False
            pseudo_chapter_has_entries = False
            pending_chapter_title = []
            awaiting_chapter_title = True
            current_part = None
            pending_part = []
            continue

        entry_m = _ENTRY_LINE.match(line)
        if entry_m:
            if awaiting_chapter_title and pending_chapter_title:
                current_chapter = f"{current_chapter}: {' '.join(pending_chapter_title)}"
            awaiting_chapter_title = False
            flush_pending_part()
            if chapter_is_pseudo:
                pseudo_chapter_has_entries = True
            number, heading = entry_m.group(1), entry_m.group(2).strip()
            entries.append(
                TocEntry(
                    number=number,
                    heading=heading,
                    omitted=bool(_OMITTED_MARKER.match(heading)),
                    chapter=current_chapter,
                    part=current_part,
                )
            )
            continue

        if awaiting_chapter_title:
            # Chapter-title continuations are accumulated regardless of
            # trailing punctuation — unlike part labels, some Acts' chapter
            # titles do end in a period (e.g. "CONSUMER PROTECTION COUNCILS.").
            pending_chapter_title.append(line)
            continue

        if line.endswith("."):
            # A section's own unlabeled sub-clause (see docstring) — not a
            # chapter title, not a part label. Ignored either way.
            continue

        pseudo_reusable = chapter_is_pseudo and not pseudo_chapter_has_entries
        if line.isupper() and (current_chapter is None or pseudo_reusable):
            # e.g. "PRELIMINARY" acting as a pseudo-chapter before Chapter I.
            # If a prior pseudo-chapter (like "PREAMBLE") never actually got
            # an entry under it, this line supersedes it rather than being
            # demoted to a "part" — Kept in the Act's own printed casing
            # rather than prettified: traceability means matching the
            # source text, not improving it.
            current_chapter = line
            chapter_is_pseudo = True
            current_part = None
            pending_part = []
        else:
            pending_part.append(line)

    return entries


def extract_toc(full_text: str) -> tuple[list[TocEntry], int, str]:
    """
    Returns (entries, char_offset_where_toc_ends, act_title). The TOC ends at
    the second appearance of the Act's own title line (first is the TOC
    banner, second is the real enactment header) — every India Code Act PDF
    observed for this phase follows that layout.
    """
    header_match = _TOC_HEADER.search(full_text)
    if not header_match:
        raise ValueError("No 'ARRANGEMENT OF SECTIONS' header found — unexpected PDF layout")

    # Find the Act's own title (first substantive line of the document,
    # skipping bare page-number lines like "1") and locate its SECOND
    # occurrence, which marks where the real body starts.
    first_lines = full_text[: header_match.start()].strip().splitlines()
    title_line = next(
        (line.strip() for line in first_lines if line.strip() and not line.strip().isdigit()),
        "",
    )
    if not title_line:
        raise ValueError("Could not determine Act title from the first page")

    # Case- and whitespace-insensitive: the exact title string on the cover
    # page doesn't reliably match the real enactment header's formatting.
    # Two real, independent mismatches found ingesting sources for this
    # phase, both silently treating the ENTIRE rest of the document as "TOC
    # text" and leaving zero characters for the real body (144/144 and
    # 109/109 sections respectively came back missing):
    #   - Code on Wages, 2019's "[As on <date>]" consolidated PDF variant
    #     has a title-case cover title ("The Code on Wages, 2019") but an
    #     ALL-CAPS real header ("THE CODE ON WAGES, 2019").
    #   - The Delhi Shops and Establishments Act, 1954's cover title is one
    #     line, but the real header wraps across two PDF lines ("THE DELHI
    #     SHOPS AND ESTABLISHMENTS \nACT, 1954"), so even a case-insensitive
    #     exact-string search can't span the embedded newline.
    # Splitting the title into whitespace-separated tokens and joining them
    # with `\s+` handles both: safe here specifically because the title
    # itself is long/specific enough not to collide with anything else in
    # the document even with case and whitespace loosened.
    title_pattern = r"\s+".join(re.escape(token) for token in title_line.split())
    second_match = re.search(title_pattern, full_text[header_match.end() :], re.IGNORECASE)
    second_occurrence = header_match.end() + second_match.start() if second_match else -1
    toc_text = (
        full_text[header_match.end() : second_occurrence]
        if second_occurrence > 0
        else full_text[header_match.end() :]
    )

    entries = _parse_toc_lines(normalize_whitespace(toc_text))
    body_start = second_occurrence if second_occurrence > 0 else len(full_text)
    return entries, body_start, title_line


def anchor_sections(body: str, expected: list[TocEntry]) -> tuple[list[Section], list[str]]:
    """
    Sequential anchor scan: find each expected entry's number, in order, searching only
    forward from the previous match, and slice each section's body from its own anchor up to
    the next one's. Shared by parse_statute (a full Act, anchored against its own
    "ARRANGEMENT OF SECTIONS") and ingestion/rules_parser.py's parse_rules (a short, flat
    Rules/Order document with no TOC of its own — the caller supplies `expected` directly).
    """
    sections: list[Section] = []
    missing: list[str] = []
    cursor = 0
    anchor_positions: list[tuple[TocEntry, int]] = []

    for entry in expected:
        # \.\s* (not \s+) after the period: real text sometimes has zero
        # space after the period, e.g. '1[16."Undue influence" defined.—...'
        # — the footnote bracket "1[" touches "16" and "16." touches the
        # opening quote with no space either side. The prefix's trailing "["
        # is also optional: some footnote markers glue a bare digit directly
        # onto the section number with no bracket at all, e.g. '1151. Care
        # to be taken by bailee' for what is really section 151.
        #
        # \s* is also allowed BEFORE the period (between the number and its
        # own "."), e.g. the Code on Wages, 2019's real extracted text has
        # '39 .Time limit for payment of bonus' — a stray PDF-extraction
        # space between the number and its terminating period (the same
        # general artifact class as backlog L14's word-internal spaces, but
        # narrow and safe to tolerate here specifically: this pattern is
        # already anchored to the exact next expected number in sequence
        # and guarded by the footnote-opening negative lookahead below, so
        # allowing whitespace in one fixed spot doesn't loosen either guard).
        #
        # The negative lookahead excludes footnote-shaped continuations
        # (see FOOTNOTE_OPENING above) from ever matching as a boundary —
        # sequential-number gating alone isn't enough, since a footnote can
        # legitimately carry the exact number we're waiting for.
        #
        # The real number+period is captured in group 1 so the slice below
        # can start there — not at the match start, which would otherwise
        # drag the leading footnote-noise prefix (e.g. "1151." -> keep only
        # "151.") into the extracted section body.
        pat = re.compile(
            r"(?m)^\s*(?:\d{0,3}\*?\[?)?\s*("
            + re.escape(entry.number)
            + r"\s*\.\s*(?!"
            + FOOTNOTE_OPENING
            + r")\S)"
        )
        m = pat.search(body, cursor)
        if not m:
            missing.append(entry.number)
            continue
        anchor_positions.append((entry, m.start(1)))
        cursor = m.start(1) + 1

    for i, (entry, start) in enumerate(anchor_positions):
        end = anchor_positions[i + 1][1] if i + 1 < len(anchor_positions) else len(body)
        sections.append(
            Section(
                number=entry.number,
                heading=entry.heading,
                body=body[start:end].strip(),
                section_path=entry.section_path,
            )
        )

    return sections, missing


def parse_statute(full_text: str) -> ParseResult:
    toc, body_start, title_line = extract_toc(full_text)
    if not toc:
        raise ValueError("TOC header found but no section entries parsed from it")

    body = normalize_whitespace(full_text[body_start:])
    expected = [e for e in toc if not e.omitted]
    sections, missing = anchor_sections(body, expected)

    return ParseResult(act_title=title_line, toc=toc, sections=sections, missing=missing)
