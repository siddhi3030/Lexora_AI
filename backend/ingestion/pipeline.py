"""
Orchestrates one Act's ingestion: fetch (cached) -> parse -> chunk -> hash ->
dedup/version -> write to the real Phase 4 Postgres.

Versioning model:
- doc_id is DETERMINISTIC (derived from the Act's slug), so re-running
  ingestion against unchanged source text targets the same document row —
  no spurious new "versions" from routine re-runs.
- A document's content_hash is sha256 of the full extracted source text.
  If a current document exists with the same content_hash, this run is a
  no-op at the document level (metadata timestamps refresh; no new row).
- If a current document exists with a DIFFERENT content_hash (the source
  actually changed — e.g. an amendment), a NEW document row is created
  with a fresh doc_id, `supersedes` pointing at the prior doc_id, and the
  prior row's `is_current` flips to False. Prior chunks are never deleted.
- Chunk-level dedup is independent and hash-based (content + citation), so
  even within one document version, re-inserting identical chunk content
  is a skip, not a duplicate row.
- Each run's chunk_id set for a document is authoritative for that
  document: any existing chunk row under the same doc_id NOT produced by
  this run is deleted. This matters whenever re-parsing changes chunking
  boundaries (e.g. a section that used to yield one whole-section chunk
  now correctly splits into sub-section chunks) — without this, the old
  boundary's chunk would be orphaned rather than replaced, since it's
  simply absent from the new run's output rather than content-changed
  under the same chunk_id.
"""

from __future__ import annotations

import datetime as dt
import hashlib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import httpx
from pypdf import PdfReader
from sqlalchemy import select
from sqlalchemy.orm import Session

from ingestion.chunker import chunk_section
from ingestion.db_models import Chunk, Document
from ingestion.sources import ActSource
from ingestion.statute_parser import ParseResult, parse_statute

RAW_DIR = Path(__file__).parent / "raw"


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def fetch_pdf_text(source: ActSource, *, use_cache: bool = True) -> str:
    """Downloads (or reuses a cached copy of) the Act's PDF and extracts text."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    cache_path = RAW_DIR / f"{source.slug}.pdf"

    if not (use_cache and cache_path.exists()):
        response = httpx.get(str(source.source_url), timeout=60.0, follow_redirects=True)
        response.raise_for_status()
        cache_path.write_bytes(response.content)

    reader = PdfReader(str(cache_path))
    return "\n".join(page.extract_text() for page in reader.pages)


@dataclass
class IngestOutcome:
    slug: str
    doc_id: str
    is_new_document_version: bool
    chunks_inserted: int
    chunks_skipped_duplicate: int
    chunks_deleted_stale: int
    parse: ParseResult


def _doc_id_for(source: ActSource, content_hash: str, *, version: int) -> str:
    return f"doc_{source.slug}_v{version}"


def ingest_act(
    session: Session,
    source: ActSource,
    *,
    use_cache: bool = True,
    parse_fn: Callable[[str], ParseResult] = parse_statute,
    fetch_fn: Callable[[bool], str] | None = None,
    supersedes_doc_id: str | None = None,
    citation_unit_abbrev: str = "s.",
) -> IngestOutcome:
    """
    parse_fn / fetch_fn: pluggable overrides for a source that isn't a standard whole-Act
    India Code PDF — added for the 2026-07-28 corpus expansion's two "flat rules" sources
    (Consumer Protection (E-Commerce) Rules, 2020; CPC Order XXXVII), which need
    ingestion.rules_parser.parse_rules instead of parse_statute, and a fetch step that does
    more than a plain cached download (OCR for a scanned source, or slicing one Order out of
    a much larger Code). fetch_fn takes `use_cache` exactly like fetch_pdf_text does, so a
    `--no-cache` CLI run forces a genuine re-fetch (re-OCR / re-download) for these sources
    too, not just the standard path — the standard whole-Act path (every other source) is
    completely unaffected, since both parameters default to the original behavior.

    supersedes_doc_id: a manual cross-Act supersession reference, for the Code on Wages,
    2019 vs. the Payment of Wages Act, 1936 (added the same phase). The existing
    auto-computed `supersedes` below only ever links a document to an EARLIER VERSION OF
    ITSELF (same act_short_title, content changed on re-ingestion) — it has no way to express
    "this is a genuinely different Act that supersedes a different one," so this parameter
    fills that gap explicitly. Only used on first ingestion of a brand-new document (a plain
    re-run reuses the already-ingested row, whose supersedes was set correctly the first
    time), and only as a fallback when the same-Act auto-detection doesn't already apply.

    citation_unit_abbrev: "s." for a standard Act's Sections (the default, and every source
    before this phase). Delegated legislation and a Code's Order are cited as "r." (Rule) in
    real Indian legal drafting, not "s." — ingestion/special_sources.py's two Rules-based
    sources pass "r." here so citations read correctly (e.g. "Consumer Protection
    (E-Commerce) Rules, 2020, r. 4", not "..., s. 4").
    """
    text = (
        fetch_fn(use_cache) if fetch_fn is not None else fetch_pdf_text(source, use_cache=use_cache)
    )
    parse = parse_fn(text)
    content_hash = _sha256(text)

    existing_current = session.scalar(
        select(Document).where(
            Document.act_short_title == source.act_short_title,
            Document.is_current.is_(True),
        )
    )

    is_new_version = existing_current is None or existing_current.content_hash != content_hash

    if existing_current is not None and not is_new_version:
        # Unchanged re-run: refresh metadata timestamps, no new document row.
        existing_current.ingested_at = dt.datetime.now(dt.UTC)
        existing_current.parsed_section_count = len(parse.sections)
        existing_current.is_parse_complete = parse.is_complete
        doc = existing_current
    else:
        version = 1
        if existing_current is not None:
            existing_current.is_current = False
            # doc_id encodes a version number for readability; bump past
            # whatever the prior doc_id's suffix was.
            prior_suffix = existing_current.doc_id.rsplit("_v", 1)[-1]
            version = int(prior_suffix) + 1 if prior_suffix.isdigit() else 2

        doc = Document(
            doc_id=_doc_id_for(source, content_hash, version=version),
            act_short_title=source.act_short_title,
            jurisdiction=source.jurisdiction,
            source_type="statute",
            citation=source.citation,
            source_url=source.source_url,
            enactment_date=source.enactment_date,
            effective_date=source.effective_date,
            effective_date_is_simplified=source.effective_date_is_simplified,
            practice_areas=source.practice_areas,
            risk_tags=source.risk_tags,
            expected_section_count=parse.expected_total,
            parsed_section_count=len(parse.sections),
            is_parse_complete=parse.is_complete,
            content_hash=content_hash,
            supersedes=(
                existing_current.doc_id if existing_current is not None else supersedes_doc_id
            ),
            is_current=True,
            ingested_at=dt.datetime.now(dt.UTC),
        )
        session.add(doc)

    inserted = 0
    skipped = 0
    seen_chunk_ids: set[str] = set()

    for section in parse.sections:
        for chunk in chunk_section(section):
            suffix = f"s{chunk.section_number}"
            if chunk.subsection_number:
                suffix += f"-{chunk.subsection_number}"
            chunk_id = f"{doc.doc_id}::{suffix}"
            seen_chunk_ids.add(chunk_id)

            citation = f"{source.act_short_title}, {citation_unit_abbrev} {chunk.section_number}"
            if chunk.subsection_number:
                citation += f"({chunk.subsection_number})"

            chunk_hash = _sha256(chunk.text + "|" + citation)

            existing_chunk = session.get(Chunk, chunk_id)
            if existing_chunk is not None:
                if existing_chunk.content_hash == chunk_hash:
                    skipped += 1
                    continue
                # Same slot, changed content (amendment within an otherwise
                # unchanged document run, or a parser/chunker fix reshaping
                # this chunk's text) — update in place.
                existing_chunk.chunk_text = chunk.text
                existing_chunk.content_hash = chunk_hash
                existing_chunk.section_heading = section.heading
                existing_chunk.section_path = chunk.section_path
                existing_chunk.contains_rule_text = chunk.contains_rule_text
                existing_chunk.contains_deadline = chunk.contains_deadline
                existing_chunk.contains_exceptions = chunk.contains_exceptions
                # The embedding was computed from the OLD chunk_text — leaving
                # it in place would silently serve a stale vector for the new
                # text with no signal anything's wrong (retrieval/embed.py
                # only backfills NULL embeddings, so a changed-but-non-NULL
                # row is invisible to it). Found for real re-ingesting the
                # Delhi Shops and Establishments Act, 1954 after stripping
                # embedded case-law commentary out of its chunk text
                # (ingestion/chunker.py's _strip_editorial_noise) — 27 chunks
                # changed content but only 2 got re-embedded until this fix.
                existing_chunk.embedding = None
                inserted += 1
                continue

            session.add(
                Chunk(
                    chunk_id=chunk_id,
                    doc_id=doc.doc_id,
                    section_number=chunk.section_number,
                    subsection_number=chunk.subsection_number,
                    section_heading=section.heading,
                    section_path=chunk.section_path,
                    chunk_text=chunk.text,
                    citation=citation,
                    source_url=source.source_url,
                    contains_rule_text=chunk.contains_rule_text,
                    contains_deadline=chunk.contains_deadline,
                    contains_exceptions=chunk.contains_exceptions,
                    content_hash=chunk_hash,
                    embedding=None,
                    created_at=dt.datetime.now(dt.UTC),
                )
            )
            inserted += 1

    # Guard: an empty seen_chunk_ids means this run produced zero chunks —
    # almost certainly a parse failure (e.g. a truncated/empty fetch), never
    # a legitimate "this Act now has no sections". Never let that wipe an
    # existing document's real chunks; surface it as an error instead.
    if not seen_chunk_ids:
        raise RuntimeError(
            f"{source.act_short_title}: parse produced zero chunks — refusing to touch "
            f"existing chunks for {doc.doc_id}. This is almost certainly a fetch/parse "
            f"failure, not a real empty document."
        )

    stale = session.scalars(
        select(Chunk).where(Chunk.doc_id == doc.doc_id, Chunk.chunk_id.not_in(seen_chunk_ids))
    ).all()
    for row in stale:
        session.delete(row)

    session.commit()

    return IngestOutcome(
        slug=source.slug,
        doc_id=doc.doc_id,
        is_new_document_version=is_new_version,
        chunks_deleted_stale=len(stale),
        chunks_inserted=inserted,
        chunks_skipped_duplicate=skipped,
        parse=parse,
    )
