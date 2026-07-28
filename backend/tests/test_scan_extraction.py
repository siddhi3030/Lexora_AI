"""
Extraction unit tests for scan/extraction.py, against synthetic
eviction-notice / rental-agreement fixtures — a digital (text-layer) PDF,
a scanned/image-only PDF (no text layer, forcing the OCR fallback), and a
photographed-notice-style image. Real OCR (Tesseract, via pytesseract) and
real PDF rendering (PyMuPDF) run here, not mocks — this is exactly the
kind of "produce real, run code" verification this project's conventions
require for a new extraction path.

The tests that need a real OCR pass skip on this dev machine, which has no
system package manager (no brew/port/conda) to install the `tesseract`
binary — see scan/extraction.py's module docstring. Those paths are
verified for real against the live Docker container instead, which does
have tesseract-ocr/tesseract-ocr-hin installed via the Dockerfile.
"""

from __future__ import annotations

import io

import fitz
import pytest
from PIL import Image, ImageDraw, ImageFont

from scan.extraction import NoExtractableTextError, extract_scan_text, tesseract_is_available

_requires_tesseract = pytest.mark.skipif(
    not tesseract_is_available(),
    reason="tesseract binary not installed on this host — verified against the live Docker "
    "container instead (see scan/extraction.py's docstring)",
)

# A real TrueType font at a legible size, matching how this feature's actual
# manual verification generated test images — PIL's default bitmap font is
# low-resolution enough that OCR misreads individual characters (e.g.
# "0" as "o"), which is a real OCR-quality limitation but not one these
# tests should be sensitive to.
_FONT_PATH = "/System/Library/Fonts/Helvetica.ttc"


def _font() -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.truetype(_FONT_PATH, 26)
    except OSError:
        return ImageFont.load_default()


def _render_text_image(lines: list[str]) -> bytes:
    font = _font()
    img = Image.new("RGB", (1000, 60 * len(lines) + 40), color="white")
    draw = ImageDraw.Draw(img)
    y = 20
    for line in lines:
        draw.text((20, y), line, fill="black", font=font)
        y += 60
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _digital_pdf_bytes(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    raw = doc.tobytes()
    doc.close()
    return raw


def _scanned_pdf_bytes(image_bytes: bytes) -> bytes:
    doc = fitz.open()
    page = doc.new_page(width=1000, height=400)
    page.insert_image(fitz.Rect(0, 0, 1000, 400), stream=image_bytes)
    raw = doc.tobytes()
    doc.close()
    return raw


def test_digital_pdf_extracts_directly_without_ocr() -> None:
    raw = _digital_pdf_bytes(
        "RENTAL AGREEMENT\nLandlord may enter without notice at any time.\n"
        "Deposit: Rs. 30,000. Refund within 60 days of vacating."
    )
    text = extract_scan_text(raw, "application/pdf")
    assert "RENTAL AGREEMENT" in text
    assert "Rs. 30,000" in text


@_requires_tesseract
def test_scanned_image_only_pdf_falls_back_to_ocr() -> None:
    image_bytes = _render_text_image(
        [
            "EVICTION NOTICE",
            "Tenant must vacate within 15 days",
            "or face legal proceedings.",
        ]
    )
    raw = _scanned_pdf_bytes(image_bytes)
    text = extract_scan_text(raw, "application/pdf")
    lowered = text.lower().replace(" ", "")
    assert "evictionnotice" in lowered
    assert "vacate" in lowered


@_requires_tesseract
def test_photographed_notice_image_is_ocrd_directly() -> None:
    raw = _render_text_image(
        [
            "NOTICE TO VACATE",
            "Security deposit of Rs. 50,000 will be forfeited",
            "if rent is not paid by 01/09/2026.",
        ]
    )
    text = extract_scan_text(raw, "image/png")
    lowered = text.lower().replace(" ", "")
    # Word-level content, not exact-digit matching: real OCR can misread an
    # individual character (e.g. a "0" as "o") even with a clean TrueType
    # render — a real, expected imperfection (this codebase already
    # documents an analogous PDF-extraction artifact as backlog L14), not
    # something scan/extraction.py's own logic should be judged against.
    assert "vacate" in lowered
    assert "forfeited" in lowered
    assert "securitydeposit" in lowered


@_requires_tesseract
def test_blank_image_raises_no_extractable_text_error() -> None:
    blank = Image.new("RGB", (200, 200), color="white")
    buf = io.BytesIO()
    blank.save(buf, format="PNG")
    with pytest.raises(NoExtractableTextError):
        extract_scan_text(buf.getvalue(), "image/png")


def test_unsupported_content_type_raises_value_error() -> None:
    with pytest.raises(ValueError):
        extract_scan_text(b"whatever", "application/msword")
