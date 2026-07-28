# Drift Report — `00_FEATURE_INVENTORY.md` vs. `docs/project-context/*.md`

Produced by diffing the code-derived inventory (Stage 1) against every file currently in `docs/project-context/`: `01_PROJECT_BRIEF.md`, `02_ROADMAP_PHASES.md`, `03_INDIA_SOURCE_MAP.md`, `04_ANSWER_SCHEMA_AND_PROMPTS.md`, `05_TECH_ARCHITECTURE.md`, `06_COMPLIANCE_SAFETY_CHECKLIST.md`, `07_EVAL_SUITE.md`, `10_PHASE2_COWORK_KICKOFF_PROMPT.md`, `11_KNOWN_LIMITATIONS_BACKLOG.md`, `13_PHASE1_UI_CLAUDE_CODE_PROMPT.md`, `21_PHASE9_INTEGRATION_CLAUDE_CODE_PROMPT.md`. No doc has been edited yet — this is analysis only, per the Stage 2 instruction to stop here.

---

## 1. In code, not in docs

Each entry states what exists in code with no real prior documentation, and answers the four required safety-relevance questions.

### 1.1 Multi-turn conversation / follow-up questions ("Feature #4")

`app/routers/conversations.py`, `conversations/{repository,context,db_models}.py`, `frontend/src/components/answer/FollowupThread.tsx`. Fully shipped, tested (`test_conversation_context.py`, `test_conversation_isolation.py`), reachable from `HomePage.tsx` for any logged-in user with a real (non-mock) answer on screen.

`CLAUDE.md`'s "Current state" narrative jumps from Phase 9 straight to Feature #5 — Feature #4 is never mentioned there, in `02_ROADMAP_PHASES.md`, or in any numbered doc. The *only* place it's documented at all is in the code's own docstrings and commit-message-style comments (which repeatedly say "Feature #4" as if referring to something already defined elsewhere — it isn't, anywhere in `docs/project-context/`).

- **Citation gate:** Does not bypass it — `submit_followup()` calls the same `generate()` as `/api/query`, with the same citation-gate-verified path. `conversation_context` is explicitly documented (`generation/pipeline.py`) as prose-only, never a source of quotes.
- **Jurisdiction/consent/escalation gates:** Not bypassed — same `generate()` call, same `consent_confirmed` field, same rule-based scope classifier.
- **Document isolation:** N/A directly, but conversations get the *same* RLS treatment as documents (`accounts/rls.py`'s `_RLS_TABLES` includes `conversations`/`conversation_messages`), and `test_conversation_isolation.py` exists specifically to verify this.
- **Language:** `conversation_context` is built from stored `ConversationMessage.content` (raw query text / raw `GenerationOutcome` JSON) — if a user asked a prior turn in Hindi, `_summarize_assistant_content()` (`conversations/context.py:16`) summarizes the *English* answer fields (`summary`), since `generate()` only ever stores the outcome it already produced. Not a safety issue, just worth knowing this context-building path was never explicitly reasoned about for the Hindi feature the way the query/scan paths were.

### 1.2 Whole-app login wall (`AppLayout.tsx`)

Every route under `/` (i.e. everything except `/scan`) is gated behind a mandatory login screen, confirmed by the component's own comment: *"Login required for any part of the app — a deliberate reversal of Feature #5's original design (public search stayed open)."* No doc anywhere describes this reversal — every existing doc's description of Feature #5 (`CLAUDE.md`, presumably `02_ROADMAP_PHASES.md`) describes logged-out users as still able to search publicly.

- **Citation/jurisdiction/consent/escalation gates:** Not touched — this is a frontend routing decision only. `app/deps.py:64`'s own docstring confirms the backend's `/api/query` still works for anonymous callers; the gate is UI-only.
- **Document isolation:** Not touched.
- **Language:** Not touched.
- This is the single highest-priority item in this whole report for Stage 3, because it's a **product-level reversal**, not a technical addition — it changes who can use the app at all, and no doc says so. See §3 (Contradictions) for the exact quote this contradicts.

### 1.3 Hindi / multilingual support (Feature #9 Phase A + B)

Fully real — see `00_FEATURE_INVENTORY.md` §5 for the complete breakdown. Not documented in any numbered `docs/project-context/` file at all (only in `CLAUDE.md`'s "Current state" bullets, which aren't part of the numbered doc set the user asked to reconcile against, and aren't reflected in `04_ANSWER_SCHEMA_AND_PROMPTS.md`, `05_TECH_ARCHITECTURE.md`, or `06_COMPLIANCE_SAFETY_CHECKLIST.md` at all).

- **Citation gate:** Verified safe by reading the code directly — the gate only ever runs against English text (query translated to English *before* retrieval/generation; `quoted_passage`/`title` are structurally never touched by the display-translation step). This is a real positive finding, not a gap, but it needs to be *written down* somewhere, because right now the only evidence it's true is the code itself.
- **Jurisdiction/consent gates:** Consent is checked before translation runs (translation is itself a third-party call) — real, correct, undocumented in the numbered docs.
- **Escalation:** **Real gap, confirmed in code** — `generation/escalation.py`'s messages and SLSA resource contact info are never translated. A Hindi-preferring user who gets escalated sees 100% English safety/escalation text, with nothing telling them so. This is exactly the kind of thing `06_COMPLIANCE_SAFETY_CHECKLIST.md`'s UPL-posture section should account for and currently doesn't (that file doesn't mention language at all).
- **Document isolation:** N/A.

### 1.4 Multilingual Document Scan (Feature #9 Phase B)

Real Tesseract `eng+hin` OCR, real translation gating, same non-negotiable citation-preservation rule as 1.3. Same "not in any numbered doc" gap as 1.3.

### 1.5 Corpus expansion — 5 new sources + state-jurisdiction retrieval filter

Fully real (this session's own work) — `ingestion/sources.py`, `retrieval/pipeline.py`'s `state` parameter, `generation/pipeline.py`'s `_CODE_ON_WAGES_ROLLOUT_LIMITATION`. `CLAUDE.md` and `02_ROADMAP_PHASES.md` were updated for this at the end of that same work, so it's *not* undocumented there — but it postdates every numbered doc except those two, so `03_INDIA_SOURCE_MAP.md`'s "Ingested sources" table is the only numbered doc current for it (also updated same session). Listed here for completeness/cross-reference, not as a new gap.

- **Citation gate:** Not bypassed — same `hybrid_search()`/`verify_quotes()` path as every other source.
- **Jurisdiction gate:** This *is* the jurisdiction gate's first real test — a state-scoped document (Delhi Shops Act) now exists, and `retrieval/pipeline.py`'s new `state` parameter is what prevents it surfacing for the wrong state. Real, tested (`test_retrieval_state_filter.py`).
- **Document isolation:** N/A (public corpus, not personal documents).

### 1.6 Draft-letter template preview is non-functional, and every other `next_steps` button does nothing

`frontend/src/components/answer/{NextSteps,DraftLetterModal}.tsx`. Not a new finding exactly (`CLAUDE.md`'s Phase 3 description does call this "non-functional by design"), but no doc mentions that this is *still* true after Phase 9/Feature #5-#9 all shipped, nor that literally every other next-step pill button has zero click handler. Included here because a reader of `01_PROJECT_BRIEF.md`'s "First-draft documents (demand letters, notices) generated from templates, not freeform" product goal would reasonably assume this now works, given how much has shipped since Phase 3.

- Not safety-relevant on its own (it's inert, not a fabrication risk) — but the template's hardcoded content (a landlord-tenant security-deposit letter, complete with "Rent Court" reference) is worth flagging under §3, since landlord-tenant has zero ingested source and would abstain if actually asked about via `/api/query`.

### 1.7 CI does not run the retrieval eval suite, has no red-team gate, and has no database service at all

`.github/workflows/backend-ci.yml` runs `ruff check`, `ruff format --check`, `mypy app` (only the `app/` subdirectory, not `generation/`/`retrieval/`/`ingestion/`/`scan/`/`accounts/`/`conversations/`/`services/`), and `pytest -q` — with **no Postgres service defined at all**. A large fraction of the real test suite (`test_accounts_repository.py`, `test_document_isolation.py`, `test_conversation_isolation.py`, `test_retrieval_state_filter.py`, `test_pipeline_language.py`'s live DB test, and others) needs a real database connection and would fail in this CI environment as configured. `07_EVAL_SUITE.md`'s "CI gating" section (safe-refusal rate, citation precision/coverage, red-team findings) is not wired into this workflow at all — none of those are automated anywhere.

- **Safety-relevant:** yes, indirectly — this means none of the safety-critical gates (citation, escalation, injection defense) are actually protected by CI the way `07_EVAL_SUITE.md` describes as the plan. A future change that broke one of them would only be caught by someone manually running pytest locally, exactly as this project has been doing all along (not a new risk introduced by this finding, but worth being honest that the "CI gating" plan was never actually built).

### 1.8 `GET /api/coverage`, `accounts/migrations.py`, the entire `ingestion/` package's orchestration layer, and `retrieval/{eval,gold_queries,dense,lexical,fusion,embeddings}.py` have zero automated test coverage

Listed in full in `00_FEATURE_INVENTORY.md` §8. Not safety-relevant for `coverage.py`/`migrations.py` (read-only/schema-only). For the retrieval/ingestion machinery, this *is* worth flagging: the citation gate's guarantees depend on retrieval returning the right `chunk_text` for the right `source_id`, and none of `dense.py`/`lexical.py`/`fusion.py` have a unit test proving that in isolation (only indirectly, through live-DB integration tests of the whole `hybrid_search()` pipeline).

### 1.9 Frontend has no unit test framework at all

`package.json` has no `test` script and no test runner dependency (no Jest/Vitest/Testing Library). All frontend verification is `tsc -b` (typecheck), `eslint` (lint), and a set of ad hoc Puppeteer scripts under `frontend/scripts/` that were run manually and are not part of any CI or repeatable test suite. No doc claims otherwise, but `06_COMPLIANCE_SAFETY_CHECKLIST.md`'s evaluation-gate language implies a level of automated verification that doesn't exist on the frontend side at all.

---

## 2. In docs, not in code (claimed but unimplemented/removed)

### 2.1 LlamaIndex

`05_TECH_ARCHITECTURE.md` line 10-11 and line 77 both state LlamaIndex is the resolved choice "for ingestion/retrieval" (ADR-002). **Zero references anywhere in `backend/`** — confirmed via `grep -rn "llama_index\|llamaindex\|LlamaIndex"` across every `.py`/`.toml` file, zero hits. `pyproject.toml`'s dependency list has no LlamaIndex entry at all. Ingestion (`ingestion/statute_parser.py`, `rules_parser.py`) and retrieval (`retrieval/pipeline.py`, `dense.py`, `lexical.py`, `fusion.py`) are all hand-written, dependency-light Python — no orchestration framework of any kind. ADR-0007 documents dropping LangChain/LangGraph for *generation* specifically; nothing anywhere documents that LlamaIndex was also dropped for ingestion/retrieval, but it plainly was (or never actually adopted).

### 2.2 LangChain (partially already known, worth restating precisely)

`01_PROJECT_BRIEF.md` line 20 still lists "LangChain / LlamaIndex" as the locked orchestration choice with no caveat. `05_TECH_ARCHITECTURE.md` is more current (documents ADR-007's reversal for generation) but still frames LlamaIndex as live. Zero LangChain in `pyproject.toml` or any `.py` file.

### 2.3 OpenTelemetry

`05_TECH_ARCHITECTURE.md` line 17 lists "OpenTelemetry-compatible tracing + metrics" as the observability stack. Zero references anywhere in code — confirmed via grep. The actual observability story is `generation/audit.py`'s structured JSON-lines log, which is real but is not OpenTelemetry-compatible tracing in any sense (no spans, no trace IDs, no metrics export).

### 2.4 DLP (data loss prevention) scanning on uploads

`05_TECH_ARCHITECTURE.md` line 63 and `06_COMPLIANCE_SAFETY_CHECKLIST.md` line 35 (under "Sensitive information disclosure") both list DLP scanning on uploads as a control. Zero implementation anywhere — confirmed via grep for "DLP"/"data loss prevention" across all Python files, zero hits, and confirmed by reading `accounts/chunker.py`'s `extract_text()` and both upload routes (`app/routers/documents.py:147`, `app/routers/scan.py:48`) directly: neither does any content scanning beyond a MIME-type allowlist and a 10MB size cap.

### 2.5 "Rate limiting at the API layer" (general)

`06_COMPLIANCE_SAFETY_CHECKLIST.md` line 41 (under "Unbounded consumption") reads simply "Rate limiting at the API layer (Phase 6)." In reality, exactly **one** route (`POST /api/scan-document`) is rate-limited (`app/ratelimit.py`, `rate_limit_scan_document`, 5 requests / 10 minutes, process-local, in-memory). Every other route — including `/api/query`, which reaches a paid-quota-adjacent free-tier LLM call on every request — has no rate limiting at all.

### 2.6 CI gating on eval/red-team metrics

`07_EVAL_SUITE.md`'s "CI gating" section describes safe-refusal rate, citation precision/coverage, and red-team findings as CI gates. None of this exists in `.github/workflows/backend-ci.yml` (see §1.7). `retrieval/eval.py` is a real, working script — it is just never invoked by CI.

### 2.7 A 20-50-query-per-practice-area gold set

`07_EVAL_SUITE.md` line 28 calls for "20–50 real or realistic consumer questions" per in-scope practice area. The actual gold set (`retrieval/gold_queries.py`) has 36 queries total across 6 practice areas (~6/area average) — real and genuinely useful, but roughly an order of magnitude short of the documented target.

### 2.8 `backend/docs/adr/0008-user-accounts-document-isolation.md`

Referenced by name in `accounts/db_models.py:9` as the source of Feature #5's isolation design rationale. **The file does not exist** — confirmed via `ls backend/docs/adr/`, which only goes up to `0007-generation-no-langchain-wrapper.md`. Every other ADR reference in the codebase (ADR-003, 004, 005, 006) points to a file that's actually there; this is the only dangling one.

### 2.9 `ingestion/freshness_check` as a documented cron-driven job

`10_PHASE2_COWORK_KICKOFF_PROMPT.md` (a superseded, pre-reset historical artifact — see §3) describes a `python -m ingestion.freshness_check` command with "a documented local cron example." The real equivalent is `ingestion/cli.py`'s `refresh` command, which works, but no cron entry or scheduling documentation exists anywhere in the repo — confirmed by `ingestion/cli.py`'s own docstring, which says "the command a cron entry should call (see backend/README.md for the example)" — worth double-checking `backend/README.md` actually contains that example before Stage 3 assumes it doesn't; not independently re-verified in this pass.

---

## 3. Contradictions (docs say X, code does Y)

### 3.1 Feature #5's "public search stays open" vs. the real login wall

The single clearest, most safety-adjacent contradiction in this report. Every description of Feature #5 in the doc set frames it as *additive*: logged-out users keep the exact same public query experience they always had, and login only gates the *new* personal-document features. The real `AppLayout.tsx` blocks 100% of the app (everything except the anonymous `/scan` route) behind a mandatory login screen — its own comment calls this "a deliberate reversal." Whoever/whatever session made this change never updated any doc to reflect it. This is a product-scope decision, not a bug, but as written today the doc set actively misdescribes how the shipped product behaves.

### 3.2 Orchestration stack: LangChain/LlamaIndex (docs) vs. hand-written direct provider calls (code)

`01_PROJECT_BRIEF.md` and (partially) `05_TECH_ARCHITECTURE.md` describe the orchestration layer as LangChain and/or LlamaIndex. The real `generation/`, `retrieval/`, and `ingestion/` packages use neither — direct Gemini/Groq SDK calls (`generation/providers.py`), hand-written retrieval fusion (`retrieval/fusion.py`), hand-written section-anchoring parsers (`ingestion/statute_parser.py`). ADR-0007 documents *part* of this (generation specifically); nothing documents the rest.

### 3.3 `05_TECH_ARCHITECTURE.md`'s own internal contradiction about what phase the project is in

Line 3 says "Roadmap is now UI-first (v2), scoped to Phases 1–9 — see `02_ROADMAP_PHASES.md`." Line 72 says "Phase 9 (Deployment, Observability & Ops) and Phase 10 (Private Beta Launch) are deferred... The prototype is complete when Phase 8 (Evaluation) is done" — describing an entirely different, older phase-numbering scheme (in the actual v2 roadmap, Phase 9 is "API & Integration," not "Deployment, Observability & Ops," and there is no separate "Phase 8: Evaluation" phase — Phase 8 is "Safety & Compliance Layer"). This file was updated at the top for the v2 reset but never fully reconciled below.

### 3.4 `04_ANSWER_SCHEMA_AND_PROMPTS.md`'s illustrative "Maharashtra Rent Control Act" example vs. reality

Used as the worked example for `jurisdiction`, `next_steps`, and the chunk-annotation schema throughout the file (e.g. line 25: `"title": "[State] Rent Control Act, relevant section"`; line 196: `"citation": "Maharashtra Rent Control Act, [section]"`). No such Act has ever been ingested — landlord-tenant is explicitly out of scope everywhere else in the doc set (`03_INDIA_SOURCE_MAP.md`, `CLAUDE.md`, `ingestion/sources.py`'s own docstring: *"Landlord-tenant is deliberately absent: it's state-law territory with no central Act"*). This example is clearly meant as illustrative-only, but it is confirmed, concretely, to have caused real confusion once already: this session's own corpus-expansion work initially proceeded on the belief that "the existing Maharashtra Rent Control Act precedent" was real ingested content, and had to backtrack after checking `ingestion/sources.py` directly and finding no such Act. Worth a one-line disclaimer in the doc itself, not just a lesson learned in chat scrollback.

### 3.5 `jurisdiction` field format: `"IN-MH"` (docs' examples) vs. bare state names (real code)

`04_ANSWER_SCHEMA_AND_PROMPTS.md`'s risk-classifier example (line 179) and chunk-annotation example (line 194) both use an ISO-3166-2-style hyphenated code, `"IN-MH"`. The real `Jurisdiction.state` field (answer schema) and `Document.jurisdiction` field (ingestion schema) both always use the bare state name string exactly as `generation/state.py::detect_state()` returns it (e.g. `"Maharashtra"`, `"Delhi"`) — confirmed directly in `generation/pipeline.py`, `generation/escalation.py`, and this session's own `ingestion/sources.py` additions (`jurisdiction="Delhi"`, not `"IN-DL"`). Minor/cosmetic, not safety-relevant, but worth fixing so a future contributor doesn't implement the wrong format from the doc's own example.

### 3.6 `01_PROJECT_BRIEF.md` still lists landlord-tenant as in-scope for v1 with no caveat

Line 15's scope table lists "landlord-tenant" alongside consumer protection/employment/contract/small-claims as in-scope v1 practice areas, with no forward pointer to the fact that it was later, deliberately excluded for lack of a central Act. Every other doc that touches this topic (`03_INDIA_SOURCE_MAP.md`, `CLAUDE.md`, code comments) already states the exclusion clearly — this is the one place it was never walked back.

### 3.7 `06_COMPLIANCE_SAFETY_CHECKLIST.md` is 100% unchecked boxes despite most items being real, shipped, and tested

Every checkbox in the file (`[ ]`) is still unchecked, including items that are unambiguously done and verified elsewhere in the doc set — e.g. "Citation verification is a hard blocking gate" (real: `generation/citation_gate.py`, `test_citation_gate.py`), "Consent capture is explicit, itemized, and separate from general terms of service" (real: `generation/consent.py`, `accounts/consent.py`, both tested). This isn't a contradiction of fact so much as a stale presentation that would mislead anyone skimming this file into thinking none of it has been addressed.

### 3.8 Historical kickoff prompts (`10_`, `13_`, `21_`) describe a superseded plan, self-consistently acknowledged elsewhere but not in the files themselves

`10_PHASE2_COWORK_KICKOFF_PROMPT.md` describes the discarded backend-first Phase 1/2 plan `CLAUDE.md` says was thrown away on 2026-07-11. `21_PHASE9_INTEGRATION_CLAUDE_CODE_PROMPT.md` states outright "THIS IS THE LAST PLANNED PHASE... Phases 10+ don't exist in this plan," which `CLAUDE.md` has since clearly and repeatedly superseded (Features #3 through #9 and the corpus expansion all postdate it). Not actionable contradictions requiring a fix — `CLAUDE.md` already reconciles this — but worth a one-line "superseded, kept for historical reference" header on each of these three files so a future reader (or a fresh Claude session) doesn't mistake them for current instructions.

---

## Summary for terminal / going into Stage 3

- **9 in-code-not-in-docs items**, the most important being: Feature #4 (conversations) entirely undocumented; the login-wall reversal; Hindi/multilingual support undocumented in any numbered doc (though real and safety-sound on the citation-gate question, with one confirmed real gap — escalation copy stays English); CI has no DB service and doesn't gate on anything `07_EVAL_SUITE.md` says it should.
- **9 in-docs-not-in-code items**, the most important being: LlamaIndex and LangChain both fully absent despite being the documented orchestration choice; OpenTelemetry and DLP scanning both fully absent despite being documented controls; rate limiting exists on exactly one route, not "the API layer."
- **8 contradictions**, the most important being: the public-search-stays-open vs. login-wall reversal (§3.1); the LangChain/LlamaIndex vs. hand-written-code mismatch (§3.2, overlaps §2.1/§2.2); `05_TECH_ARCHITECTURE.md`'s internal self-contradiction about which phase is current (§3.3).
- Nothing in this report requires walking back a non-negotiable (citation verification, jurisdiction gate, escalation, DPDP consent all check out as real, correctly-gated, and — per the explicit safety questions this stage required — not bypassed by anything newly found). The one real safety-relevant *gap* (not a bypass) is §1.3: escalation copy is never translated, so a Hindi-preferring user who gets escalated silently receives English-only safety text.

Waiting for go-ahead before Stage 3.
