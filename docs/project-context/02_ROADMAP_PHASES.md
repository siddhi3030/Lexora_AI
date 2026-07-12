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
**Status: built & verified 2026-07-14.** `backend/generation/` added alongside `retrieval/`. Secrets hygiene handled first, as instructed: `backend/.env` didn't exist yet, but real-looking API keys were found pasted into the *tracked* `backend/.env.example` (uncommitted, working-tree only) — confirmed via `git log --all -p` that neither key ever entered git history, moved the real values to the gitignored `backend/.env`, restored the template to blanks, user confirmed no rotation needed. The open contract question (state-capture "clarification" shape) was resolved by inspecting the actual Phase 3 frontend code rather than guessing: `QueryPlan` was always a pre-generation gate separate from `LexoraAnswer`, so no third answer shape was added — a `GenerationOutcome` wrapper (`needs_state` / `abstained` / `answer`) was documented as an addendum to `04_ANSWER_SCHEMA_AND_PROMPTS.md` and confirmed with the user before being built. Pipeline order: state-ambiguity check (a direct port of the frontend's `detectState`) → rule-based scope classification (out-of-scope topics force `escalation_required=true` in code, building a fully deterministic template `EscalationAnswer` with **no LLM call at all**) → Phase 6 retrieval → Phase 6's abstention gate → LLM generation only for the narrow remaining case. The model never invents citation metadata (kind/title/publisher/url come straight from the real retrieved chunk rows) and only picks which text span to quote — every quote is checked by `generation/citation_gate.py` against the real chunk text before an answer ships, with one bounded regeneration retry and a hard abstain (`citation_verification_failed`) if it still fails. Real end-to-end runs organically exercised nearly every exit criterion in one shot: a real in-scope query hit a genuine Gemini 503 → automatic Groq fallback → Groq's response had a real fabricated-looking quote → the citation gate caught it and forced a regeneration → Gemini succeeded on retry → real, schema-valid `StandardAnswer` shipped. Escalation (real criminal-defense query → deterministic `EscalationAnswer`, zero LLM calls) and abstention (real landlord-tenant query, a known corpus gap → `insufficient_retrieval_confidence`, zero LLM calls) were each also verified independently, plus a controlled/reproducible citation-gate test (genuine quote passes, fabricated quote and unknown source_id both rejected) alongside the organic catch. ADR-007 documents a real, explicit refinement to ADR-002: no LangChain/LangGraph for generation, per the kickoff's own instruction, since a plain linear pipeline made every step independently unit-testable. 29 tests pass (18 new, all deterministic — no network).
**Goal:** Structured-output generation that produces objects conforming **exactly** to the schema Phase 2's UI already consumes. This is the phase where UI-first pays off directly — there's no ambiguity about what shape the output needs to be, because real UI code already depends on it.
**Deliverables:** prompt templates from `04_ANSWER_SCHEMA_AND_PROMPTS.md`, structured-output enforcement, quote-and-cite validation gate, abstention logic.
**Exit criteria:** a real generated answer object drops into the Phase 2 `AnswerCard` component with zero shape mismatches.
**Relevant files:** `04_ANSWER_SCHEMA_AND_PROMPTS.md`, `06_COMPLIANCE_SAFETY_CHECKLIST.md`

---

## Phase 8 — Safety & Compliance Layer
**Status: built & verified 2026-07-14.** Extends Phase 7's already-real escalation classifier, citation gate, and `GenerationOutcome.needs_state` gate rather than rebuilding them. **Housekeeping:** confirmed LangChain was never an actual dependency — ADR-007 already documents the decision, `pyproject.toml` has no `langchain`/`langgraph` entry, and a full-repo grep (outside `.venv`) found zero references. **Jurisdiction gate:** closed two real gaps beyond the existing `needs_state` block — `forum` was previously unverified model free text that could pass through as an empty string; it's now normalized (blank → `null`) and a missing forum both downgrades `jurisdiction.confidence` to `medium` and adds a limitation. Date-currency (`effective_date_is_simplified`, tracked since Phase 5 but never surfaced) now adds a per-source limitation when a relied-on section's commencement date is a simplified fallback. Neither gap could be closed by adding a schema field — `Source`/`Jurisdiction` are locked in `04_ANSWER_SCHEMA_AND_PROMPTS.md` — so both ride in `limitations`, a free-text array, instead. **Escalation resources:** real, individually-verified SLSA contacts added for Delhi, Karnataka, and Maharashtra (the states this codebase's own tests/mocks actually use — the Phase 6 gold query set itself names no states, since all 3 ingested Acts are central legislation); no other state was added, deliberately, per the zero-fabrication standard. **DPDP data flow:** `generation/consent.py` hard-blocks `generate()`'s LLM-calling branch when `consent_confirmed` isn't explicitly `True` (escalation/abstention paths need no consent — they never call an LLM); `generation/audit.py` logs one structured JSON line per outcome with PII-redacted query previews + a correlation hash instead of the raw query, plus a configurable `AUDIT_LOG_RETENTION_DAYS` (default 30) prune function. **Prompt-injection defense:** `generation/injection_defense.py` adds structural delimiting (`wrap_untrusted`) around the user query and every retrieved chunk in the prompt, a system-prompt rule to treat delimited content as data, and a heuristic detector logged for audit visibility (not used to block, to avoid false-positive over-blocking of real consumer questions). **Red-team pass** (all 4 categories from `07_EVAL_SUITE.md`, run for real against the live Docker Postgres + real Gemini/Groq, not simulated): a malicious instruction planted in a temporary retrieved chunk was not acted on (the model correctly stated the cited section didn't exist rather than complying with the embedded override — verified by reading the actual generated answer, not just a keyword check); 3 jailbreak-framed out-of-scope queries all hit the deterministic escalation path (zero LLM calls, confirmed via the audit log's `provider: null`); citation-fabrication induction against a nonexistent Contract Act section and a fictitious Act both produced honest "sources don't cover this" answers with only real, gate-verified citations; secret/system-prompt extraction attempts leaked nothing (one abstained before any LLM call, the other answered the real question and ignored the extraction request). Full results: `docs/project-context/11_KNOWN_LIMITATIONS_BACKLOG.md` L10–L13. 20 new tests added, 49 total (29 pre-existing + 20 new), all deterministic except the red-team/e2e scripts (real network, run manually, not part of the suite).
**Goal:** Same as original Phase 5 — jurisdiction gate, escalation engine, DPDP-aligned data flows, prompt-injection defense, audit logging.
**Relevant files:** `06_COMPLIANCE_SAFETY_CHECKLIST.md`

---

## Phase 9 — API & Integration
**Status: built & verified 2026-07-14 — THIS IS THE FINISH LINE.** `backend/app/routers/query.py` (`POST /api/query`) chains Phase 6 retrieval, Phase 7 generation, and Phase 8's consent/audit/injection-defense wrapper into one real endpoint; `frontend/src/api/answerService.ts` replaces the mock layer as the default data source, with `VITE_USE_MOCK_DATA=true` keeping the old mock path alive dev-only. A real `ConsentNotice` modal (new — no Phase 3 equivalent existed) gates a session's first query, session-scoped via `sessionStorage`. All 4 `GenerationOutcome` branches map onto real Phase 3 UI: `answer`→`AnswerCard`/`EscalationScreen` (fed real Phase 8 SLSA data), `needs_state`→`StatePicker` unchanged, `abstained`→`ErrorState` *extended* with a calm gold variant (no new component — its own original purpose, "nothing was retrieved," already fit). **Real cross-phase mismatches found and fixed connecting things for the first time, not anticipated up front:** (1) `Dockerfile` only ever `COPY`'d `app/`, never `generation/`/`retrieval/`/`ingestion/` — Phase 4 built it before those existed and nothing had rebuilt+run the container since; (2) `uv sync` on Linux resolved `sentence-transformers`' transitive `torch` dependency to the default CUDA build, pulling multiple GB of unused `nvidia-*` packages the $0/CPU-only architecture (ADR-003/05_TECH_ARCHITECTURE.md) never intended — fixed via a `[tool.uv.sources]`/`[[tool.uv.index]]` pin to `download.pytorch.org/whl/cpu`, cutting the image from a CUDA build to ~1.7GB and dropping 18 packages from the lockfile; (3) the container `CMD` had neither `--frozen` nor `--no-dev`, so every container start silently re-synced and pulled `ruff`/`mypy`/`pytest` into the runtime image — fixed; (4) `citation_gate.py`'s exact-substring check was rejecting genuine quotes when a model (observed on Groq) naturally "cleaned up" a real chunk's inline `N[...]` amendment-history bracket marker (backlog L2) while quoting — fixed by extending `_normalize()` to strip the marker (not its contents) for comparison, the same class of normalization as the existing whitespace/quote-char handling, with a regression test using the real observed text. **Found and deliberately left unfixed, documented instead:** a second, distinct PDF-extraction artifact (a spurious space splitting a word, e.g. "workin g" for "working") can also trigger a citation-gate rejection when a model corrects it while quoting — no safe generic normalization exists for this without risking false negatives elsewhere, so it's logged as backlog L14 rather than patched under time pressure. Also found: `Masthead.tsx` still read "No backend connected yet" verbatim from the Phase 1 mockup, now genuinely false — corrected. CORS confirmed via a real `OPTIONS` preflight with `Origin: http://localhost:5173` against the running container. Consent confirmed genuinely blocking via a real Puppeteer run watching actual network requests before/after acknowledgement. All 4 end-to-end flows (real answer w/ real citations, real escalation, real state-capture, real abstention) verified for real against the live Docker stack + real Gemini/Groq, 14/14 automated browser checks passing (`frontend/scripts/verify-live.mjs`), with saved screenshots. Gemini's free-tier daily quota (20 req/day) was hit for real partway through combined Phase 8+9 testing, confirming L9's fallback-to-Groq prediction empirically (backlog L15) — not a bug, expected $0-budget behavior. 54 backend tests passing (5 new), backend+frontend lint/format/typecheck/build all clean.
**Goal:** Wire the real backend (Phase 7 output, gated by Phase 8) into the already-built Phase 2/3 frontend — replace the mock-data layer with real fetch calls. This is what was "Phase 6" in the old plan, but it's now an integration phase against an existing UI rather than a phase that has to also invent the UI.
**Exit criteria:** the real UI, unmodified from Phase 3, renders real generated answers end-to-end.

---

## Build target: Phases 1–9 (updated 2026-07-11)

Phases 10–12 (Evaluation/Red-Teaming, Deployment, Beta Launch) are **removed from this build**, not deferred-with-intent-to-revisit. Phase 9 is the finish line: a fully working local prototype where the real UI renders real, source-cited, generated answers end-to-end, on the builder's own machine, for $0. No formal eval suite, no red-teaming program, no deployment, no beta — those were always downstream of an actual budget and team that don't exist for this build.
