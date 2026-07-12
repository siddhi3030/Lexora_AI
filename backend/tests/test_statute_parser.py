"""
Unit tests against a small synthetic Act text, modeled on the real layout
quirks found in the India Code PDFs this phase ingests: a PRELIMINARY
pseudo-chapter before the first real CHAPTER, an [Omitted] section, a
lettered section (12A), amendment-footnote noise that numbers like real
sections, and inconsistent heading terminators (some em-dash, one bare
period) — this is deliberately the scenario lesson #2 (Payment of Wages
Act) warned about.
"""

from ingestion.statute_parser import parse_statute

SAMPLE_ACT = """1

THE SAMPLE ACT, 1999
____________
ARRANGEMENT OF SECTIONS
____________
SECTIONS
PRELIMINARY
1. Short title.
2. Definitions.

CHAPTER I
OF GENERAL RULES
3. General rule.
4. [Omitted].
5. Exceptions.

CHAPTER II
OF DEDUCTIONS
6. Deductions.
6A. Deductions for damage.
2

THE SAMPLE ACT, 1999
ACT NO. 1 OF 1999
[1st January, 1999.]

An Act to regulate sample things.

It is hereby enacted as follows:--

1. Short title.-(1) This Act may be called the Sample Act, 1999.
1. Subs. by Act 2 of 2000, s. 2.
(2) It extends to the whole of India.

2. Definitions.—In this Act, unless the context otherwise requires,—
(a) "employer" means a person who employs;
(b) "employee" means a person who is employed.

3. General rule.—Every employer shall pay wages within the prescribed period.

5. Exceptions.—(1) Nothing in section 3 applies to casual workers.
(2) Provided that this exception shall not apply where a written contract exists.
1. Ins. by Act 3 of 2001, s. 4.

6. Deductions.—(1) Deductions may be made for absence from duty.
(2) Deductions may be made for damage to goods entrusted to the employee.
(3) No deduction under this section shall exceed the wages payable.

6A. Deductions for damage.—A separate deduction may be made where loss is proven.
"""


def test_toc_finds_all_entries_including_omitted() -> None:
    toc, _, title = __import__("ingestion.statute_parser", fromlist=["extract_toc"]).extract_toc(
        SAMPLE_ACT
    )
    numbers = [e.number for e in toc]
    assert numbers == ["1", "2", "3", "4", "5", "6", "6A"]
    assert title == "THE SAMPLE ACT, 1999"
    omitted = [e for e in toc if e.omitted]
    assert [e.number for e in omitted] == ["4"]


def test_toc_builds_chapter_and_preliminary_hierarchy() -> None:
    toc, _, _ = __import__("ingestion.statute_parser", fromlist=["extract_toc"]).extract_toc(
        SAMPLE_ACT
    )
    by_number = {e.number: e for e in toc}
    assert by_number["1"].chapter == "PRELIMINARY"
    assert by_number["3"].chapter == "Chapter I: OF GENERAL RULES"
    assert by_number["6"].chapter == "Chapter II: OF DEDUCTIONS"
    assert by_number["6"].section_path == "Chapter II: OF DEDUCTIONS > Section 6"


def test_parse_statute_recovers_every_non_omitted_section() -> None:
    result = parse_statute(SAMPLE_ACT)
    assert result.missing == []
    assert result.is_complete
    assert result.expected_total == 6  # 7 TOC entries minus the 1 omitted
    numbers = [s.number for s in result.sections]
    assert numbers == ["1", "2", "3", "5", "6", "6A"]


def test_parser_ignores_amendment_footnote_noise_for_boundary_detection() -> None:
    """
    The sample text has footnote lines like '1. Subs. by Act 2 of 2000, s. 2.'
    immediately after real section 1's body, and '1. Ins. by Act 3 of 2001,
    s. 4.' after section 5 — both numbered '1', which must NOT be mistaken
    for a second occurrence of section 1, or for section 6 (this is the
    Phase 5 lesson-#1-adjacent failure mode: footnote noise colliding with
    real section numbers). Boundary detection must find the *real* sections
    2 and 6 despite this noise sitting between them.

    Note: this only tests that section BOUNDARIES land correctly. The
    footnote text itself still ends up inside section 5's raw body — that's
    a separate concern the chunker's footnote-stripping pass handles (see
    test_chunker.py), not something statute_parser is responsible for.
    """
    result = parse_statute(SAMPLE_ACT)
    numbers = [s.number for s in result.sections]
    assert numbers == ["1", "2", "3", "5", "6", "6A"]
    section_2 = next(s for s in result.sections if s.number == "2")
    assert section_2.body.startswith("2. Definitions")
    section_6 = next(s for s in result.sections if s.number == "6")
    assert section_6.body.startswith("6. Deductions")


def test_parser_tolerates_period_only_heading_terminator() -> None:
    """Section 1's body heading ends '.-(' (bare hyphen, not an em-dash) —
    the parser must not depend on which terminator style is used."""
    result = parse_statute(SAMPLE_ACT)
    section_1 = next(s for s in result.sections if s.number == "1")
    assert "Sample Act, 1999" in section_1.body


# Regression sample for a real bug found while ingesting the Payment of
# Wages Act in Phase 6: footnotes print at the bottom of a page, ahead of
# the next page's real section heading in linear text-extraction order.
# When a page's footnote count happens to reach the exact number of the
# section the sequential scan is waiting for, sequential-number gating
# alone isn't enough to reject it — five real sections (4, 6, 7, 8, 9) came
# back completely empty because a same-numbered footnote was matched as the
# section itself. Section 4 below reproduces this exactly: footnote "4."
# appears first, textually before the real section 4 heading.
FOOTNOTE_BEFORE_SECTION_ACT = """1

THE FOOTNOTE ACT, 2001
____________
ARRANGEMENT OF SECTIONS
____________
SECTIONS
1. Short title.
2. Definitions.
3. Rule.
4. Real heading.
2

THE FOOTNOTE ACT, 2001
ACT NO. 1 OF 2001
[1st January, 2001.]

An Act to regulate footnote things.

It is hereby enacted as follows:--

1. Short title.—This Act may be called the Footnote Act, 2001.
2. Definitions.—In this Act, "thing" means anything.
3. Rule.—Every person shall comply.
4. The words "except Goa" omitted by Act 9 of 1970, s. 2.
4. Real heading.—This is the actual substantive text of section 4.
"""


def test_footnote_numbered_same_as_awaited_section_is_not_mistaken_for_it() -> None:
    result = parse_statute(FOOTNOTE_BEFORE_SECTION_ACT)
    assert result.missing == []
    assert result.is_complete
    section_4 = next(s for s in result.sections if s.number == "4")
    assert section_4.body.startswith("4. Real heading")
    assert "omitted by Act 9 of 1970" not in section_4.body
