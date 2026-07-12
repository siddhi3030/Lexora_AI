from ingestion.chunker import chunk_section
from ingestion.statute_parser import Section

SECTION_WITH_FOOTNOTE_NOISE = Section(
    number="5",
    heading="Exceptions.",
    section_path="Chapter I: OF GENERAL RULES > Section 5",
    body=(
        "5. Exceptions.—(1) Nothing in section 3 applies to casual workers.\n"
        "(2) Provided that this exception shall not apply where a written "
        "contract exists.\n"
        "1. Ins. by Act 3 of 2001, s. 4.\n"
        "(3) This section does not apply within 30 days of employment start."
    ),
)

SIMPLE_SECTION = Section(
    number="1",
    heading="Short title.",
    section_path="PRELIMINARY > Section 1",
    body="1. Short title.-(1) This Act may be called the Sample Act, 1999.",
)


def test_footnote_line_is_stripped_from_chunk_text() -> None:
    chunks = chunk_section(SECTION_WITH_FOOTNOTE_NOISE)
    for chunk in chunks:
        assert "Ins. by Act 3 of 2001" not in chunk.text


def test_subsection_splitting_on_clean_sequential_markers() -> None:
    chunks = chunk_section(SECTION_WITH_FOOTNOTE_NOISE)
    assert [c.subsection_number for c in chunks] == ["1", "2", "3"]
    assert all(c.section_number == "5" for c in chunks)
    # each sub-section chunk carries the section's chapeau/preamble text
    for c in chunks:
        assert "Exceptions" in c.text


def test_no_subsection_structure_falls_back_to_whole_section_chunk() -> None:
    chunks = chunk_section(SIMPLE_SECTION)
    assert len(chunks) == 1
    assert chunks[0].subsection_number is None
    assert chunks[0].section_path == "PRELIMINARY > Section 1"


def test_deadline_and_exception_labels() -> None:
    chunks = chunk_section(SECTION_WITH_FOOTNOTE_NOISE)
    by_sub = {c.subsection_number: c for c in chunks}
    assert by_sub["2"].contains_exceptions is True
    assert by_sub["3"].contains_deadline is True
