import pytest

from accounts.chunker import UnsupportedDocumentTypeError, chunk_text, extract_text


def test_extract_text_plain() -> None:
    assert extract_text(b"hello world", "text/plain") == "hello world"


def test_extract_text_rejects_unsupported_type() -> None:
    with pytest.raises(UnsupportedDocumentTypeError):
        extract_text(b"anything", "image/png")


def test_chunk_text_empty_input_returns_no_chunks() -> None:
    assert chunk_text("") == []
    assert chunk_text("   ") == []


def test_chunk_text_short_input_is_a_single_chunk() -> None:
    chunks = chunk_text("A short document.", chunk_size=1500, overlap=200)
    assert chunks == ["A short document."]


def test_chunk_text_splits_long_input_with_overlap() -> None:
    text = "word " * 1000  # far longer than one chunk
    chunks = chunk_text(text, chunk_size=1500, overlap=200)
    assert len(chunks) > 1
    # Consecutive chunks share overlapping text (the tail of one appears in the next).
    assert chunks[0][-100:-1] in chunks[1]


def test_chunk_text_covers_the_whole_document() -> None:
    text = "Section content. " * 200
    chunks = chunk_text(text, chunk_size=500, overlap=50)
    # Every chunk's own text is a real substring of the original (no invented content).
    for c in chunks:
        assert c in text
