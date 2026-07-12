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
