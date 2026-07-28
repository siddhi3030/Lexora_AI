"""
Text extraction for the ephemeral Document Scan & Risk Flagging feature.

Phase B (2026-07-28) switched the OCR engine from rapidocr-onnxruntime to
Tesseract (pytesseract). RapidOCR's default recognition model
(ch_PP-OCRv4_rec_infer.onnx, tuned for Chinese+English) has no real
Devanagari support — tested for real against actual Hindi text, not
assumed: "मेरा वेतन नहीं मिला।" came back as "T T T2I 50,000  1", pure
garbage except for the Latin-script numerals. Tesseract's `hin`
trained-data language pack is mature, and passing it combined_language
mode (`eng+hin`) natively recognizes mixed-script text within one pass —
exactly what Phase B's "detect script/language per extracted text block
rather than per whole document" requirement needs, with no extra
detection/routing logic in this module at all.

This reverses Phase 1's original reason for choosing RapidOCR (avoiding a
host-vs-Docker system-binary mismatch — Tesseract needs a separately
installed system binary and trained-data files, identical in both
places). That tradeoff is real and is accepted here rather than routed
around, because RapidOCR's lack of Hindi support isn't something this
project can engineer past cheaply (there is no ready-made Devanagari
ONNX model for it without sourcing and converting one from PaddleOCR's
own model zoo — a real, separate undertaking, not a config change).
`apt-get install tesseract-ocr tesseract-ocr-eng tesseract-ocr-hin` in
the Dockerfile handles the container. The developer machine this was
built on has no system package manager at all (no brew/port/conda), so
`tesseract_is_available()` below lets callers/tests detect that and skip
cleanly on the host rather than crash with a cryptic subprocess error —
this feature's OCR path is verified for real against the live Docker
container instead (see this feature's test suite and status report for
what was actually run and where).
"""

from __future__ import annotations

import io
import shutil

import pytesseract
from PIL import Image
from pypdf import PdfReader

_IMAGE_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_SCAN_CONTENT_TYPES = {"application/pdf", *_IMAGE_CONTENT_TYPES}

MAX_OCR_PAGES = 10
"""Bounds worst-case OCR latency for a single request — a phone photo of a
notice is 1 page; this is generous headroom for a short scanned agreement,
not a general-purpose bulk-document scanner."""

_OCR_RENDER_DPI = 200
"""Enough resolution for a typical phone-photographed notice's print size
without spending unnecessary time rasterizing at print-shop quality."""

TESSERACT_LANGUAGES = "eng+hin"
"""Combined-language mode: Tesseract recognizes English and Hindi (Devanagari) text within
the same OCR pass, block by block, rather than forcing a single document-wide language
choice — the common real-world case this feature is built around, since Indian notices
routinely mix both scripts in one document (a Hindi notice with an English letterhead, an
amount written in English numerals inside a Hindi sentence, etc)."""


class NoExtractableTextError(ValueError):
    """Raised when neither direct text extraction nor OCR found any usable text."""


def tesseract_is_available() -> bool:
    """True if the `tesseract` binary is on PATH. False on a dev machine with no system
    package manager to install it — this repo's own case; see this module's docstring.
    Callers/tests use this to skip or fail clearly rather than crash on a missing binary."""
    return shutil.which("tesseract") is not None


def _ocr_image(image: Image.Image) -> str:
    # pytesseract ships no type stubs, so mypy sees image_to_string() as returning Any.
    return str(pytesseract.image_to_string(image, lang=TESSERACT_LANGUAGES))


def _ocr_image_bytes(raw: bytes) -> str:
    image = Image.open(io.BytesIO(raw))
    return _ocr_image(image)


def _extract_pdf_text_directly(raw: bytes) -> str:
    reader = PdfReader(io.BytesIO(raw))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def _ocr_pdf_pages(raw: bytes) -> str:
    """Only reached when direct extraction found nothing — i.e. the PDF has
    no text layer at all, meaning it's a scan/photo embedded as an image."""
    import fitz

    doc = fitz.open(stream=raw, filetype="pdf")
    try:
        zoom = _OCR_RENDER_DPI / 72
        matrix = fitz.Matrix(zoom, zoom)
        pages_text = []
        for page in doc[:MAX_OCR_PAGES]:
            pix = page.get_pixmap(matrix=matrix)
            image = Image.open(io.BytesIO(pix.tobytes("png")))
            pages_text.append(_ocr_image(image))
        return "\n".join(pages_text)
    finally:
        doc.close()


def extract_scan_text(raw: bytes, content_type: str) -> str:
    """
    Raises NoExtractableTextError if nothing usable came out even after
    the OCR fallback — the caller (app/routers/scan.py) turns that into a
    422, mirroring accounts/chunker.py's _extract_document_text_or_422
    precedent for "we received a file but couldn't get text out of it".
    """
    if content_type == "application/pdf":
        text = _extract_pdf_text_directly(raw)
        if not text.strip():
            text = _ocr_pdf_pages(raw)
    elif content_type in _IMAGE_CONTENT_TYPES:
        text = _ocr_image_bytes(raw)
    else:
        raise ValueError(f"{content_type!r} is not a supported scan content type.")

    if not text.strip():
        raise NoExtractableTextError(
            "No text could be extracted from this document, even with OCR — try a clearer "
            "photo, better lighting, or a different file."
        )
    return text
