"""
India gold query set for retrieval eval (Phase 6). 21 hand-authored
queries across the 3 ingested Acts' practice areas (contract_explanation,
employment_basics, consumer_protection — the only 3 with real ingested
content per Phase 5; landlord-tenant has no source, deliberately excluded).

Every `relevant_chunk_ids` entry was verified against the real database
(`docker exec backend-db-1 psql ... SELECT chunk_id, citation, chunk_text`)
before being written here — not guessed from the section number alone.

`exact_term_heavy=True` marks the deliberate citation/direct-lookup subset
(7 of 21) — queries phrased the way someone quoting a specific section
number would ask, where lexical retrieval should matter and dense-only
tends to underperform (see the Phase 6 report for the real numbers this
produced).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GoldQuery:
    query: str
    act: str
    practice_area: str
    relevant_chunk_ids: tuple[str, ...]
    exact_term_heavy: bool = False


GOLD_QUERIES: tuple[GoldQuery, ...] = (
    # --- Indian Contract Act, 1872 (contract_explanation) — natural language ---
    GoldQuery(
        "What makes an agreement a valid, enforceable contract?",
        "contract_act",
        "contract_explanation",
        ("doc_indian_contract_act_1872_v1::s10",),
    ),
    GoldQuery(
        "What is a contract of indemnity?",
        "contract_act",
        "contract_explanation",
        ("doc_indian_contract_act_1872_v1::s124",),
    ),
    GoldQuery(
        "What is the difference between a surety, principal debtor, and creditor in a guarantee?",
        "contract_act",
        "contract_explanation",
        ("doc_indian_contract_act_1872_v1::s126",),
    ),
    GoldQuery(
        "What is a bailment of goods?",
        "contract_act",
        "contract_explanation",
        ("doc_indian_contract_act_1872_v1::s148",),
    ),
    GoldQuery(
        "Is an agreement to do something impossible legally enforceable?",
        "contract_act",
        "contract_explanation",
        ("doc_indian_contract_act_1872_v1::s56",),
    ),
    GoldQuery(
        "What compensation can I claim if the other party breaches our contract?",
        "contract_act",
        "contract_explanation",
        ("doc_indian_contract_act_1872_v1::s73",),
    ),
    # --- Indian Contract Act — exact-term-heavy / citation lookup ---
    GoldQuery(
        "What does section 10 of the Indian Contract Act say?",
        "contract_act",
        "contract_explanation",
        ("doc_indian_contract_act_1872_v1::s10",),
        exact_term_heavy=True,
    ),
    GoldQuery(
        "Section 124 of the Contract Act",
        "contract_act",
        "contract_explanation",
        ("doc_indian_contract_act_1872_v1::s124",),
        exact_term_heavy=True,
    ),
    GoldQuery(
        "What is section 56 of the Contract Act about?",
        "contract_act",
        "contract_explanation",
        ("doc_indian_contract_act_1872_v1::s56",),
        exact_term_heavy=True,
    ),
    # --- Payment of Wages Act, 1936 (employment_basics) — natural language ---
    GoldQuery(
        "How often must my employer pay my wages?",
        "wages_act",
        "employment_basics",
        ("doc_payment_of_wages_act_1936_v1::s5-1",),
    ),
    GoldQuery(
        "Can my employer deduct my pay for damage to company property?",
        "wages_act",
        "employment_basics",
        ("doc_payment_of_wages_act_1936_v1::s7-1",),
    ),
    GoldQuery(
        "Can my employer fine me, and how much?",
        "wages_act",
        "employment_basics",
        ("doc_payment_of_wages_act_1936_v1::s8-1",),
    ),
    GoldQuery(
        "What is the penalty if an employer doesn't pay wages on time?",
        "wages_act",
        "employment_basics",
        ("doc_payment_of_wages_act_1936_v1::s20-1",),
    ),
    GoldQuery(
        "Is there a maximum length for a wage period?",
        "wages_act",
        "employment_basics",
        ("doc_payment_of_wages_act_1936_v1::s4-2",),
    ),
    # --- Payment of Wages Act — exact-term-heavy / citation lookup ---
    GoldQuery(
        "Section 20(1) of the Payment of Wages Act",
        "wages_act",
        "employment_basics",
        ("doc_payment_of_wages_act_1936_v1::s20-1",),
        exact_term_heavy=True,
    ),
    GoldQuery(
        "What does section 8 of the Wages Act say about fines?",
        "wages_act",
        "employment_basics",
        ("doc_payment_of_wages_act_1936_v1::s8-1",),
        exact_term_heavy=True,
    ),
    # --- Consumer Protection Act, 2019 (consumer_protection) — natural language ---
    GoldQuery(
        "What counts as a defect in a product under consumer law?",
        "consumer_protection_act",
        "consumer_protection",
        ("doc_consumer_protection_act_2019_v1::s2-10",),
    ),
    GoldQuery(
        "How do I file a complaint about a defective product?",
        "consumer_protection_act",
        "consumer_protection",
        ("doc_consumer_protection_act_2019_v1::s17",),
    ),
    GoldQuery(
        "Which consumer commission has jurisdiction over my complaint?",
        "consumer_protection_act",
        "consumer_protection",
        ("doc_consumer_protection_act_2019_v1::s34-1",),
    ),
    # --- Consumer Protection Act — exact-term-heavy / citation lookup ---
    GoldQuery(
        "Section 2(10) of the Consumer Protection Act",
        "consumer_protection_act",
        "consumer_protection",
        ("doc_consumer_protection_act_2019_v1::s2-10",),
        exact_term_heavy=True,
    ),
    GoldQuery(
        "What does section 94 of the Consumer Protection Act say about e-commerce?",
        "consumer_protection_act",
        "consumer_protection",
        ("doc_consumer_protection_act_2019_v1::s94",),
        exact_term_heavy=True,
    ),
)
