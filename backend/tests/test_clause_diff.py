"""
Regression tests for generation/clause_diff.py — the deterministic diff
engine that replaced Document Comparison's original freeform-LLM-on-
summaries design. These three cases are the actual debug session's
reproduction cases (2026-07-28), preserved here as permanent regression
tests per that session's own prevention step: identical documents, a
single controlled change, and an inserted clause that renumbers
everything after it. All three were run for real against live
Gemini/Groq under the OLD design first — case (a) passed, but case (b)
fabricated a risk_shift on a byte-identical clause (confirmed
non-deterministic: three runs of the same input pair produced three
different reported changes), which is exactly the failure class these
tests must never let back in.
"""

from __future__ import annotations

from generation.clause_diff import diff_documents, split_into_clauses

RENTAL_AGREEMENT = """RENTAL AGREEMENT

This agreement is made between the Landlord, R. Sharma, and the Tenant, A. Iyer,
for the property at 12 MG Road, Bengaluru.

1. Rent: The monthly rent is Rs. 15,000, payable on the 5th of each month.
2. Security Deposit: The tenant shall pay a deposit of Rs. 30,000 at the start of the tenancy.
3. Notice Period: Either party may terminate this agreement by giving 30 days written notice.
4. Maintenance: The tenant is responsible for routine maintenance of the premises.
5. Entry: The landlord may enter the premises only after giving 24 hours prior notice.
6. Term: This agreement is valid for a period of 11 months from the date of signing.
"""

RENTAL_AGREEMENT_SINGLE_CHANGE = RENTAL_AGREEMENT.replace(
    "The monthly rent is Rs. 15,000", "The monthly rent is Rs. 18,000"
)

RENTAL_AGREEMENT_INSERTED_CLAUSE = """RENTAL AGREEMENT

This agreement is made between the Landlord, R. Sharma, and the Tenant, A. Iyer,
for the property at 12 MG Road, Bengaluru.

1. Rent: The monthly rent is Rs. 15,000, payable on the 5th of each month.
2. Security Deposit: The tenant shall pay a deposit of Rs. 30,000 at the start of the tenancy.
3. Subletting: The tenant shall not sublet the premises without the landlord's written consent.
4. Notice Period: Either party may terminate this agreement by giving 30 days written notice.
5. Maintenance: The tenant is responsible for routine maintenance of the premises.
6. Entry: The landlord may enter the premises only after giving 24 hours prior notice.
7. Term: This agreement is valid for a period of 11 months from the date of signing.
"""


def test_case_a_identical_documents_flag_zero_differences() -> None:
    diff = diff_documents(RENTAL_AGREEMENT, RENTAL_AGREEMENT)
    assert diff.only_in_a == []
    assert diff.only_in_b == []
    assert diff.changed == []
    assert diff.unchanged_count == 6
    assert diff.has_differences is False


def test_case_b_single_controlled_change_flags_exactly_that_change() -> None:
    """The real bug: the old design (diff two independently-generated LLM summaries)
    additionally fabricated a risk_shift about the maintenance clause here, even though
    that clause is byte-identical between the two documents. The deterministic diff must
    report exactly one changed pair (rent) and nothing else."""
    diff = diff_documents(RENTAL_AGREEMENT, RENTAL_AGREEMENT_SINGLE_CHANGE)
    assert diff.only_in_a == []
    assert diff.only_in_b == []
    assert len(diff.changed) == 1
    clause_a, clause_b = diff.changed[0]
    assert "Rs. 15,000" in clause_a
    assert "Rs. 18,000" in clause_b
    assert diff.unchanged_count == 5


def test_case_c_inserted_clause_is_flagged_as_an_insertion_not_a_cascade() -> None:
    """A naive positional/line diff would see every clause from Subletting onward as
    'changed' once the numbering shifts (3->4, 4->5, 5->6, 6->7) — aligning on normalized
    clause CONTENT rather than clause number is what makes this register as exactly one
    insertion instead."""
    diff = diff_documents(RENTAL_AGREEMENT, RENTAL_AGREEMENT_INSERTED_CLAUSE)
    assert diff.only_in_a == []
    assert len(diff.only_in_b) == 1
    assert "Subletting" in diff.only_in_b[0]
    assert diff.changed == []
    assert diff.unchanged_count == 6


def test_removed_clause_is_flagged_as_a_removal_not_a_cascade() -> None:
    """The inverse of case (c): comparing the fuller document back to the original must
    show the Subletting clause as only_in_a (removed), not cascade into 'changed' for
    every clause after it."""
    diff = diff_documents(RENTAL_AGREEMENT_INSERTED_CLAUSE, RENTAL_AGREEMENT)
    assert len(diff.only_in_a) == 1
    assert "Subletting" in diff.only_in_a[0]
    assert diff.only_in_b == []
    assert diff.changed == []
    assert diff.unchanged_count == 6


def test_split_into_clauses_uses_numbered_list_when_present() -> None:
    clauses = split_into_clauses(RENTAL_AGREEMENT)
    assert len(clauses) == 6
    assert clauses[0].startswith("1. Rent:")
    assert clauses[-1].startswith("6. Term:")


def test_split_into_clauses_falls_back_to_paragraphs_when_no_numbering() -> None:
    text = "First paragraph of a plain notice.\n\nSecond paragraph with more detail.\n\nThird."
    clauses = split_into_clauses(text)
    assert clauses == [
        "First paragraph of a plain notice.",
        "Second paragraph with more detail.",
        "Third.",
    ]


def test_split_into_clauses_empty_text_returns_empty_list() -> None:
    assert split_into_clauses("") == []
    assert split_into_clauses("   \n  ") == []


def test_a_clause_renumbered_but_otherwise_identical_is_not_reported_as_changed() -> None:
    """Confirms alignment is on clause content, not the leading number — the same clause
    text under a different number must count as unchanged, not a spurious 'changed'."""
    text_a = "1. Rent: Rs. 15,000 per month."
    text_b = "2. Rent: Rs. 15,000 per month."
    diff = diff_documents(text_a, text_b)
    assert diff.changed == []
    assert diff.only_in_a == []
    assert diff.only_in_b == []
