# Lexora — Build Roadmap (UI-First, v2)

**Supersedes the original backend-first roadmap as of 2026-07-11.** The old version built architecture → data → retrieval → generation → API → UI, in that order. This version builds the full consumer UI first, against mock data, then builds the backend to match the contract the UI already defined.

**What did NOT change:** jurisdiction (India), users (consumers), launch scope, $0 budget, and — critically — the reasoning behind the backend ADRs already worked out before (LlamaIndex+LangChain/LangGraph split, no cloud hosting, Gemini+Groq free-tier LLM generation, local open-source embeddings/reranker). That analysis doesn't need redoing in Phase 4 just because the old code was discarded. `04_ANSWER_SCHEMA_AND_PROMPTS.md` is unchanged and now plays a double role: it's the shape of the mock data the UI is built against (Phase 2) *and* the shape the real backend must eventually produce (Phase 7) — that contract-first property is the actual payoff of building UI-first.

**Continuity rule:** update memory's phase tracker and this file's checkboxes at the end of every phase.

---

## Phase 1 — Frontend Foundation & Design System
**Status: built 2026-07-11 — done except mockup reconciliation.** `lexora_ui_concept_v1.html` was not on disk when the phase ran; token *values* are provisional (system/structure final) pending the file — see `11_KNOWN_LIMITATIONS_BACKLOG.md` action item 1.
**Goal:** A real React+Vite codebase implementing the visual language validated in `lexora_ui_concept_v1.html` (the approved mockup: cool paper background, deep indigo ink, turmeric-gold accent, teal "verified seal" motif, Zilla Slab/Inter/IBM Plex Mono).
**Deliverables:**
- [x] Vite + React (TypeScript) scaffold (`frontend/`)
- [x] Design tokens as CSS variables (`frontend/src/styles/tokens.css`) — ⚠ values provisional until reconciled against the mockup
- [x] Base layout (masthead + `AppLayout`), routing skeleton (react-router, single route)
- [x] ESLint + Prettier, pre-commit hook (`.githooks/pre-commit`), README
**Exit criteria:** `npm run dev` runs clean with no errors; the page renders using the real design tokens (not inline styles); lint passes.
**Relevant files:** `05_TECH_ARCHITECTURE.md` (frontend stack entry), `lexora_ui_concept_v1.html` (visual spec)
**Relevant skills:** `frontend-design` (re-check it when translating the mockup into a real token system)
**Relevant Claude app:** Claude Code (VS Code) — fast iterative visual work, not a batch Cowork task.

---

## Phase 2 — Core Answer Experience (mock data)
**Status: built & verified 2026-07-11.** All three mock scenarios (deposit / consumer-refund / escalation) visually checked; compile-time schema enforcement proven with a deliberate field-typo test. Escalation UI is the minimal Phase 2 path — the dedicated screen is Phase 3.
**Goal:** The actual query → sourced-answer flow as real, reusable, typed components — driven by mock data, not a live backend.
**Deliverables:**
- [x] `QueryInput` component (controlled, disabled while loading, hint text)
- [x] `AnswerCard` composed of `JurisdictionBadge`, `SourceCard`, `ConfidenceMeter`, `LimitationsList`, `NextSteps`, `DisclaimerFooter` (risk-tiered), minimal `EscalationNotice`
- [x] Typed mock-data layer: `types/answer.ts` mirrors the schema exactly (snake_case, no `any`, unions for confidence/risk/kind); 3 mock answers via keyword-routed `answerService`
- [x] Loading and empty states (empty state = scope-setting intro + example chips that trigger each scenario)
**Exit criteria:** submitting a query renders a fully populated answer card from mock data, matching the schema field-for-field; TypeScript enforces the schema shape at compile time.
**Relevant files:** `04_ANSWER_SCHEMA_AND_PROMPTS.md`
**Relevant Claude app:** Claude Code (VS Code).

---

## Phase 3 — Extended UI Flows & Polish
**Status: built & verified 2026-07-11.** Fidelity check ran first (mockup arrived on disk mid-phase): systematic drift from Phases 1–2 found and fixed — tokens now mirror the mockup's `:root` verbatim. All six flow deliverables built; escalation screen renders the real `EscalationAnswer` union from the updated schema doc; headless interaction suite (`npm run verify:ui`) covers clicks, keyboard nav, focus visibility, escalation-copy checks, and 375px. Open judgment calls logged in `11_KNOWN_LIMITATIONS_BACKLOG.md` (items 2–4).
**Goal:** Round out the experience beyond the single happy-path screen.
**Deliverables:**
- Jurisdiction/state capture flow for ambiguous queries
- Source detail expansion
- "Draft letter" download UI (can be visually complete but functionally stubbed until Phase 9)
- Escalation / DLSA-referral screen for high-risk mock queries
- Error and network-failure states
- Responsive layout down to mobile width
- Accessibility pass: keyboard nav, visible focus states, screen-reader labels
**Exit criteria:** a non-technical tester can complete the full flow — including a mock high-risk query that triggers escalation, not just the happy path — without assistance; accessibility audit has no critical findings; usable at mobile width.
**Relevant plugins/skills:** `design:accessibility-review`, `design:ux-copy` (escalation/error copy is high-stakes here), `design:design-critique`
**Relevant Claude app:** Claude Design for exploration, Claude Code for implementation.

---

## Phase 4 — Backend Architecture & Environment Setup
**Status: built & verified 2026-07-11.** `backend/` added as a sibling to `frontend/`; all 4 ADRs written as resolved decisions. Verified for real on this machine: `docker compose up` brought up FastAPI + Postgres/pgvector, `GET /health` returned 200 from the running container, pgvector 0.8.5 confirmed live via `pg_extension`, CORS checked three ways against the real Vite origin (browser fetch, curl with the real origin, curl with a bogus origin to confirm rejection), and pre-commit verified to actually block two real violations (unused import, then an unformatted file) before a clean commit landed. **Not verified: CI running green on a real push** — the repo has no git remote configured, so the workflow exists but has never executed; see backlog action item 5. Frontend re-confirmed unmodified (lint/typecheck/build all pass).
**Goal:** Stand up the repo, dev environment, and architecture decisions as code — same goal as the original Phase 1, rebuilt from scratch since the old code was discarded, but **not re-deciding what's already decided** (see the note at the top of this file).
**Deliverables:**
- FastAPI app skeleton, `pyproject.toml`, Docker Compose (Postgres+pgvector), pre-commit, lint/format config
- ADRs: retrieval store (Postgres+pgvector, same as before), orchestration split (LlamaIndex retrieval / LangChain-LangGraph agent layer, same as before), LLM vendor (Gemini primary + Groq fallback, local embeddings/reranker, same as before), hosting (N/A/deferred, same as before) — write these as fresh documents, but the reasoning is a restatement, not new analysis
- CI skeleton, health-check endpoint
**Exit criteria:** `docker compose up` actually works (verify locally, don't rely on a sandbox proxy); health-check returns 200; CI runs green on a real push; all 4 ADRs present.
**Relevant files:** `05_TECH_ARCHITECTURE.md`
**Relevant plugins/skills:** `engineering:architecture`, `engineering:system-design`
**Relevant Claude app:** Claude Code.

---

## Phase 5 — Data Layer: India Source Ingestion Pipeline
**Status: built & verified 2026-07-12.** `backend/ingestion/` added alongside the Phase 4 app. All three Acts ingested end-to-end into the real Phase 4 Postgres and confirmed by direct query: Indian Contract Act 1872 (193/193 sections, 218 chunks), Payment of Wages Act 1936 (31/31, 73 chunks), Consumer Protection Act 2019 (107/107, 281 chunks) — 572 chunks total, zero missing sections on any Act. Both carried-forward lessons from the discarded first attempt were hit for real and fixed: the Contract Act's true section count (193 non-omitted, out of 268 total incl. two lettered sections and 75 marked repealed) was confirmed from the Act's own "ARRANGEMENT OF SECTIONS" table, not assumed — and the parser initially recovered only 113/193 before two real formatting quirks were found and fixed (zero-space-after-period, and bare footnote digits glued directly onto section numbers with no bracket, e.g. `1151.` for section 151). The Payment of Wages Act's punctuation-tolerance lesson is covered by a dedicated unit test (its real PDF happened to use consistent em-dash terminators, so the *risk* was real even though this specific source didn't trigger it). De-dup verified two ways (repeat `ingest` run, then two `refresh` runs) with zero duplicate/growth in row counts each time. Persistence verified via a full `docker compose down` + `up` (not just a process restart) — all 3 documents and 572 chunks survived via the named volume. **Known limitation:** effective_date is doc-level and flagged `is_simplified=True` for 2 of 3 Acts, since real per-provision commencement notification dates weren't confirmable from the ingested text itself (see backlog). Embeddings column exists, unpopulated — Phase 6 territory.
**Goal:** Same as the original Phase 2 — India Code central Acts, section-aware parsing, chunked+annotated records in Postgres. Rebuild from scratch; the source map and scope decisions don't change.
**Deliverables/exit criteria:** unchanged from the original plan — see the archived kickoff prompt (`10_PHASE2_COWORK_KICKOFF_PROMPT.md`) for the level of detail to reuse; target the same three Acts (Consumer Protection Act 2019, Indian Contract Act 1872, Payment of Wages Act 1936), and this time get full raw-text acquisition before declaring an Act "ingested."
**Relevant files:** `03_INDIA_SOURCE_MAP.md`, `06_COMPLIANCE_SAFETY_CHECKLIST.md`
**Relevant Claude app:** Claude Code or Cowork.

---

## Phase 6 — Retrieval Layer: Hybrid Search
**Goal:** Same as original Phase 3 — pgvector dense + Postgres full-text lexical + rerank, local open-source reranker per the $0 budget constraint.
**Relevant files:** `05_TECH_ARCHITECTURE.md`, `07_EVAL_SUITE.md`

---

## Phase 7 — Generation Layer: RAG Answer Engine
**Goal:** Structured-output generation that produces objects conforming **exactly** to the schema Phase 2's UI already consumes. This is the phase where UI-first pays off directly — there's no ambiguity about what shape the output needs to be, because real UI code already depends on it.
**Deliverables:** prompt templates from `04_ANSWER_SCHEMA_AND_PROMPTS.md`, structured-output enforcement, quote-and-cite validation gate, abstention logic.
**Exit criteria:** a real generated answer object drops into the Phase 2 `AnswerCard` component with zero shape mismatches.
**Relevant files:** `04_ANSWER_SCHEMA_AND_PROMPTS.md`, `06_COMPLIANCE_SAFETY_CHECKLIST.md`

---

## Phase 8 — Safety & Compliance Layer
**Goal:** Same as original Phase 5 — jurisdiction gate, escalation engine, DPDP-aligned data flows, prompt-injection defense, audit logging.
**Relevant files:** `06_COMPLIANCE_SAFETY_CHECKLIST.md`

---

## Phase 9 — API & Integration
**Goal:** Wire the real backend (Phase 7 output, gated by Phase 8) into the already-built Phase 2/3 frontend — replace the mock-data layer with real fetch calls. This is what was "Phase 6" in the old plan, but it's now an integration phase against an existing UI rather than a phase that has to also invent the UI.
**Exit criteria:** the real UI, unmodified from Phase 3, renders real generated answers end-to-end.

---

## Phase 10 — Evaluation, Red-Teaming & QA
**Goal:** Same as original Phase 8. LegalBench-style eval suite, citation precision/coverage, safe-refusal rate, jurisdiction accuracy.
**Relevant files:** `07_EVAL_SUITE.md`, `06_COMPLIANCE_SAFETY_CHECKLIST.md`

---

## Phase 11 — Deployment, Observability & Ops ⏸ DEFERRED (no budget)
## Phase 12 — Private Beta Launch & Maintenance Loops ⏸ DEFERRED (no budget)

Both unchanged from the original plan in content — deferred until there's a budget, per `05_TECH_ARCHITECTURE.md`'s budget constraint section.
