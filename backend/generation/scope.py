"""
Rule-based issue_tags classification and escalation enforcement.
06_COMPLIANCE_SAFETY_CHECKLIST.md, UPL posture: "escalation_required must
be true whenever issue_tags intersects out-of-scope areas... this should
be enforced in code, not left to the model's judgment alone." This module
is that enforcement — it runs before any LLM call, and its output is not
negotiable by anything downstream.

Keyword-based, not ML — deliberately, per the kickoff ("simple
rule-based/keyword classification is fine for a $0 budget"). It will miss
some phrasings; false negatives here are a real product risk worth
revisiting with a proper classifier once there's budget, but false
positives (escalating something in-scope) are the safe failure direction,
so the keyword lists lean inclusive.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from generation.schema_models import EscalationReason

# Out-of-scope practice areas per 01_PROJECT_BRIEF.md / CLAUDE.md's
# non-negotiables: family, immigration, tax, bankruptcy, criminal defense.
OUT_OF_SCOPE_PATTERNS: dict[str, re.Pattern[str]] = {
    "family_law": re.compile(
        r"\b(divorce|custody|alimony|child support|domestic violence|maintenance under.*hindu|"
        r"marriage|separation|adoption)\b",
        re.IGNORECASE,
    ),
    "immigration": re.compile(
        r"\b(visa|immigration|deport|passport (?:denial|refusal)|citizenship|oci\b|foreigner "
        r"registration|fema violation)\b",
        re.IGNORECASE,
    ),
    "tax": re.compile(
        r"\b(income tax|gst notice|tax notice|tax evasion|tax return|tds\b|tax tribunal)\b",
        re.IGNORECASE,
    ),
    "bankruptcy": re.compile(
        r"\b(bankrupt|insolvency|liquidation|IBC\b|creditor.*default|winding up)\b", re.IGNORECASE
    ),
    "criminal_defense": re.compile(
        r"\b(criminal|arrest|police|FIR\b|bail|summons|accused|murder|assault|theft|fraud "
        r"charge|criminal case|jail|prison|warrant)\b",
        re.IGNORECASE,
    ),
}

# In-scope practice areas — the ones with real ingested sources (Phase 5 +
# the 5-source corpus expansion). Landlord-tenant is a known gap (no
# central Act ingested, see the backlog) — deliberately not classified as
# in-scope here even though it's named in 01_PROJECT_BRIEF.md, since
# claiming it's answerable would be worse than abstaining on it via
# "unclassified".
IN_SCOPE_PATTERNS: dict[str, re.Pattern[str]] = {
    "contract_explanation": re.compile(
        r"\b(contract|agreement|breach|indemnity|guarantee|surety|bailment|void agreement|"
        r"consideration|damages for breach|sale of goods|defective goods|implied warranty|"
        r"implied condition|buyer|seller|goods purchased)\b",
        re.IGNORECASE,
    ),
    "employment_basics": re.compile(
        r"\b(wages|salary|employer|employee|deduction from (?:pay|wages)|fine.*employer|"
        r"wage period|payment of wages|code on wages|working hours|shop.*establishment|"
        r"termination|notice period.*employ|leave (?:policy|entitlement))\b",
        re.IGNORECASE,
    ),
    "consumer_protection": re.compile(
        r"\b(defective|refund|consumer complaint|consumer commission|unfair trade practice|"
        r"e-commerce|deficiency in service|warranty|online (?:shopping|seller|marketplace)|"
        r"online platform)\b",
        re.IGNORECASE,
    ),
    "small_claims_procedure": re.compile(
        r"\b(small claims?|small cause court|summary suit|summary procedure|recovery of "
        r"money|sue (?:someone|for)|money (?:owed|due)|unpaid loan|dishonoured cheque|"
        r"cheque bounce|promissory note|civil suit)\b",
        re.IGNORECASE,
    ),
}


@dataclass
class ScopeClassification:
    issue_tags: list[str]
    escalation_required: bool
    escalation_reason: EscalationReason | None


def classify_scope(query: str) -> ScopeClassification:
    out_of_scope_hits = [tag for tag, pat in OUT_OF_SCOPE_PATTERNS.items() if pat.search(query)]
    in_scope_hits = [tag for tag, pat in IN_SCOPE_PATTERNS.items() if pat.search(query)]

    if out_of_scope_hits:
        reason: EscalationReason = (
            "criminal_exposure"
            if "criminal_defense" in out_of_scope_hits
            else "out_of_scope_practice_area"
        )
        return ScopeClassification(
            issue_tags=out_of_scope_hits, escalation_required=True, escalation_reason=reason
        )

    if not in_scope_hits:
        # Nothing recognizable either way — not a hard escalation (the
        # retrieval abstention gate is the real backstop for "we have
        # nothing useful to say"), but tagged honestly as unclassified
        # rather than guessing a practice area.
        return ScopeClassification(
            issue_tags=["unclassified"], escalation_required=False, escalation_reason=None
        )

    return ScopeClassification(
        issue_tags=in_scope_hits, escalation_required=False, escalation_reason=None
    )
