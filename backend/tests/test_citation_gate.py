from generation.citation_gate import all_verified, verify_quotes
from generation.model_content import ModelQuote

REAL_CHUNK_TEXT = (
    "10. What agreements are contracts.—All agreements are contracts if they are made by "
    "the free consent of parties competent to contract, for a lawful consideration and "
    "with a lawful object, and are not hereby expressly declared to be void."
)
SOURCES = {"src_1": REAL_CHUNK_TEXT}


def test_genuine_verbatim_quote_is_verified() -> None:
    quote = ModelQuote(
        source_id="src_1", quoted_passage="free consent of parties competent to contract"
    )
    results = verify_quotes([quote], SOURCES, query="test")
    assert results[0].verified is True
    assert all_verified(results) is True


def test_fabricated_quote_is_rejected() -> None:
    quote = ModelQuote(
        source_id="src_1",
        quoted_passage="All contracts are void unless registered with the Supreme Court",
    )
    results = verify_quotes([quote], SOURCES, query="test")
    assert results[0].verified is False
    assert results[0].failure_reason == "not_a_substring_of_retrieved_text"
    assert all_verified(results) is False


def test_unknown_source_id_is_rejected() -> None:
    quote = ModelQuote(source_id="src_does_not_exist", quoted_passage="anything")
    results = verify_quotes([quote], SOURCES, query="test")
    assert results[0].verified is False
    assert results[0].failure_reason == "unknown_source_id"


def test_quote_verification_tolerates_whitespace_and_smart_quote_drift() -> None:
    """Real chunk text sometimes has extraction-artifact double-spaces; the model may
    also normalize curly quotes to straight ones. Neither should fail a genuine match."""
    source_text = "The term “employer” means  a person who employs."
    quote = ModelQuote(
        source_id="src_1", quoted_passage='The term "employer" means a person who employs.'
    )
    results = verify_quotes([quote], {"src_1": source_text}, query="test")
    assert results[0].verified is True


def test_empty_quote_list_is_not_verified() -> None:
    """No quotes at all must not count as a passing (vacuously-true) result."""
    assert all_verified([]) is False


def test_quote_tolerates_amendment_bracket_markers_stripped_by_the_model() -> None:
    """Real failure found running Phase 9's live end-to-end verification: a real chunk
    reads '...any railway, factory or 1[industrial or other establishment] upon...'
    (the '1[...]' marks text inserted by amendment footnote 1, per
    ingestion/chunker.py's docstring and backlog L2) — Groq consistently quoted the
    words without the marker, a faithful quote of the real text that the gate was
    wrongly rejecting as unverifiable."""
    source_text = (
        "The wages of every person employed upon or in any railway, factory or "
        "1[industrial or other establishment] upon or in which less than one thousand "
        "persons are employed, shall be paid before expiry of the seventh day"
    )
    quote = ModelQuote(
        source_id="src_1",
        quoted_passage=(
            "any railway, factory or industrial or other establishment upon or in which"
        ),
    )
    results = verify_quotes([quote], {"src_1": source_text}, query="test")
    assert results[0].verified is True
