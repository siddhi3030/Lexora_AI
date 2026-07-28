"""
Phase A (Hindi support) pipeline-level tests. Two groups:

1. Isolated, stub-based tests of generate()'s translation wiring
   (generation/pipeline.py) — consent-before-translation ordering, and
   the one non-negotiable rule this whole feature is built around:
   sources[].quoted_passage/title are NEVER translated, no matter what.
2. A real test against the live Docker Postgres + real Groq translation,
   proving retrieval correctness doesn't depend on input language — the
   explicit exit criterion this phase's kickoff asked for ("ask the same
   substantive question in English and in Hindi; assert both return the
   same underlying sources/citations").
"""

from __future__ import annotations

import pytest

import generation.pipeline as pipeline_module
from generation.consent import ConsentRequiredError
from generation.pipeline import _translate_standard_answer_for_display, generate
from generation.schema_models import Jurisdiction, Source, StandardAnswer


def _make_answer() -> StandardAnswer:
    return StandardAnswer(
        escalation_required=False,
        answer_id="ans_test",
        jurisdiction=Jurisdiction(country="IN", state="Delhi", forum=None, confidence="medium"),
        issue_tags=["employment_basics"],
        answer_type="legal_information",
        summary="Wages must be paid on time.",
        sources=[
            Source(
                source_id="src_1",
                kind="statute",
                title="Payment of Wages Act, 1936, s. 5",
                publisher="Official central source · India Code",
                url="https://www.indiacode.nic.in/test",
                quoted_passage=(
                    "Every employer shall pay wages before the expiry of the seventh day."
                ),
            )
        ],
        limitations=["This is general legal information, not legal advice."],
        next_steps=["Contact your Legal Services Authority."],
        risk_level="low",
    )


def test_translate_standard_answer_for_display_never_touches_sources(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_translate(text: str, target_lang: str, *, engine: object = None) -> str:  # noqa: ARG001
        return f"[{target_lang}]{text}"

    monkeypatch.setattr(pipeline_module, "translate_for_display", fake_translate)

    answer = _make_answer()
    translated = _translate_standard_answer_for_display(answer, "hi")

    assert translated.summary == "[hi]Wages must be paid on time."
    assert translated.limitations == ["[hi]This is general legal information, not legal advice."]
    assert translated.next_steps == ["[hi]Contact your Legal Services Authority."]

    # NON-NEGOTIABLE: sources must come through byte-identical, untouched.
    assert translated.sources == answer.sources
    assert translated.sources[0].quoted_passage == answer.sources[0].quoted_passage
    assert translated.sources[0].title == answer.sources[0].title


def test_generate_requires_consent_before_translating_a_hindi_query(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_if_called(*args: object, **kwargs: object) -> str:
        raise AssertionError("translation must not run before consent is confirmed")

    monkeypatch.setattr(pipeline_module, "translate_to_english", fail_if_called)

    with pytest.raises(ConsentRequiredError):
        generate(
            "मेरा मकान मालिक मेरी जमा राशि वापस नहीं कर रहा है।",
            session=None,  # type: ignore[arg-type]
            consent_confirmed=False,
        )


def test_generate_translates_query_to_english_before_state_and_scope_checks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Confirms the translated (English) text — not the original Hindi — is what reaches
    detect_state/classify_scope, by translating to a string with no recognizable Indian
    state name and confirming the pipeline correctly asks for one (needs_state), which is
    only possible if it's actually looking at the translated text."""

    def fake_translate_to_english(text: str, source_lang: str, *, engine: object = None) -> str:  # noqa: ARG001
        return "a generic wages question with no state mentioned"

    monkeypatch.setattr(pipeline_module, "translate_to_english", fake_translate_to_english)

    outcome = generate(
        "मेरा वेतन नहीं मिला।",
        session=None,  # type: ignore[arg-type]
        consent_confirmed=True,
    )

    assert outcome.kind == "needs_state"


# ---- Real end-to-end retrieval-parity test (live DB + real Groq translation) ----------


def test_hindi_and_english_queries_retrieve_the_same_source() -> None:
    """Retrieval correctness must not depend on input language: translate a real Hindi
    query with the real translation service, then confirm hybrid_search cites the same
    statute section whether reached via the original English phrasing or the
    Hindi-then-translated one."""
    from ingestion.db import get_session
    from retrieval.pipeline import hybrid_search
    from services.translation import translate_to_english

    session = get_session()
    try:
        english_query = "What makes an agreement a valid, enforceable contract?"
        hindi_query = "एक समझौते को वैध और प्रवर्तनीय अनुबंध क्या बनाता है?"

        english_result = hybrid_search(session, english_query, top_k=5)
        translated_query = translate_to_english(hindi_query, "hi")
        hindi_result = hybrid_search(session, translated_query, top_k=5)

        assert not english_result.abstain, "English query unexpectedly abstained"
        assert not hindi_result.abstain, "translated Hindi query unexpectedly abstained"
        assert english_result.results, "English query returned no results"
        assert hindi_result.results, "translated Hindi query returned no results"

        assert english_result.results[0].chunk.citation == hindi_result.results[0].chunk.citation
    finally:
        session.close()
