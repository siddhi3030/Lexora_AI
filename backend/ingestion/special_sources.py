"""
Fetch/parse helpers for the two 2026-07-28 corpus-expansion sources that
don't fit ingestion/pipeline.py's standard "download a whole-Act PDF,
parse_statute() its ARRANGEMENT OF SECTIONS" path:

1. Consumer Protection (E-Commerce) Rules, 2020 — the only locatable copy
   (a genuine, verified .nic.in government mirror; see
   docs/project-context/03_INDIA_SOURCE_MAP.md's entry for the exact
   provenance and why the issuing ministry's own site couldn't be reached
   directly) is a scanned PDF with no text layer at all, not born-digital
   text like every other ingested source. Needs OCR (Tesseract, the same
   engine scan/extraction.py already uses for Document Scan), not a plain
   pypdf extraction.

2. Code of Civil Procedure, 1908, Order XXXVII (Summary Procedure) — a
   deliberately narrow extract of just this one Order's 7 rules from the
   much larger (~300 page) CPC document, not the whole Code. The CPC's
   First Schedule (where every Order/Rule lives) has its own structure
   entirely unlike the main Act body's numbered Sections, so this is
   sliced out as a fixed text region rather than run through
   statute_parser's section-anchoring machinery at all.

Both use ingestion.rules_parser.parse_rules with a directly-supplied
(number, heading) list — verified once against the real fetched text,
not auto-derived from a table of contents neither source has in a form
this parser could reliably scan (the E-Commerce Rules' own CONTENTS page
OCRs badly, being dot-leader table formatting; the CPC extract has no
TOC of its own once sliced out of the surrounding Code).
"""

from __future__ import annotations

import io
from pathlib import Path

import fitz
import httpx
import pytesseract
from PIL import Image
from pypdf import PdfReader

from ingestion.rules_parser import ParseResult, parse_rules

RAW_DIR = Path(__file__).parent / "raw"

ECOMMERCE_RULES_SOURCE_URL = (
    "https://thc.nic.in/Central%20Governmental%20Rules/"
    "Consumer%20Protection%20(E-Commerce)%20Rules,%202020.pdf"
)
"""
A Telangana High Court (.nic.in)-hosted scanned copy of the real Gazette notification
(G.S.R. 462(E), dated 23 July 2020) — used because the issuing ministry's own site
(consumeraffairs.nic.in) could not be reached from this environment (TCP connection timeout,
not a content issue) and India Code's own subordinate-legislation search interface couldn't
be resolved to a direct, stable bitstream URL for this specific Rules document within a
reasonable effort. Confirmed for real (not assumed) to be the genuine text by OCR'ing it and
reading the result: it opens "In exercise of the powers conferred by sub-clause (zg) of
sub-section (1) of Section 101 of the Consumer Protection Act, 2019 (35 of 2019)..." and its
own footnote cites "Noti. No. G.S.R. 462(E), dated July 23, 2020" verbatim.
"""

_ECOMMERCE_RULE_ENTRIES: list[tuple[str, str]] = [
    ("1", "Short title and commencement"),
    ("2", "Scope and Applicability"),
    ("3", "Definitions"),
    ("4", "Duties of e-commerce entities"),
    ("5", "Liabilities of marketplace e-commerce entities"),
    ("6", "Duties of sellers on marketplace"),
    ("7", "Duties and liabilities of inventory e-commerce entities"),
    ("8", "Contravention of rules"),
]
"""Verified against the real OCR'd text's own CONTENTS page and body headings."""

CPC_SOURCE_URL = (
    "https://www.indiacode.nic.in/bitstream/123456789/13813/1/the_code_of_civil_procedure,_1908.pdf"
)

_CPC_ORDER_37_ENTRIES: list[tuple[str, str]] = [
    ("1", "Courts and classes of suits to which the Order is to apply"),
    ("2", "Institution of summary suits"),
    ("3", "Procedure for the appearance of defendant"),
    ("4", "Power to set aside decree"),
    ("5", "Power to order bill, etc., to be deposited with officer of Court"),
    ("6", "Recovery of cost of noting non-acceptance of dishonoured bill or note"),
    ("7", "Procedure in suits"),
]
"""Verified against the real CPC PDF's own First Schedule ARRANGEMENT-style rule listing
and cross-checked against Order XXXVII's actual rule bodies in the same document."""


def _ocr_pdf_bytes(raw: bytes) -> str:
    doc = fitz.open(stream=raw, filetype="pdf")
    try:
        zoom = 300 / 72
        matrix = fitz.Matrix(zoom, zoom)
        pages_text = []
        for page in doc:
            pix = page.get_pixmap(matrix=matrix)
            image = Image.open(io.BytesIO(pix.tobytes("png")))
            pages_text.append(str(pytesseract.image_to_string(image, lang="eng")))
        return "\n".join(pages_text)
    finally:
        doc.close()


def fetch_ecommerce_rules_text(use_cache: bool = True) -> str:
    """
    OCRs ECOMMERCE_RULES_SOURCE_URL and caches the result as plain text (not just the source
    PDF) — unlike every other source, re-running this without a system `tesseract` binary
    installed (true of this dev machine's own host; see scan/extraction.py's docstring) would
    otherwise fail outright. Delete the cached .txt file to force a genuine re-OCR.
    """
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    text_cache = RAW_DIR / "consumer_protection_ecommerce_rules_2020_ocr.txt"
    if use_cache and text_cache.exists():
        return text_cache.read_text(encoding="utf-8")

    pdf_cache = RAW_DIR / "consumer_protection_ecommerce_rules_2020_source.pdf"
    if not (use_cache and pdf_cache.exists()):
        response = httpx.get(ECOMMERCE_RULES_SOURCE_URL, timeout=60.0, follow_redirects=True)
        response.raise_for_status()
        pdf_cache.write_bytes(response.content)

    text = _ocr_pdf_bytes(pdf_cache.read_bytes())
    text_cache.write_text(text, encoding="utf-8")
    return text


def parse_ecommerce_rules(full_text: str) -> ParseResult:
    return parse_rules(
        full_text,
        _ECOMMERCE_RULE_ENTRIES,
        title="Consumer Protection (E-Commerce) Rules, 2020",
        root_label="Consumer Protection (E-Commerce) Rules, 2020",
    )


def fetch_cpc_order_37_text(use_cache: bool = True) -> str:
    """
    Downloads (or reuses a cached copy of) the full Code of Civil Procedure, 1908 PDF and
    slices out just the Order XXXVII (Summary Procedure) segment of the First Schedule — the
    only part of this ~300-page Code this source is scoped to. The cached .txt holds only the
    sliced segment, not the whole Code's text, so re-parsing doesn't need the full document
    re-extracted every time.
    """
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    text_cache = RAW_DIR / "cpc_1908_order_37_extract.txt"
    if use_cache and text_cache.exists():
        return text_cache.read_text(encoding="utf-8")

    pdf_cache = RAW_DIR / "cpc_1908_source.pdf"
    if not (use_cache and pdf_cache.exists()):
        response = httpx.get(CPC_SOURCE_URL, timeout=60.0, follow_redirects=True)
        response.raise_for_status()
        pdf_cache.write_bytes(response.content)

    reader = PdfReader(str(pdf_cache))
    full_text = "\n".join(page.extract_text() or "" for page in reader.pages)

    # The First Schedule's own short "ARRANGEMENT OF ORDERS"-style rule-title listing for
    # Order XXXVII appears once (a bare title list, no full rule bodies), followed later by
    # the real full-body appearance — searching for the two-line "ORDER XXXVII \n SUMMARY
    # PROCEDURE" heading (rather than "ORDER XXXVII" alone) skips straight past the listing
    # to the real body, confirmed against the actual fetched text.
    start = full_text.find("ORDER XXXVII \nSUMMARY PROCEDURE")
    if start < 0:
        raise ValueError(
            "Could not locate 'ORDER XXXVII SUMMARY PROCEDURE' in the fetched CPC text — "
            "the source PDF's layout may have changed."
        )
    end = full_text.find("ORDER XXXVIII", start)
    if end < 0:
        raise ValueError("Could not locate the end of Order XXXVII (ORDER XXXVIII not found).")

    segment = full_text[start:end]
    text_cache.write_text(segment, encoding="utf-8")
    return segment


def parse_cpc_order_37(full_text: str) -> ParseResult:
    return parse_rules(
        full_text,
        _CPC_ORDER_37_ENTRIES,
        title="The Code of Civil Procedure, 1908 — Order XXXVII (Summary Procedure)",
        root_label="Code of Civil Procedure, 1908, First Schedule, Order XXXVII "
        "(Summary Procedure)",
    )
