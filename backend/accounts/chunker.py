"""
Generic fixed-size-with-overlap chunker for arbitrary user-uploaded
documents — deliberately NOT ingestion/statute_parser.py's section-aware
parser, which anchors on India Code's own ARRANGEMENT OF SECTIONS table
of contents that arbitrary uploads don't have. PDF and plain text only
for v1 — this project's only existing text-extraction capability is
`pypdf`; no OCR exists for scanned/image documents.
"""

from __future__ import annotations

import io

from pypdf import PdfReader

CHUNK_SIZE_CHARS = 1500
CHUNK_OVERLAP_CHARS = 200

ALLOWED_CONTENT_TYPES = {"application/pdf", "text/plain"}


class UnsupportedDocumentTypeError(ValueError):
    pass


def extract_text(content: bytes, content_type: str) -> str:
    if content_type == "application/pdf":
        reader = PdfReader(io.BytesIO(content))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if content_type == "text/plain":
        return content.decode("utf-8", errors="replace")
    raise UnsupportedDocumentTypeError(
        f"{content_type!r} is not supported — only application/pdf and text/plain are accepted."
    )


def chunk_text(
    text: str, *, chunk_size: int = CHUNK_SIZE_CHARS, overlap: int = CHUNK_OVERLAP_CHARS
) -> list[str]:
    stripped = text.strip()
    if not stripped:
        return []
    chunks = []
    start = 0
    while start < len(stripped):
        end = start + chunk_size
        piece = stripped[start:end].strip()
        if piece:
            chunks.append(piece)
        start += chunk_size - overlap
    return chunks
