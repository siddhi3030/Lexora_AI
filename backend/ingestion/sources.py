"""
Registry of the three central Acts in this phase's scope, mapped to launch
practice areas per docs/project-context/01_PROJECT_BRIEF.md. India Code
(indiacode.nic.in) is the official source per
docs/project-context/03_INDIA_SOURCE_MAP.md's source hierarchy tier 1.

Landlord-tenant is deliberately absent: it's state-law territory with no
central Act, flagged as a known gap per this phase's kickoff rather than
solved here. eCourts/judgment ingestion is also out of scope (ToS review
not yet done).
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass


@dataclass(frozen=True)
class ActSource:
    slug: str
    act_short_title: str
    citation: str
    source_url: str
    jurisdiction: str
    practice_areas: list[str]
    risk_tags: list[str]
    enactment_date: dt.date
    effective_date: dt.date
    effective_date_is_simplified: bool
    effective_date_note: str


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
]
