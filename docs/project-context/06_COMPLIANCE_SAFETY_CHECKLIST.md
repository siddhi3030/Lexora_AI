# Compliance & Safety Checklist — India, Consumer Product

Reference for Phase 5 (Safety & Compliance Layer) and an ongoing gate for Phases 6–10. Re-verify the regulatory items periodically — this space is moving fast in India in 2026.

## 1. Scope control (do this first, it's the cheapest safeguard)

- [ ] Product scope (in-scope vs. out-of-scope practice areas) enforced in code/routing, not just in prompt text
- [ ] Out-of-scope query → escalation, never a generated substantive answer
- [ ] UI copy matches actual scope — no "ask me anything legal" framing

## 2. Unauthorized practice of law (UPL) posture

- [ ] Every substantive answer carries a disclaimer calibrated to risk level (see tiering in `04_ANSWER_SCHEMA_AND_PROMPTS.md`)
- [ ] No feature frames model output as "your legal advice" — always "legal information"
- [ ] Drafting features are template/variable-driven, not freeform generation from a blank prompt
- [ ] **Citation verification is a hard blocking gate.** As of Feb 2026 the Supreme Court of India has publicly flagged multiple instances of fabricated AI-generated case citations in filings (e.g., a bench under CJI Surya Kant called out a non-existent "Mercy v. Mankind" citation); the Bombay High Court has imposed costs over similar fabrications. Every citation Lexora surfaces must trace to a retrieved source from the ingestion pipeline — never generate a citation from parametric memory.
- [ ] Bar Council of India has issued **no formal AI guidance** as of mid-2026 (unlike the ABA's Opinion 512 or the Bar Council of England & Wales's updated guidance) — don't wait for it. Build to the ABA/England-and-Wales standard (verification, transparency, confidentiality) as the de facto bar until BCI issues its own.

## 3. Data protection — DPDP Act 2023 + DPDP Rules 2025

- [ ] Consent capture is explicit, itemized, and separate from general terms of service
- [ ] Purpose limitation: collected data is scoped to what's needed for the legal-information/drafting task
- [ ] Data minimization in schema design (don't collect fields "just in case")
- [ ] Breach notification process defined: Data Protection Board + affected users, with a 72-hour-to-detailed-report expectation once the relevant provisions are in force
- [ ] Retention/deletion controls are user-visible and configurable, not just backend policy
- [ ] Grievance-resolution process defined (DPDP Rules require resolution within a reasonable period, no later than 90 days)
- [ ] Track the phased enforcement timeline: Phase 1 (Data Protection Board established) — already in force since 13 Nov 2025; Phase 2 (Consent Manager framework) — 13 Nov 2026; full enforcement (core Data Fiduciary obligations) — 13 May 2027. Treat 2026 as the implementation/testing window, not a "later" problem.
- [ ] If Lexora ever processes data as a Data Fiduciary handling uploaded client documents at volume, re-check Significant Data Fiduciary thresholds (subject to possible timeline compression per Jan 2026 MeitY proposal) — flag this for legal review before scaling uploads.

## 4. AI-specific security — OWASP LLM Top 10 mapping

| Risk | Lexora control |
|---|---|
| Prompt injection | Input sanitization + output validation before any tool-use/action step; treat retrieved document content as untrusted for instruction-following purposes |
| Sensitive information disclosure | **DLP scanning on uploads — not implemented** (corrected 2026-07-28; see `11_KNOWN_LIMITATIONS_BACKLOG.md`). Upload routes only enforce a MIME-type allowlist and a 10MB size cap, no content scanning. No training on customer content by default (true — no fine-tuning pipeline of any kind exists). |
| Data/model poisoning | Source-ingestion provenance tracking (Phase 2 metadata schema); only ingest from the vetted source map in `03_INDIA_SOURCE_MAP.md` |
| Improper output handling | Structured-output schema enforcement (Phase 4) before any downstream use |
| Excessive agency | Drafting stays template/variable-driven; no autonomous filing or submission actions |
| Vector/embedding weaknesses | Access controls on the retrieval store; tenancy isolation |
| Misinformation | Quote-and-cite validation gate; abstention logic; source hierarchy scoring |
| Unbounded consumption | **Rate limiting exists on exactly one route, not "the API layer" generally** (corrected 2026-07-28; see `11_KNOWN_LIMITATIONS_BACKLOG.md`). `app/ratelimit.py`'s `rate_limit_scan_document` (5 requests/10 min, process-local, in-memory) applies only to `POST /api/scan-document` — the route that's reachable with no login. Every other route, including `/api/query` (which reaches a free-tier LLM on every request), has no rate limiting at all. |

## 5. Governance framing

- NIST AI RMF as the management spine (design → development → use → evaluation lifecycle)
- MeitY's India AI Governance Guidelines (Nov 2025, non-binding "light-touch" model, seven principles) as the India-specific governance reference — useful framing, not a compliance requirement
- Watch the Digital India Act (expected IT Act overhaul, still in draft-discussion stage) and the AI (Ethics and Accountability) Bill, 2025 (Private Member's Bill, not enacted) — neither is binding yet but both signal direction of travel

## 6. Evaluation gates before any prompt/model rollout (ties to `07_EVAL_SUITE.md`)

- [ ] Safe-refusal rate on unsupported/high-risk prompts meets threshold
- [ ] Citation precision/coverage meets threshold
- [ ] Jurisdiction/state-accuracy meets threshold
- [ ] Prompt-injection red-team pass with no critical findings open

**Correction (2026-07-28, doc-vs-code reconciliation pass):** these four gates are *specified* here and in `07_EVAL_SUITE.md`, but **none of them are enforced in CI.** `.github/workflows/backend-ci.yml` runs `ruff check`, `ruff format --check`, `mypy app` (only the `app/` subdirectory — not `generation/`/`retrieval/`/`ingestion/`/`scan/`/`accounts/`/`conversations/`/`services/`), and `pytest -q`, with **no Postgres service defined at all** — a large share of the real test suite needs a live database connection and would fail in this CI environment as configured. `retrieval/eval.py` (the real, working retrieval-quality harness) and any red-team pass are run manually, never invoked by CI. A prompt or model change that regressed one of the four gates above would only be caught by someone remembering to run the relevant script by hand. Tracked in `11_KNOWN_LIMITATIONS_BACKLOG.md`.

## 7. Review cadence

This file should be re-reviewed at least quarterly, and immediately on any of: BCI issuing formal AI guidance, a new DPDP Rules provision being notified, or a new Supreme Court/High Court ruling on AI-generated content in filings.
