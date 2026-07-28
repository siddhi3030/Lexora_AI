"""
Regression test for scan/scope_guard.py, added after a real scan of a
synthetic divorce-notice image came back un-escalated: RapidOCR glued
the whole line into one string with no spaces at all
("Thisnoticeconcernsdivorceproceedingsbetween"), which defeated
generation/scope.py's \\b-anchored regexes entirely. Uses the literal
OCR output observed in that real run, not a hand-crafted approximation.
"""

from __future__ import annotations

from generation.scope import classify_scope
from scan.scope_guard import classify_scope_ocr_resilient

REAL_OCR_GLUED_DIVORCE_TEXT = (
    "PETITIONFORDIVORCE\n"
    "Thisnoticeconcernsdivorceproceedingsbetween\n"
    "thepetitionerandrespondentunder theHinduMarriageAct.\n"
    "Ahearinghasbeenscheduledregardingcustodyofthechildren."
)


def test_strict_classifier_misses_the_real_ocr_glued_text() -> None:
    """Documents the actual failure mode this module exists to fix — if this
    assertion ever starts failing, generation/scope.py itself has changed to handle
    unspaced text and this fallback may no longer be needed."""
    result = classify_scope(REAL_OCR_GLUED_DIVORCE_TEXT)
    assert result.escalation_required is False


def test_ocr_resilient_classifier_catches_the_glued_divorce_text() -> None:
    result = classify_scope_ocr_resilient(REAL_OCR_GLUED_DIVORCE_TEXT)
    assert result.escalation_required is True
    assert result.escalation_reason == "out_of_scope_practice_area"
    assert "family_law" in result.issue_tags


def test_ocr_resilient_classifier_still_escalates_normally_spaced_text() -> None:
    result = classify_scope_ocr_resilient("My husband wants a divorce, what should I do?")
    assert result.escalation_required is True
    assert "family_law" in result.issue_tags


def test_ocr_resilient_classifier_does_not_escalate_a_genuinely_in_scope_document() -> None:
    result = classify_scope_ocr_resilient(
        "Your wages for August will be reduced by Rs. 2,000 as a fine for reporting late."
    )
    assert result.escalation_required is False


def test_ocr_resilient_classifier_prefers_criminal_exposure_reason_when_applicable() -> None:
    result = classify_scope_ocr_resilient("Youhavebeenarrestedandmustappearforbailhearing.")
    assert result.escalation_required is True
    assert result.escalation_reason == "criminal_exposure"
