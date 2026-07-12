# Lexora — Build Roadmap (UI-First, v2)

**Supersedes the original backend-first roadmap as of 2026-07-11.** The old version built architecture → data → retrieval → generation → API → UI, in that order. This version builds the full consumer UI first, against mock data, then builds the backend to match the contract the UI already defined.

**What did NOT change:** jurisdiction (India), users (consumers), launch scope, $0 budget, and — critically — the reasoning behind the backend ADRs already worked out before (LlamaIndex+LangChain/LangGraph split, no cloud hosting, Gemini+Groq free-tier LLM generation, local open-source embeddings/reranker). That analysis doesn't need redoing in Phase 4 just because the old code was discarded. `04_ANSWER_SCHEMA_AND_PROMPTS.md` is unchanged and now plays a double role: it's the shape of the mock data the UI is built against (Phase 2) *and* the shape the real backend must eventually produce (Phase 7) — that contract-first property is the actual payoff of building UI-first.

**Continuity rule:** update memory's phase tracker and this file's checkboxes at the end of every phase.

---

## Phase 1 — Frontend Foundation & Design System
**Goal:** A real React+Vite codebase implementing the visual language validated in `lexora_ui_concept_v1.html` (the approved mockup: cool paper background, deep indigo ink, turmeric-gold accent, teal "verified seal" motif, Zilla Slab/Inter/IBM Plex Mono).
**Deliverables:**
- Vite + React (TypeScript) scaffold
- Design tokens as CSS variables or Tailwind config, matching the mockup exactly — not reinterpreted
- Base layout, routing skeleton (single route is fine for now)
- ESLint + Prettier, pre-commit hooks, README
**Exit criteria:** `npm run dev` runs clean with no errors; the page renders using the real design tokens (not inline styles); lint passes.
**Relevant files:** `05_TECH_ARCHITECTURE.md` (frontend stack entry), `lexora_ui_concept_v1.html` (visual spec)
**Relevant skills:** `frontend-design` (re-check it when translating the mockup into a real token system)
**Relevant Claude app:** Claude Code (VS Code) — fast iterative visual work, not a batch Cowork task.

---

## Phase 2 — Core Answer Experience (mock data)
**Goal:** The actual query → sourced-answer flow as real, reusable, typed components — driven by mock data, not a live backend.
**Deliverables:**
- `QueryInput` component
- `AnswerCard` component: jurisdiction badge, summary, source cards with the seal icon, confidence meter, limitations, next-step buttons, disclaimer
- A typed mock-data layer implementing the `04_ANSWER_SCHEMA_AND_PROMPTS.md` schema as TypeScript interfaces — this typing is what makes real backend integration in Phase 9 a drop-in, not a rewrite
- Loading and empty states
**Exit criteria:** submitting a query renders a fully populated answer card from mock data, matching the schema field-for-field; TypeScript enforces the schema shape at compile time.
**Relevant files:** `04_ANSWER_SCHEMA_AND_PROMPTS.md`
**Relevant Claude app:** Claude Code (VS Code).

---

## Phase 3 — Extended UI Flows & Polish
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
**Goal:** Same as the original Phase 2 — India Code central Acts, section-aware parsing, chunked+annotated records in Postgres. Rebuild from scratch; the source map and scope decisions don't change.
**Deliverables/exit criteria:** unchanged from the original plan — see the archived kickoff prompt (`10_PHASE2_COWORK_KICKOFF_PROMPT.md`) for the level of detail to reuse; target the same three Acts (Consumer Protection Act 2019, Indian Contract Act 1872, Payment of Wages Act 1936), and this time get full raw-text acquisition before declaring an Act "ingested."
**Relevant files:** `03_INDIA_SOURCE_MAP.md`, `06_COMPLIANCE_SAFETY_CHECKLIST.md`
**Relevant Claude app:** Claude Code or Cowork.

---

## Phase 6 — Retrieval Layer: Hybrid Search
**Status: built & verified 2026-07-13.** `backend/retrieval/` added alongside `ingestion/`. All 587 real chunks embedded (`BAAI/bge-small-en-v1.5`, 384-dim, zero NULLs, confirmed by direct query) — chunk count rose from Phase 5's 572 because fixing a real parser bug this phase (see below) produced more correctly-split sub-section chunks. Dense (pgvector cosine), lexical (Postgres full-text + a citation-exact-match path via the real `section_number`/`subsection_number` columns), RRF fusion, and reranking (`cross-encoder/ms-marco-MiniLM-L-6-v2`) all built and run against the live database. Abstention threshold (`-8.0` raw reranker logit) empirically derived from real relevant-vs-irrelevant score samples on this corpus (ADR-006) and demonstrated triggering on a real out-of-scope query. 21-query India gold set (7 exact-term-heavy) built and eval'd for real: hybrid+rerank scored Recall@5=0.952/MRR=0.815/nDCG@5=0.848 overall, vs. dense-only's 0.667/0.587/0.608 — and on the exact-term-heavy subset specifically, hybrid hit a perfect 1.000/1.000/1.000 against dense-only's 0.429/0.357/0.376, confirming citation-style queries are exactly where dense-only underperforms. **Two real bugs found and fixed while embedding/testing** (not designed in from the start): (1) the cross-encoder reliably under-scored citation-lookup-shaped queries enough to bury an exact section match below unrelated sections after reranking — fixed by treating citation-exact hits as authoritative, bypassing reranking entirely; (2) the Phase 5 parser's footnote/section-boundary disambiguation relied on sequential-number gating alone, which failed when a same-page footnote happened to be numbered exactly the section number the parser was waiting for (footnotes print at page bottoms, ahead of the next page's real heading in linear extraction order) — this silently produced 5 completely empty sections in the Payment of Wages Act; fixed with a negative-lookahead exclusion on footnote-shaped text, locked in with a regression test, and the pipeline was also fixed to delete stale orphaned chunks on re-parse (it previously only upserted, never deleted, so a changed chunking boundary left dead rows behind).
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

## Build target: Phases 1–9 (updated 2026-07-11)

Phases 10–12 (Evaluation/Red-Teaming, Deployment, Beta Launch) are **removed from this build**, not deferred-with-intent-to-revisit. Phase 9 is the finish line: a fully working local prototype where the real UI renders real, source-cited, generated answers end-to-end, on the builder's own machine, for $0. No formal eval suite, no red-teaming program, no deployment, no beta — those were always downstream of an actual budget and team that don't exist for this build.
