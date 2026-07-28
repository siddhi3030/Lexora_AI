"""
Registry of every ingested source, mapped to launch practice areas per
docs/project-context/01_PROJECT_BRIEF.md. India Code (indiacode.nic.in)
is the official source per docs/project-context/03_INDIA_SOURCE_MAP.md's
source hierarchy tier 1 for every entry except the Delhi Shops and
Establishments Act (a state Act, also indexed by India Code, so no
different tier) and the Consumer Protection (E-Commerce) Rules, 2020
(a .nic.in government mirror, used because the issuing ministry's own
site couldn't be reached from this environment — see
ingestion/special_sources.py's own docstring for the full provenance).
Every source here was added to docs/project-context/03_INDIA_SOURCE_MAP.md
first, per this project's "only ingest from the vetted source map"
control.

Landlord-tenant is deliberately absent: it's state-law territory with no
central Act, flagged as a known gap per Phase 5's kickoff rather than
solved here. eCourts/judgment ingestion is also out of scope (ToS review
not yet done).
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable
from dataclasses import dataclass, field

from ingestion import special_sources
from ingestion.statute_parser import ParseResult, parse_statute


@dataclass(frozen=True)
class ActSource:
    slug: str
    act_short_title: str
    citation: str
    source_url: str
    jurisdiction: str
    """"IN" for every central source. A state source uses the exact state name string
    generation/state.py's detect_state() returns (e.g. "Delhi") — retrieval's state filter
    (retrieval/pipeline.py::hybrid_search) matches on this exact value."""
    practice_areas: list[str]
    risk_tags: list[str]
    enactment_date: dt.date
    effective_date: dt.date
    effective_date_is_simplified: bool
    effective_date_note: str
    parse_fn: Callable[[str], ParseResult] = parse_statute
    """Defaults to the standard whole-Act "ARRANGEMENT OF SECTIONS" parser. Overridden for
    the two flat-Rules sources (ingestion/special_sources.py)."""
    fetch_fn: Callable[[bool], str] | None = field(default=None, repr=False)
    """None (the default) means the standard cached-PDF-download path
    (ingestion/pipeline.py::fetch_pdf_text). Overridden for the two sources that need OCR or
    a fixed sub-document extraction (ingestion/special_sources.py)."""
    supersedes_doc_id: str | None = None
    """A manual cross-Act supersession reference — see ingest_act()'s own docstring. Only the
    Code on Wages, 2019 uses this, pointing at the Payment of Wages Act, 1936's doc_id."""
    citation_unit_abbrev: str = "s."
    """"s." for a standard Act's Sections. The two Rules-based sources use "r." instead —
    see ingest_act()'s own docstring for why this distinction matters for citation accuracy."""


ACT_SOURCES: list[ActSource] = [
    ActSource(
        slug="indian_contract_act_1872",
        act_short_title="The Indian Contract Act, 1872",
        citation="The Indian Contract Act, 1872 (Act No. 9 of 1872)",
        source_url="https://www.indiacode.nic.in/bitstream/123456789/2187/2/A187209.pdf",
        jurisdiction="IN",
        practice_areas=["contract_explanation"],
        risk_tags=["consumer_harm_if_wrong"],
        enactment_date=dt.date(1872, 4, 25),
        effective_date=dt.date(1872, 9, 1),
        effective_date_is_simplified=False,
        effective_date_note=(
            "Section 1 of the Act itself states commencement 'on the first day of "
            "September, 1872' — confirmed directly from the ingested text, not a "
            "simplification. Individual amending Acts since (e.g. the 1930/1932 "
            "carve-outs into the Sale of Goods Act and the Partnership Act) have "
            "their own separate commencement dates not tracked per-section here."
        ),
    ),
    ActSource(
        slug="payment_of_wages_act_1936",
        act_short_title="The Payment of Wages Act, 1936",
        citation="The Payment of Wages Act, 1936 (Act No. 4 of 1936)",
        source_url="https://www.indiacode.nic.in/bitstream/123456789/8324/1/payment_of_wages_act_1936.pdf",
        jurisdiction="IN",
        practice_areas=["employment_basics"],
        risk_tags=["consumer_harm_if_wrong", "deadline_sensitive"],
        enactment_date=dt.date(1936, 4, 23),
        effective_date=dt.date(1936, 4, 23),
        effective_date_is_simplified=True,
        effective_date_note=(
            "Section 1(3): commencement is by future Central Government notification "
            "in the Official Gazette, not a fixed date in the Act's own text. The "
            "actual historical notification date was not confirmed from the ingested "
            "PDF itself, so effective_date falls back to enactment_date per the Phase "
            "5 simplification rule — flagged, not presented as verified."
        ),
    ),
    ActSource(
        slug="consumer_protection_act_2019",
        act_short_title="The Consumer Protection Act, 2019",
        citation="The Consumer Protection Act, 2019 (Act No. 35 of 2019)",
        source_url="https://www.indiacode.nic.in/bitstream/123456789/16939/1/a2019-35.pdf",
        jurisdiction="IN",
        practice_areas=["consumer_protection"],
        risk_tags=["consumer_harm_if_wrong"],
        enactment_date=dt.date(2019, 8, 9),
        effective_date=dt.date(2019, 8, 9),
        effective_date_is_simplified=True,
        effective_date_note=(
            "Section 1(3): commencement is by future notification, and different "
            "provisions were in fact notified on different dates in practice (most "
            "substantive provisions 20 July 2020; Central Consumer Protection "
            "Authority provisions 24 July 2020, per public record) — real per-section "
            "commencement variation the kickoff specifically warned about. Not "
            "confirmed from the ingested PDF's own text, so effective_date falls back "
            "to enactment_date, flagged as a simplification rather than verified."
        ),
    ),
    # --- 2026-07-28 corpus expansion: 5 sources, one per in-scope practice area ---
    ActSource(
        slug="sale_of_goods_act_1930",
        act_short_title="The Sale of Goods Act, 1930",
        citation="The Sale of Goods Act, 1930 (Act No. 3 of 1930)",
        source_url="https://www.indiacode.nic.in/bitstream/123456789/2390/1/193003.pdf",
        jurisdiction="IN",
        practice_areas=["contract_explanation", "consumer_protection"],
        risk_tags=["consumer_harm_if_wrong"],
        enactment_date=dt.date(1930, 3, 15),
        effective_date=dt.date(1930, 7, 1),
        effective_date_is_simplified=False,
        effective_date_note=(
            "Section 1(3) of the Act itself states commencement 'on the 1st day of July, "
            "1930' — confirmed directly from the ingested text, not a simplification. "
            "This Act's own PDF has a genuine typo in its printed TOC heading "
            "('ARRANGMENT OF SECTIONS', missing the 'E') — statute_parser.py's TOC header "
            "regex was widened to tolerate it, found ingesting this Act for real."
        ),
    ),
    ActSource(
        slug="consumer_protection_ecommerce_rules_2020",
        act_short_title="Consumer Protection (E-Commerce) Rules, 2020",
        citation="Consumer Protection (E-Commerce) Rules, 2020 (G.S.R. 462(E), dated 23 July 2020)",
        source_url=special_sources.ECOMMERCE_RULES_SOURCE_URL,
        jurisdiction="IN",
        practice_areas=["consumer_protection"],
        risk_tags=["consumer_harm_if_wrong"],
        enactment_date=dt.date(2020, 7, 23),
        effective_date=dt.date(2020, 7, 23),
        effective_date_is_simplified=False,
        effective_date_note=(
            "Rule 1(2) of the Rules themselves: 'They shall come into force on the date of "
            "their publication in the Official Gazette' — confirmed directly from the "
            "ingested (OCR'd) text, cross-checked against the real G.S.R. 462(E) notification "
            "date (23 July 2020), not a simplification. Source-quality note (not a date "
            "issue): the only locatable copy of this delegated legislation is a scanned "
            "PDF (no text layer) hosted by a .nic.in government mirror, not born-digital "
            "text like every other ingested source — see "
            "ingestion/special_sources.py's module docstring for the full provenance and "
            "docs/project-context/11_KNOWN_LIMITATIONS_BACKLOG.md for the OCR-quality caveat "
            "this implies."
        ),
        parse_fn=special_sources.parse_ecommerce_rules,
        fetch_fn=special_sources.fetch_ecommerce_rules_text,
        citation_unit_abbrev="r.",
    ),
    ActSource(
        slug="provincial_small_cause_courts_act_1887",
        act_short_title="The Provincial Small Cause Courts Act, 1887",
        citation="The Provincial Small Cause Courts Act, 1887 (Act No. 9 of 1887)",
        source_url="https://www.indiacode.nic.in/bitstream/123456789/2312/4/A1887-9.pdf",
        jurisdiction="IN",
        practice_areas=["small_claims_procedure"],
        risk_tags=["consumer_harm_if_wrong", "deadline_sensitive"],
        enactment_date=dt.date(1887, 2, 24),
        effective_date=dt.date(1887, 7, 1),
        effective_date_is_simplified=False,
        effective_date_note=(
            "Section 1(3) of the Act itself states commencement 'on the first day of July, "
            "1887' — confirmed directly from the ingested text, not a simplification."
        ),
    ),
    ActSource(
        slug="cpc_1908_order_37",
        act_short_title="The Code of Civil Procedure, 1908 (Order XXXVII — Summary Procedure)",
        citation="Code of Civil Procedure, 1908, Order XXXVII (Act No. 5 of 1908)",
        source_url=special_sources.CPC_SOURCE_URL,
        jurisdiction="IN",
        practice_areas=["small_claims_procedure"],
        risk_tags=["consumer_harm_if_wrong", "deadline_sensitive"],
        enactment_date=dt.date(1908, 3, 21),
        effective_date=dt.date(1908, 3, 21),
        effective_date_is_simplified=True,
        effective_date_note=(
            "The Code of Civil Procedure, 1908 as a whole came into force on 1 January 1909 "
            "(Section 1(2), confirmed from the ingested text) — but Order XXXVII's own rule "
            "1 was substituted, and rules 2 and 3 substituted, by Act 104 of 1976 (w.e.f. "
            "1-2-1977, per the ingested text's own footnotes), so the CURRENT rule text "
            "ingested here reflects the 1977 amendment, not the Code's original 1908/1909 "
            "form. effective_date is flagged simplified rather than trying to assign a "
            "single accurate date to a document whose ingested provisions have two "
            "different real commencement dates. This is only Order XXXVII (Summary "
            "Procedure), 7 rules, deliberately extracted out of the ~300-page full Code — "
            "see ingestion/special_sources.py for exactly how and why."
        ),
        parse_fn=special_sources.parse_cpc_order_37,
        fetch_fn=special_sources.fetch_cpc_order_37_text,
        citation_unit_abbrev="r.",
    ),
    ActSource(
        slug="code_on_wages_2019",
        act_short_title="The Code on Wages, 2019",
        citation="The Code on Wages, 2019 (Act No. 29 of 2019)",
        source_url="https://www.indiacode.nic.in/bitstream/123456789/15793/1/aA2019-29.pdf",
        jurisdiction="IN",
        practice_areas=["employment_basics"],
        risk_tags=["consumer_harm_if_wrong", "deadline_sensitive"],
        enactment_date=dt.date(2019, 8, 8),
        effective_date=dt.date(2025, 11, 21),
        effective_date_is_simplified=True,
        effective_date_note=(
            "Section 1(3): commencement is by future Central Government notification, "
            "'and different dates may be appointed for different provisions' (confirmed "
            "from the ingested text) — the Code was centrally notified 21 November 2025, "
            "but as of mid-2026 state-level rules finalizing its operational detail remain "
            "unevenly adopted across states. effective_date uses the confirmed central "
            "notification date rather than the 2019 enactment date, but is still flagged "
            "simplified: it does not mean the Code is uniformly in force and operative "
            "nationwide yet. THIS CODE SUPERSEDES THE PAYMENT OF WAGES ACT, 1936 IN PART "
            "(see supersedes_doc_id below) — both remain ingested and retrievable, since "
            "the Payment of Wages Act is still the operative law in states that have not "
            "finalized their own Code on Wages rules; the generation system prompt's "
            "existing 'if sources conflict, say so explicitly' instruction is relied on to "
            "surface this to the user rather than picking one source silently (see "
            "docs/project-context/11_KNOWN_LIMITATIONS_BACKLOG.md for the tracked rollout "
            "status, which will keep changing through 2026 and needs periodic "
            "re-verification, not a one-time note)."
        ),
        supersedes_doc_id="doc_payment_of_wages_act_1936_v1",
    ),
    ActSource(
        slug="delhi_shops_and_establishments_act_1954",
        act_short_title="The Delhi Shops and Establishments Act, 1954",
        citation="The Delhi Shops and Establishments Act, 1954 (Act No. 7 of 1954)",
        source_url="https://www.indiacode.nic.in/bitstream/123456789/13587/1/delhishopsnestablishmentsact.pdf",
        jurisdiction="Delhi",
        practice_areas=["employment_basics"],
        risk_tags=["consumer_harm_if_wrong", "deadline_sensitive"],
        enactment_date=dt.date(1954, 6, 19),
        effective_date=dt.date(1954, 6, 19),
        effective_date_is_simplified=True,
        effective_date_note=(
            "Section 1(3): commencement is by future notification ('such date as "
            "Government may, by notification in the Official Gazette, appoint'), not a "
            "fixed date in the Act's own text. The actual historical notification date "
            "was not confirmed from the ingested PDF itself, so effective_date falls back "
            "to enactment_date, flagged as a simplification rather than verified — same "
            "pattern as the Payment of Wages Act, 1936's own entry above. This is this "
            "project's first STATE-level source (jurisdiction='Delhi', not 'IN') — "
            "retrieval/pipeline.py::hybrid_search's state filter (added the same phase) "
            "ensures it's only ever retrieved for a query whose confirmed state is Delhi, "
            "never surfaced for another state's query the way a central Act correctly is."
        ),
    ),
]
