from generation.escalation import build_escalation_answer


def test_build_escalation_answer_is_fully_deterministic_shape() -> None:
    """No LLM involved at all — this just assembles a template. Confirms the
    resulting object is a valid EscalationAnswer per the locked schema."""
    answer = build_escalation_answer(
        reason="criminal_exposure", issue_tags=["criminal_defense"], state="Delhi"
    )
    assert answer.escalation_required is True
    assert answer.risk_level == "high"
    assert answer.jurisdiction.state == "Delhi"
    assert answer.jurisdiction.country == "IN"
    assert answer.escalation.reason == "criminal_exposure"
    assert "licensed advocate" in answer.escalation.message
    assert "legal advice" not in answer.escalation.message  # never framed as advice


def test_escalation_resources_lead_with_free_legal_aid() -> None:
    """01_PROJECT_BRIEF.md: free/low-cost official channels before commercial referral."""
    answer = build_escalation_answer(
        reason="out_of_scope_practice_area", issue_tags=["family_law"], state=None
    )
    assert answer.escalation.resources[0].type == "legal_aid"


def test_unknown_reason_falls_back_to_a_valid_message() -> None:
    answer = build_escalation_answer(
        reason="insufficient_information", issue_tags=["unclassified"], state="Kerala"
    )
    assert answer.escalation.message  # non-empty, didn't crash on an unmapped reason


def test_verified_state_gets_its_slsa_resource_before_commercial_referral() -> None:
    """Delhi/Karnataka/Maharashtra have a verified real SLSA entry (Phase 8)."""
    answer = build_escalation_answer(
        reason="out_of_scope_practice_area", issue_tags=["family_law"], state="Karnataka"
    )
    names = [r.name for r in answer.escalation.resources]
    assert any("Karnataka State Legal Services Authority" in n for n in names)
    types = [r.type for r in answer.escalation.resources]
    assert types[-1] == "licensed_counsel_referral"  # commercial referral still comes last


def test_unverified_state_gets_no_fabricated_slsa_resource() -> None:
    """No real SLSA contact was verified for Kerala — the list stays honestly partial,
    not filled in with an invented state resource."""
    answer = build_escalation_answer(
        reason="insufficient_information", issue_tags=["unclassified"], state="Kerala"
    )
    names = [r.name for r in answer.escalation.resources]
    assert not any("Kerala" in n for n in names)


def test_no_state_gets_no_state_slsa_resource() -> None:
    answer = build_escalation_answer(
        reason="out_of_scope_practice_area", issue_tags=["family_law"], state=None
    )
    types = [r.type for r in answer.escalation.resources]
    assert types.count("legal_aid") == 2  # DLSA + NALSA helpline only, no state SLSA
