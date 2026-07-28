"""
Structural completeness check for frontend/src/locales/hi.json against
en.json — every key en.json defines must exist (and be non-empty) in
hi.json, so a missing translation can never silently fall through to a
raw i18next key string in the UI.

This is NOT the native-speaker/legal-translator review Phase A's own
kickoff explicitly asked for on consent/disclaimer/escalation copy
("flag these strings for human review rather than shipping a raw machine
translation") — that review hasn't happened, and frontend/src/locales/
TRANSLATION_REVIEW.md says so in as many words. What this test DOES
verify for real: (1) those specific namespaces exist, are complete, and
are tracked for review in a durable place a reviewer can actually find,
rather than the flagging being only a comment lost in a diff; (2) no key
anywhere is missing or blank, which a human reviewer correcting wording
later depends on (nothing to review if the key doesn't exist at all).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

_LOCALES_DIR = Path(__file__).parent.parent.parent / "frontend" / "src" / "locales"

# Namespaces flagged in TRANSLATION_REVIEW.md as compliance-critical — this list is
# intentionally duplicated here (not read from the .md file) so a change to either one
# without updating the other is a visible test failure, not a silent drift.
_COMPLIANCE_CRITICAL_NAMESPACES = {"consent", "escalation", "disclaimer"}


def _load(name: str) -> dict[str, Any]:
    with open(_LOCALES_DIR / name, encoding="utf-8") as f:
        return json.load(f)  # type: ignore[no-any-return]


def _flatten_keys(obj: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    flat: dict[str, Any] = {}
    for key, value in obj.items():
        full_key = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            flat.update(_flatten_keys(value, full_key))
        else:
            flat[full_key] = value
    return flat


def test_translation_review_file_exists_and_flags_the_compliance_namespaces() -> None:
    review_file = _LOCALES_DIR / "TRANSLATION_REVIEW.md"
    assert review_file.exists(), "locales/TRANSLATION_REVIEW.md is missing"
    content = review_file.read_text(encoding="utf-8")
    for namespace in _COMPLIANCE_CRITICAL_NAMESPACES:
        assert namespace in content, (
            f"TRANSLATION_REVIEW.md doesn't mention the '{namespace}' namespace — "
            "compliance-critical copy must stay tracked for human review"
        )


def test_scan_consent_namespace_is_flagged_for_review() -> None:
    review_file = _LOCALES_DIR / "TRANSLATION_REVIEW.md"
    content = review_file.read_text(encoding="utf-8")
    assert "scan.consent" in content


def test_every_english_key_has_a_non_empty_hindi_translation() -> None:
    en = _flatten_keys(_load("en.json"))
    hi = _flatten_keys(_load("hi.json"))

    missing = sorted(set(en) - set(hi))
    assert missing == [], f"hi.json is missing translations for: {missing}"

    blank = sorted(k for k in en if k in hi and isinstance(hi[k], str) and not hi[k].strip())
    assert blank == [], f"hi.json has blank (untranslated) values for: {blank}"


def test_hindi_locale_has_no_orphan_keys_not_present_in_english() -> None:
    """A key present in hi.json but not en.json is either a typo or a leftover from a
    renamed key — either way, dead weight nothing in the app actually reads."""
    en = _flatten_keys(_load("en.json"))
    hi = _flatten_keys(_load("hi.json"))
    orphans = sorted(set(hi) - set(en))
    assert orphans == [], f"hi.json has keys not present in en.json: {orphans}"


def test_compliance_critical_namespaces_are_actually_translated_not_copied_from_english() -> None:
    """A lazy/failed translation pass could satisfy "non-empty" by literally copying the
    English string — this catches that specific failure mode for the namespaces that
    matter most, without requiring exact-match logic for every ordinary UI string (some
    short English UI words could legitimately be identical, e.g. a proper noun)."""
    en = _flatten_keys(_load("en.json"))
    hi = _flatten_keys(_load("hi.json"))

    identical = [
        key
        for key in en
        if any(key.startswith(f"{ns}.") for ns in _COMPLIANCE_CRITICAL_NAMESPACES)
        and isinstance(en[key], str)
        and en[key] == hi.get(key)
    ]
    assert identical == [], f"Compliance-critical keys copied verbatim from English: {identical}"
