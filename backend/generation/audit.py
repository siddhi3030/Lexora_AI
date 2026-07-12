"""
Structured audit-event logging. 01_PROJECT_BRIEF.md: "Auditable: every
answer reproducible from logs (retrieval hits, prompt version, model
version, disclaimer shown)." One JSON line per generation outcome —
model/version, prompt template version, retrieval hits (source_ids),
citations shown, disclaimer text shown, escalation_required, timestamp.

DPDP Act 2023 data minimization (06_COMPLIANCE_SAFETY_CHECKLIST.md
section 3): a free-text legal question can itself contain PII — a name,
phone number, address, PAN/Aadhaar-shaped number. Logging it verbatim
"just in case it's useful" is exactly the over-collection that section
warns against. So the raw query is never written to the audit log: a
PII-redacted preview plus a stable hash (for reproducibility/correlating
repeated queries without storing identifying text) are logged instead.
Redaction is regex-based and, like generation/injection_defense.py's
detector, a best-effort layer, not a claim of catching every PII shape —
flagged here rather than overclaiming, consistent with this codebase's
practice elsewhere (L7, 11_KNOWN_LIMITATIONS_BACKLOG.md).

Retention: `prune_audit_log` deletes log lines older than
`AUDIT_LOG_RETENTION_DAYS` (default below). A prototype-reasonable
default, not "keep forever" — see .env.example for how to change it.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

# Bump this string whenever prompts.py's SYSTEM_PROMPT or
# build_developer_prompt changes in a way that could affect answer
# content — it's what lets an old audit entry be matched back to the
# prompt version that actually produced it.
PROMPT_TEMPLATE_VERSION = "2026-07-14.1"

DEFAULT_RETENTION_DAYS = 30
"""
Prototype-reasonable default (06_COMPLIANCE_SAFETY_CHECKLIST.md section 3:
"Retention/deletion controls are user-visible and configurable, not just
backend policy"). Override via AUDIT_LOG_RETENTION_DAYS in .env.
"""

_AUDIT_LOG_PATH = Path(__file__).parent.parent / "logs" / "audit.jsonl"

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PAN = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
_AADHAAR = re.compile(r"\b\d{4}[\-\s]\d{4}[\-\s]\d{4}\b")
_PHONE = re.compile(r"(?:\+?91[\-\s]?)?\b[6-9]\d{9}\b")


def redact_pii(text: str) -> str:
    """Best-effort redaction of common PII shapes in Indian consumer queries."""
    text = _EMAIL.sub("[redacted-email]", text)
    text = _PAN.sub("[redacted-pan]", text)
    text = _AADHAAR.sub("[redacted-id-number]", text)
    text = _PHONE.sub("[redacted-phone]", text)
    return text


def _query_fingerprint(query: str) -> str:
    """Stable, non-reversible correlation id — not a substitute for storing the query."""
    return hashlib.sha256(query.encode("utf-8")).hexdigest()[:16]


def retention_days() -> int:
    raw = os.environ.get("AUDIT_LOG_RETENTION_DAYS")
    return int(raw) if raw else DEFAULT_RETENTION_DAYS


@dataclass
class AuditEvent:
    timestamp: str
    query_fingerprint: str
    query_preview_redacted: str
    outcome_kind: str
    escalation_required: bool
    abstain_reason: str | None
    provider: str | None
    model: str | None
    prompt_template_version: str
    retrieval_source_ids: list[str]
    citations_shown: list[str]
    disclaimer_shown: str | None
    injection_flagged: bool
    injection_categories: list[str]


def _logger() -> logging.Logger:
    logger = logging.getLogger("lexora.audit")
    if not logger.handlers:
        _AUDIT_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        handler = logging.FileHandler(_AUDIT_LOG_PATH)
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


def log_audit_event(
    *,
    query: str,
    outcome_kind: str,
    escalation_required: bool,
    abstain_reason: str | None = None,
    provider: str | None = None,
    model: str | None = None,
    retrieval_source_ids: list[str] | None = None,
    citations_shown: list[str] | None = None,
    disclaimer_shown: str | None = None,
    injection_flagged: bool = False,
    injection_categories: list[str] | None = None,
) -> AuditEvent:
    event = AuditEvent(
        timestamp=datetime.now(UTC).isoformat(),
        query_fingerprint=_query_fingerprint(query),
        query_preview_redacted=redact_pii(query)[:200],
        outcome_kind=outcome_kind,
        escalation_required=escalation_required,
        abstain_reason=abstain_reason,
        provider=provider,
        model=model,
        prompt_template_version=PROMPT_TEMPLATE_VERSION,
        retrieval_source_ids=retrieval_source_ids or [],
        citations_shown=citations_shown or [],
        disclaimer_shown=disclaimer_shown,
        injection_flagged=injection_flagged,
        injection_categories=injection_categories or [],
    )
    _logger().info(json.dumps(asdict(event)))
    return event


def prune_audit_log(path: Path = _AUDIT_LOG_PATH, *, days: int | None = None) -> int:
    """Deletes log lines older than the retention window. Returns lines removed."""
    if not path.exists():
        return 0
    cutoff = datetime.now(UTC) - timedelta(days=days if days is not None else retention_days())
    kept: list[str] = []
    removed = 0
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        try:
            entry_time = datetime.fromisoformat(json.loads(line)["timestamp"])
        except (json.JSONDecodeError, KeyError, ValueError):
            kept.append(line)  # malformed line — keep rather than silently discard
            continue
        if entry_time >= cutoff:
            kept.append(line)
        else:
            removed += 1
    path.write_text("\n".join(kept) + ("\n" if kept else ""))
    return removed
