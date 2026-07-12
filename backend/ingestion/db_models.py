"""
SQLAlchemy models for the ingestion output: documents (one row per Act
version) and chunks (one row per section or sub-section). Matches the
chunk/document annotation schema in
docs/project-context/04_ANSWER_SCHEMA_AND_PROMPTS.md, extended with the
fields the schema's minimal example doesn't show but this phase's exit
criteria explicitly require (per-chunk citation + source_url for
traceability, content hashes for dedup, supersedes for versioning).

Embeddings were unpopulated through Phase 5 (Phase 6 territory) — Phase 6
backfills this column via retrieval/embed.py rather than a schema
migration, since the column already existed as NULL for every row.
"""

from __future__ import annotations

import datetime as dt

from pgvector.sqlalchemy import Vector
from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

# BAAI/bge-small-en-v1.5's native output dimension (Phase 6 model choice —
# see backend/docs/adr/0005-embedding-reranker-models.md). Changed from the
# Phase 5 placeholder of 768; safe because the column was 100% NULL.
EMBEDDING_DIM = 384


class Base(DeclarativeBase):
    pass


class Document(Base):
    __tablename__ = "documents"

    doc_id: Mapped[str] = mapped_column(String, primary_key=True)

    act_short_title: Mapped[str] = mapped_column(String, nullable=False)
    jurisdiction: Mapped[str] = mapped_column(String, nullable=False)
    source_type: Mapped[str] = mapped_column(String, nullable=False, default="statute")
    citation: Mapped[str] = mapped_column(String, nullable=False)
    source_url: Mapped[str] = mapped_column(String, nullable=False)

    enactment_date: Mapped[dt.date] = mapped_column(Date, nullable=False)
    effective_date: Mapped[dt.date] = mapped_column(Date, nullable=False)
    effective_date_is_simplified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    """
    True when effective_date falls back to enactment_date because the real
    per-provision commencement notification date wasn't determined — a
    flagged simplification, never presented as verified (Phase 5 kickoff).
    """

    practice_areas: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    risk_tags: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)

    expected_section_count: Mapped[int] = mapped_column(Integer, nullable=False)
    """Non-omitted section count from the Act's own ARRANGEMENT OF SECTIONS."""
    parsed_section_count: Mapped[int] = mapped_column(Integer, nullable=False)
    is_parse_complete: Mapped[bool] = mapped_column(Boolean, nullable=False)

    content_hash: Mapped[str] = mapped_column(String, nullable=False)
    """sha256 of the full extracted source text — drives versioning."""

    supersedes: Mapped[str | None] = mapped_column(
        String, ForeignKey("documents.doc_id"), nullable=True
    )
    is_current: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    ingested_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    chunks: Mapped[list[Chunk]] = relationship(back_populates="document")


class Chunk(Base):
    __tablename__ = "chunks"

    chunk_id: Mapped[str] = mapped_column(String, primary_key=True)
    doc_id: Mapped[str] = mapped_column(String, ForeignKey("documents.doc_id"), nullable=False)

    section_number: Mapped[str] = mapped_column(String, nullable=False)
    subsection_number: Mapped[str | None] = mapped_column(String, nullable=True)
    section_heading: Mapped[str] = mapped_column(String, nullable=False)
    section_path: Mapped[str] = mapped_column(String, nullable=False)

    chunk_text: Mapped[str] = mapped_column(Text, nullable=False)

    citation: Mapped[str] = mapped_column(String, nullable=False)
    """Chunk-specific citation, e.g. 'Indian Contract Act, 1872, s. 10'."""
    source_url: Mapped[str] = mapped_column(String, nullable=False)
    """Traceable path back to the official source (Phase 5's core requirement)."""

    contains_rule_text: Mapped[bool] = mapped_column(Boolean, nullable=False)
    contains_deadline: Mapped[bool] = mapped_column(Boolean, nullable=False)
    contains_exceptions: Mapped[bool] = mapped_column(Boolean, nullable=False)

    content_hash: Mapped[str] = mapped_column(String, nullable=False)
    """sha256(chunk_text + citation) — drives chunk-level dedup."""

    embedding: Mapped[list[float] | None] = mapped_column(Vector(EMBEDDING_DIM), nullable=True)
    """Unpopulated in Phase 5 — Phase 6 backfills this column."""

    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    document: Mapped[Document] = relationship(back_populates="chunks")
