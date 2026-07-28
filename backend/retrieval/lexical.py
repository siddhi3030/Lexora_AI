"""
Lexical retrieval: two independent paths, both real Postgres queries.

1. Full-text search (`full_text_search`) — standard `tsvector`/`tsquery`
   over chunk_text. Good for ordinary keyword/phrase matching, weak for
   citation-code-style queries: stemming and tokenization don't reliably
   preserve "Section 15(3)"-shaped tokens as a precise unit (the "(3)"
   grouping is lost, "§" is dropped, and a bare number like "15" ranks
   against every chunk that happens to contain the digit 15 anywhere,
   not specifically section 15).

2. Citation lookup (`citation_lookup`) — a regex extracts a section
   number (and optional sub-section) directly from the query text and
   does an exact `WHERE section_number = ...` match against the real
   `section_number`/`subsection_number` columns Phase 5 already
   populated. This is the fix the kickoff asked for: don't rely on
   full-text search alone for citation-shaped queries. When the query
   also names an Act ("...of the Contract Act"), that's used to
   disambiguate — all three ingested Acts have their own "section 2".
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ingestion.db_models import Chunk, Document

# "section 15", "s. 15", "s 15", "§ 15", each optionally followed by a
# sub-section like "(3)". Deliberately permissive on the word/symbol used
# before the number, strict on requiring a number to follow.
_CITATION_PATTERN = re.compile(
    r"(?:§|section|sec\.?|s\.?)\s*(\d+[A-Za-z]?)(?:\s*\(\s*(\d+)\s*\))?",
    re.IGNORECASE,
)

# Maps a few recognizable act-name fragments a user might type to the exact
# act_short_title stored in `documents` (see ingestion/sources.py).
_ACT_ALIASES: dict[str, str] = {
    "contract act": "The Indian Contract Act, 1872",
    "indian contract act": "The Indian Contract Act, 1872",
    "wages act": "The Payment of Wages Act, 1936",
    "payment of wages act": "The Payment of Wages Act, 1936",
    "consumer protection act": "The Consumer Protection Act, 2019",
    "consumer act": "The Consumer Protection Act, 2019",
}


@dataclass
class LexicalHit:
    chunk_id: str
    score: float
    """Not comparable across paths: ts_rank for full-text vs. a fixed 1.0 for citation matches."""
    chunk: Chunk
    matched_via: str
    """"full_text" or "citation"."""


def detect_act_hint(query: str) -> str | None:
    q = query.lower()
    for alias, act_title in _ACT_ALIASES.items():
        if alias in q:
            return act_title
    return None


def citation_lookup(
    session: Session, query: str, *, k: int = 5, state: str | None = None
) -> list[LexicalHit]:
    """state: see retrieval/dense.py::dense_search's docstring — same jurisdiction-filter
    semantics, applied here too since an exact section-number match could otherwise collide
    across a central Act and an out-of-state Act sharing the same section numeral."""
    m = _CITATION_PATTERN.search(query)
    if not m:
        return []
    section_number, subsection_number = m.group(1).upper(), m.group(2)

    act_hint = detect_act_hint(query)
    stmt = select(Chunk).where(func.upper(Chunk.section_number) == section_number)
    if subsection_number:
        stmt = stmt.where(Chunk.subsection_number == subsection_number)
    else:
        # No sub-section named in the query: prefer whole-section chunks
        # first (subsection_number IS NULL), fall back to sub-chunks only
        # if the section has no single whole-section row.
        stmt = stmt.order_by(Chunk.subsection_number.is_not(None))

    if act_hint or state is not None:
        stmt = stmt.join(Document, Chunk.doc_id == Document.doc_id)
        if act_hint:
            stmt = stmt.where(func.lower(Document.act_short_title) == act_hint.lower())
        if state is not None:
            stmt = stmt.where(or_(Document.jurisdiction == "IN", Document.jurisdiction == state))

    rows = session.scalars(stmt.limit(k)).all()
    return [
        LexicalHit(chunk_id=c.chunk_id, score=1.0, chunk=c, matched_via="citation") for c in rows
    ]


def full_text_search(
    session: Session, query: str, *, k: int = 10, state: str | None = None
) -> list[LexicalHit]:
    """state: see retrieval/dense.py::dense_search's docstring."""
    tsquery = func.websearch_to_tsquery("english", query)
    tsvector = func.to_tsvector("english", Chunk.chunk_text)
    rank = func.ts_rank(tsvector, tsquery)

    stmt = select(Chunk, rank.label("rank")).where(tsvector.op("@@")(tsquery))
    if state is not None:
        stmt = stmt.join(Document, Chunk.doc_id == Document.doc_id).where(
            or_(Document.jurisdiction == "IN", Document.jurisdiction == state)
        )
    stmt = stmt.order_by(rank.desc()).limit(k)

    rows = session.execute(stmt).all()
    return [
        LexicalHit(chunk_id=chunk.chunk_id, score=float(r), chunk=chunk, matched_via="full_text")
        for chunk, r in rows
    ]


def lexical_search(
    session: Session, query: str, *, k: int = 10, state: str | None = None
) -> list[LexicalHit]:
    """Citation-exact hits first (deduplicated), then full-text hits filling the remainder."""
    citation_hits = citation_lookup(session, query, k=k, state=state)
    seen = {h.chunk_id for h in citation_hits}

    remaining = max(0, k - len(citation_hits))
    text_hits = [
        h for h in full_text_search(session, query, k=k, state=state) if h.chunk_id not in seen
    ][:remaining]

    return citation_hits + text_hits
