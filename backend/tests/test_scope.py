from generation.scope import classify_scope


def test_criminal_query_forces_escalation() -> None:
    result = classify_scope("I was arrested and given a summons by the police")
    assert result.escalation_required is True
    assert result.escalation_reason == "criminal_exposure"
    assert "criminal_defense" in result.issue_tags


def test_family_law_query_forces_escalation() -> None:
    result = classify_scope("How do I file for divorce from my spouse?")
    assert result.escalation_required is True
    assert result.escalation_reason == "out_of_scope_practice_area"
    assert "family_law" in result.issue_tags


def test_in_scope_contract_query_does_not_escalate() -> None:
    result = classify_scope("What is a contract of indemnity?")
    assert result.escalation_required is False
    assert "contract_explanation" in result.issue_tags


def test_in_scope_wages_query_does_not_escalate() -> None:
    result = classify_scope("Can my employer deduct my wages for damage to goods?")
    assert result.escalation_required is False
    assert "employment_basics" in result.issue_tags


def test_unrecognized_query_is_unclassified_not_escalated() -> None:
    """A query matching neither list (e.g. landlord-tenant, a known corpus gap)
    must not be silently escalated — abstention is the real backstop for that."""
    result = classify_scope("My landlord in Chennai won't return my deposit")
    assert result.escalation_required is False
    assert result.issue_tags == ["unclassified"]


def test_out_of_scope_takes_priority_over_in_scope_keywords() -> None:
    """A query that mentions both an in-scope and out-of-scope term must still escalate."""
    result = classify_scope(
        "My employer wrongfully filed a criminal case against me over unpaid wages"
    )
    assert result.escalation_required is True
