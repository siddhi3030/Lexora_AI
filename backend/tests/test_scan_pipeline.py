"""
Integration-level tests for scan/pipeline.py's scan_document() — the
Document Scan & Risk Flagging equivalent of tests/test_pipeline.py, same
isolation style: no real DB or network. scan/risk_flagging.py's own two
LLM calls (extract_facts_and_concerns, ground_flags) are covered by
tests/test_scan_risk_flagging.py at the unit level, so here they're
monkeypatched at the exact boundary scan_document() calls them — this
file's job is proving the orchestration itself (state check -> scope
check -> consent -> facts -> flags -> answer assembly), not re-testing
the citation-gate logic those functions already have dedicated tests for.
"""

from __future__ import annotations

import pytest

import scan.pipeline as scan_pipeline
from scan.model_content import ModelScanConcern, ModelScanFacts
from scan.pipeline import scan_document
from scan.risk_flagging import GroundedFlag


def test_document_with_no_state_hint_returns_needs_state() -> None:
    outcome = scan_document(
        "Your wages for last month were reduced by Rs. 2,000 as a fine for lateness.",
        session=None,  # type: ignore[arg-type]
        consent_confirmed=False,
    )
    assert outcome.kind == "needs_state"
    assert outcome.answer is None


def test_state_override_is_honored_even_with_no_state_hint_in_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _fail_if_called(*args: object, **kwargs: object) -> None:
        raise AssertionError("no LLM call expected on the escalation path")

    monkeypatch.setattr(scan_pipeline, "extract_facts_and_concerns", _fail_if_called)

    outcome = scan_document(
        "My husband wants a divorce, what should I do?",
        session=None,  # type: ignore[arg-type]
        consent_confirmed=False,
        state_override="Karnataka",
    )
    assert outcome.kind == "answer"
    assert outcome.answer is not None
    assert outcome.answer.escalation_required is True
    assert outcome.answer.jurisdiction.state == "Karnataka"


def test_in_scope_document_produces_a_grounded_standard_answer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_facts = ModelScanFacts(
        document_type="employment warning letter",
        summary="A warning letter about a wage deduction fine.",
        parties=["Employee: R. Kumar"],
        key_dates=["August 2026"],
        amounts=["Rs. 2,000"],
        deadlines=["05/09/2026"],
        candidate_concerns=[
            ModelScanConcern(
                clause_text="Rs. 2,000 will be deducted as a fine.",
                concern_description="Fine deduction may exceed what's permitted.",
                search_query="employer deducting wages as a fine",
            )
        ],
    )
    monkeypatch.setattr(
        scan_pipeline, "extract_facts_and_concerns", lambda text, providers: fake_facts
    )

    fake_flag = GroundedFlag(
        clause_text="Rs. 2,000 will be deducted as a fine.",
        concern="This deduction looks like an unauthorised fine.",
        severity="medium",
        source_id="c0_src_1",
        quoted_passage="No deduction shall be made from the wages of an employed person...",
        source_meta={
            "kind": "statute",
            "title": "Payment of Wages Act, 1936, s. 7",
            "publisher": "Official central source · India Code",
            "url": "https://www.indiacode.nic.in/test",
        },
    )
    monkeypatch.setattr(
        scan_pipeline,
        "ground_flags",
        lambda session, concerns, providers, **kwargs: ([fake_flag], 0),
    )

    outcome = scan_document(
        "Your wages for August will be reduced by Rs. 2,000 as a fine for lateness.",
        session=None,  # type: ignore[arg-type]
        consent_confirmed=True,
        state_override="Delhi",
    )

    assert outcome.kind == "answer"
    assert outcome.answer is not None
    assert outcome.answer.escalation_required is False
    answer = outcome.answer
    assert answer.jurisdiction.state == "Delhi"
    assert answer.document_facts is not None
    assert answer.document_facts.document_type == "employment warning letter"
    assert answer.document_facts.amounts == ["Rs. 2,000"]
    assert len(answer.risk_flags) == 1
    assert answer.risk_flags[0].citation.title == "Payment of Wages Act, 1936, s. 7"
    assert answer.risk_flags[0].severity == "medium"
    assert answer.risk_level == "medium"
    assert answer.risk_flags[0].citation in answer.sources


def test_dropped_concerns_are_surfaced_as_a_limitation_not_hidden(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_facts = ModelScanFacts(
        document_type="rental agreement",
        summary="A rental agreement.",
        parties=[],
        key_dates=[],
        amounts=[],
        deadlines=[],
        candidate_concerns=[
            ModelScanConcern(
                clause_text="some clause", concern_description="some concern", search_query="q"
            )
        ],
    )
    monkeypatch.setattr(
        scan_pipeline, "extract_facts_and_concerns", lambda text, providers: fake_facts
    )
    monkeypatch.setattr(
        scan_pipeline, "ground_flags", lambda session, concerns, providers, **kwargs: ([], 1)
    )

    outcome = scan_document(
        "Landlord may enter the rented premises without notice at any time.",
        session=None,  # type: ignore[arg-type]
        consent_confirmed=True,
        state_override="Delhi",
    )

    assert outcome.kind == "answer"
    assert outcome.answer is not None
    answer = outcome.answer
    assert answer.risk_flags == []
    assert any("could not verify them" in limitation for limitation in answer.limitations)
