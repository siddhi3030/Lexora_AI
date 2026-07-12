import json
import logging
from datetime import UTC, datetime, timedelta

import pytest

from generation import audit


@pytest.fixture(autouse=True)
def _reset_audit_logger():
    logger = logging.getLogger("lexora.audit")
    logger.handlers.clear()
    yield
    logger.handlers.clear()


def test_redact_pii_masks_email_phone_pan_aadhaar() -> None:
    text = "Contact me at foo.bar@example.com or 9876543210, PAN ABCDE1234F, Aadhaar 1234 5678 9012"
    redacted = audit.redact_pii(text)
    assert "foo.bar@example.com" not in redacted
    assert "9876543210" not in redacted
    assert "ABCDE1234F" not in redacted
    assert "1234 5678 9012" not in redacted
    assert "[redacted-email]" in redacted
    assert "[redacted-phone]" in redacted
    assert "[redacted-pan]" in redacted
    assert "[redacted-id-number]" in redacted


def test_ordinary_query_survives_redaction_unchanged() -> None:
    text = "Can my employer deduct my wages for damaged goods?"
    assert audit.redact_pii(text) == text


def test_query_fingerprint_is_stable_and_hides_raw_text() -> None:
    a = audit._query_fingerprint("What is a contract of indemnity?")
    b = audit._query_fingerprint("What is a contract of indemnity?")
    assert a == b
    assert "contract" not in a
    assert len(a) == 16


def test_log_audit_event_writes_redacted_json_line(tmp_path, monkeypatch) -> None:
    log_path = tmp_path / "audit.jsonl"
    monkeypatch.setattr(audit, "_AUDIT_LOG_PATH", log_path)

    event = audit.log_audit_event(
        query="My employer in Mumbai didn't pay wages, my phone is 9876543210",
        outcome_kind="answer",
        escalation_required=False,
        provider="gemini",
        model="gemini-flash-latest",
        retrieval_source_ids=["src_1"],
        citations_shown=["src_1"],
        disclaimer_shown="This is general legal information, not legal advice.",
    )

    lines = log_path.read_text().splitlines()
    assert len(lines) == 1
    logged = json.loads(lines[0])
    assert logged["outcome_kind"] == "answer"
    assert logged["provider"] == "gemini"
    assert logged["model"] == "gemini-flash-latest"
    assert logged["prompt_template_version"] == audit.PROMPT_TEMPLATE_VERSION
    assert "9876543210" not in logged["query_preview_redacted"]
    assert logged["query_fingerprint"] == event.query_fingerprint
    assert "query" not in logged  # raw query field must never appear


def test_prune_audit_log_removes_entries_older_than_retention(tmp_path) -> None:
    log_path = tmp_path / "audit.jsonl"
    now = datetime.now(UTC)
    old = (now - timedelta(days=40)).isoformat()
    recent = (now - timedelta(days=1)).isoformat()
    log_path.write_text(
        json.dumps({"timestamp": old, "outcome_kind": "answer"})
        + "\n"
        + json.dumps({"timestamp": recent, "outcome_kind": "answer"})
        + "\n"
    )

    removed = audit.prune_audit_log(log_path, days=30)

    assert removed == 1
    remaining = log_path.read_text().splitlines()
    assert len(remaining) == 1
    assert json.loads(remaining[0])["timestamp"] == recent


def test_prune_audit_log_missing_file_is_a_noop(tmp_path) -> None:
    assert audit.prune_audit_log(tmp_path / "does-not-exist.jsonl") == 0
