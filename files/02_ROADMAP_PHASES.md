# Lexora — Build Roadmap (Phased)

Each phase lists: goal, deliverables, exit criteria (what "done" means, so a new session can verify state), and which context files / plugins / connectors / skills are actually relevant to that phase (Task 7). Don't load everything for every phase — this table tells you what to reach for.

**Continuity rule:** at the end of every phase, Claude updates its memory phase tracker and this file's checkboxes, so a bare "continue" resumes correctly.

---

## Phase 0 — Foundations & Scoping ✅ DONE (2026-07-09)
**Goal:** Resolve blocking ambiguities before any design work.
**Deliverables:** Jurisdiction = India, users = consumers, stack = Python/FastAPI/LangChain. This file set.
**Exit criteria:** All three decisions recorded in memory and `01_PROJECT_BRIEF.md`. ✅
**Relevant:** none further needed — this phase is complete.

---

## Phase 1 — Architecture & Environment Setup
**Goal:** Stand up the repo, dev environment, and core architecture decisions as code/config, not just docs.
**Deliverables:**
- Repo scaffold (FastAPI app skeleton, `pyproject.toml`/`requirements.txt`, Docker Compose with Postgres+pgvector, pre-commit hooks, lint/format config)
- ADRs for: retrieval store choice, orchestration framework choice, embeddings/LLM vendor choice, hosting target
- CI skeleton (lint + test on push)
**Exit criteria:** `docker compose up` brings up API + Postgres/pgvector locally; empty health-check endpoint returns 200; CI runs on a trivial commit.
**Relevant files:** `05_TECH_ARCHITECTURE.md`
**Relevant plugins/skills:** `engineering:architecture` (ADR writing), `engineering:system-design`
**Relevant connectors:** GitHub (repo hosting — no first-party connector available; use Claude Code's native git support or the person's own git CLI), Linear (create the initial epic/issue breakdown for Phases 1–10)
**Relevant Claude app:** Claude Code (desktop or terminal) — this phase is almost entirely hands-on coding.

---

## Phase 2 — Data Layer: India Source Ingestion Pipeline
**Goal:** Build the source-specific ingestion pipeline for India Code + eCourts-supported data, with legal-structure-aware chunking and metadata.
**Deliverables:**
- Ingestion connectors per source type (statute/section-aware parser for India Code; court-opinion parser with court level, citation, date, procedural posture for eCourts-derived data)
- Metadata schema implementation (see annotation schema in the original report, adapted for India: `jurisdiction: "IN"`, state field, `source_type`, `citation`, `effective_date`, `supersedes`, `practice_areas`, `risk_tags`)
- De-duplication + versioning for statute amendments
- A source-freshness re-ingestion job (cron or event-driven)
**Exit criteria:** At least one full pipeline run ingests a real India Code Act end-to-end into chunked, labeled records in Postgres; freshness job re-runs on a schedule without manual intervention.
**Relevant files:** `03_INDIA_SOURCE_MAP.md`, `06_COMPLIANCE_SAFETY_CHECKLIST.md` (data retention rules apply here from day one)
**Relevant plugins/skills:** `engineering:system-design`, `data-analysis` skill (if inspecting/cleaning scraped tabular metadata)
**Relevant connectors:** Google Drive (if legal analysts are staging raw source documents before ingestion), Notion (source-map tracking as sources get added)
**Relevant Claude app:** Claude Code.

---

## Phase 3 — Retrieval Layer: Hybrid Search
**Goal:** Implement hybrid retrieval (lexical + dense + rerank) over the ingested India corpus.
**Deliverables:**
- pgvector dense retrieval + Postgres full-text lexical retrieval
- Reranking step (cross-encoder or LLM-based reranker)
- Retrieval eval harness (Recall@k, MRR, nDCG against a hand-built India gold set)
**Exit criteria:** Retrieval eval harness runs against a labeled query set and reports Recall@k/MRR/nDCG numbers; hybrid retrieval demonstrably outperforms dense-only on the exact-term-heavy India legal queries (section numbers, case citations).
**Relevant files:** `05_TECH_ARCHITECTURE.md`, `07_EVAL_SUITE.md`
**Relevant plugins/skills:** `engineering:testing-strategy`
**Relevant connectors:** none new.
**Relevant Claude app:** Claude Code.

---

## Phase 4 — Generation Layer: RAG Answer Engine
**Goal:** Structured-output generation with mandatory citation grounding, per the answer schema.
**Deliverables:**
- Prompt templates (system + drafting) from `04_ANSWER_SCHEMA_AND_PROMPTS.md`, India-adapted
- Structured-output enforcement (tool-use/schema-conformant generation)
- Quote-and-cite validation step (reject/flag ungrounded claims before they reach the user)
- Abstention logic for out-of-scope or low-confidence queries
**Exit criteria:** A test query in-scope (e.g., landlord-tenant security deposit under an Indian state's law) returns a schema-conformant answer object with real citations traceable to Phase 2 ingested sources; an out-of-scope query (e.g., criminal defense) triggers abstention/escalation, not a generated answer.
**Relevant files:** `04_ANSWER_SCHEMA_AND_PROMPTS.md`, `06_COMPLIANCE_SAFETY_CHECKLIST.md`
**Relevant plugins/skills:** `design:ux-copy` (disclaimer and limitation wording), `engineering:code-review` (review the citation-validation code path specifically — this is the highest-risk code in the product)
**Relevant connectors:** none new.
**Relevant Claude app:** Claude Code.

---

## Phase 5 — Safety & Compliance Layer
**Goal:** Jurisdiction gating, escalation engine, and India-specific compliance controls.
**Deliverables:**
- Jurisdiction gate (blocks substantive answers until country/state/forum/date are captured)
- Escalation engine (routes high-risk matters to "seek licensed counsel" / legal-aid resources, not silent failure)
- DPDP Act–aligned data flows: consent capture, purpose limitation, data minimization, retention/deletion controls
- Prompt-injection defense + output validation (OWASP LLM Top 10 controls)
- Audit-event logging (model version, prompt version, retrieval hits, citations, disclaimer shown)
**Exit criteria:** A red-team pass (prompt injection, jailbreak attempts, requests for out-of-scope legal advice) is logged and produces evidence in `07_EVAL_SUITE.md`'s safety metrics; DPDP-aligned consent/retention flow is demonstrable end to end for at least one data type.
**Relevant files:** `06_COMPLIANCE_SAFETY_CHECKLIST.md`, `04_ANSWER_SCHEMA_AND_PROMPTS.md`
**Relevant plugins/skills:** `engineering:code-review`, `engineering:incident-response` (build the escalation/incident playbook now, not after the first real incident)
**Relevant connectors:** none new.
**Relevant Claude app:** Claude Code.

---

## Phase 6 — API & Product Layer
**Goal:** FastAPI backend exposing guided intake, matter/session state, and the answer API — production-shaped, not a demo endpoint.
**Deliverables:**
- Guided-intake endpoints (jurisdiction capture → issue classification → fact extraction)
- Matter/session persistence
- Answer API returning the schema object from Phase 4
- AuthN/Z, rate limiting, request logging
**Exit criteria:** An end-to-end API call sequence (intake → question → answer) works against a deployed-to-staging instance with auth enforced.
**Relevant files:** `04_ANSWER_SCHEMA_AND_PROMPTS.md`, `05_TECH_ARCHITECTURE.md`
**Relevant plugins/skills:** `engineering:system-design`, `product-management:write-spec` (write the API spec/PRD before building if not already done)
**Relevant connectors:** Linear (track API endpoints as issues), Slack (if a team is now involved, ship notifications on deploy)
**Relevant Claude app:** Claude Code.

---

## Phase 7 — Frontend / Consumer UX
**Goal:** Build the consumer-facing guided flow (web first): landing → jurisdiction/issue capture → answer with citations and next steps.
**Deliverables:**
- Web chat/guided-intake UI consuming the Phase 6 API
- "Show source," "draft letter," "talk to a lawyer" actions surfaced in UI, per the report's recommended flow
- Trust UX elements: jurisdiction badge, source type/date, confidence band, escalation triggers visible to the user
**Exit criteria:** A non-technical test user can complete intake → get a cited answer → download a draft letter without assistance; accessibility pass done.
**Relevant files:** `01_PROJECT_BRIEF.md` (differentiator list), `04_ANSWER_SCHEMA_AND_PROMPTS.md`
**Relevant plugins/skills:** `frontend-design` skill (mandatory before writing UI code), `design:ux-copy`, `design:accessibility-review`, `design:design-critique`
**Relevant connectors:** none new.
**Relevant Claude app:** Claude Design (for prototypes/mockups) and Claude Code (for the real implementation).

---

## Phase 8 — Evaluation, Red-Teaming & QA
**Goal:** Formal eval program beyond "did the answer look okay."
**Deliverables:**
- Offline eval suite seeded from LegalBench/LawBench/LexGLUE-style tasks, extended with India-specific gold tasks
- Citation precision/coverage and quote-grounding-accuracy metrics
- Safe-refusal-rate testing on unsupported/high-risk prompts
- Jurisdiction-accuracy testing (state-level correctness within India)
**Exit criteria:** Eval suite runs in CI and gates prompt/model changes; a dashboard or report shows current scores across all metric categories in `07_EVAL_SUITE.md`.
**Relevant files:** `07_EVAL_SUITE.md`, `06_COMPLIANCE_SAFETY_CHECKLIST.md`
**Relevant plugins/skills:** `engineering:testing-strategy`
**Relevant connectors:** alphaXiv (optional — for pulling LegalBench/RAG-evaluation papers directly during eval design; opt-in, not auto-connected)
**Relevant Claude app:** Claude Code.

---

## Phase 9 — Deployment, Observability & Ops
**Goal:** Serious-software deployment practice.
**Deliverables:**
- Staged environments, CI/CD with eval gates, feature flags, canary releases
- OpenTelemetry-compatible tracing; dashboards for retrieval latency, model latency, refusal rate, override rate, citation click-through
- Deploy checklist and rollback triggers documented
**Exit criteria:** A full deploy to staging → canary → production runs through the documented checklist without manual steps skipped; monitoring dashboard is live.
**Relevant files:** `05_TECH_ARCHITECTURE.md`
**Relevant plugins/skills:** `engineering:deploy-checklist`, `engineering:incident-response`
**Relevant connectors:** Slack (deploy/incident notifications), Linear (deployment tracking)
**Relevant Claude app:** Claude Code.

---

## Phase 10 — Private Beta Launch & Maintenance Loops
**Goal:** Ship the private beta and stand up the three maintenance loops the report calls out.
**Deliverables:**
- Source-freshness loop (re-ingest changed India statutes/regulations/court data, invalidate stale chunks)
- Answer-quality loop (mine failures/corrections into new eval cases)
- Policy loop (update disclaimers, escalation rules, jurisdiction coverage as BCI/court guidance evolves — it's actively changing, see `06_COMPLIANCE_SAFETY_CHECKLIST.md`)
- Beta user onboarding + feedback capture
**Exit criteria:** All three loops run on a schedule with owners assigned; first cohort of beta users onboarded.
**Relevant files:** all of them — this is the operating-state phase.
**Relevant plugins/skills:** `product-management:metrics-review`, `product-management:stakeholder-update`
**Relevant connectors:** Notion (living beta dashboard), Slack, Linear.
**Relevant Claude app:** Cowork (for the ongoing multi-step operational work across research, metrics, and stakeholder updates).

---

## Effort/cost reality check (from source report, unscaled)

The original report estimates **20–30 engineer-months + 6–12 legal-ops months** for an MVP private beta limited to one jurisdiction and two practice clusters, and **$11.5k–$78k/month** assumption-based operating cost range. Lexora's India-only, consumer-only, narrower-scope choice is consistent with that estimate — don't let scope creep back into multi-jurisdiction or multi-user-segment territory before beta validates the beachhead.
