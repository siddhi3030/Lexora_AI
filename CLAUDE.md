# Lexora — Claude Code Project Memory

Jurisdiction-aware AI legal information assistant for India, consumer self-serve v1. Read the relevant file in `docs/project-context/` before touching a given area — this file is a summary, not the source of truth.

## Non-negotiables

- Jurisdiction: India only. Users: consumers only, v1. RAG-first — every substantive answer must cite a real retrieved source; never generate a citation from parametric memory.
- Citation verification is a hard blocking gate. The Supreme Court of India has publicly sanctioned fabricated AI-generated citations in filings (Feb 2026). See `docs/project-context/06_COMPLIANCE_SAFETY_CHECKLIST.md`.
- **Budget: $0 end-to-end, no exceptions.** No paid APIs, no cloud hosting/spend of any kind. LLM generation = free-tier hosted APIs (Gemini primary via Google AI Studio, Groq as fast/fallback). Embeddings + reranker = local, open-source, CPU-friendly models only. Deployment = local Docker Compose only — never suggest, scaffold, or configure cloud hosting. Full rationale in `docs/project-context/05_TECH_ARCHITECTURE.md`.
- Work in phases per `docs/project-context/02_ROADMAP_PHASES.md`. Don't build ahead of the current phase (e.g. no retrieval/embedding logic while still in the ingestion phase).
- Never let scope drift toward unsupervised legal advice or out-of-scope practice areas (family, immigration, tax, bankruptcy, criminal defense). Flag it if a request pushes that way.

## Current state (keep this section updated — this is what "resume" reads first)

- **Roadmap restarted UI-first as of 2026-07-11** (`docs/project-context/02_ROADMAP_PHASES.md`, v2). The old backend-first Phase 1/2 code is discarded/archived, not being built on. Core product decisions (India, consumer, $0 budget, launch scope) are unchanged.
- **Frontend stack: React + Vite (TypeScript)**, chosen 2026-07-11.
- **Phase 1 (Frontend Foundation & Design System) built 2026-07-11** — `frontend/` has the Vite+React+TS scaffold, CSS-custom-property design tokens (`frontend/src/styles/tokens.css`), masthead layout + react-router skeleton, ESLint+Prettier, and a verified pre-commit hook (`.githooks/pre-commit`). **Open:** `lexora_ui_concept_v1.html` was missing from disk when the phase ran, so token *values* (not structure) are provisional and the masthead's side-by-side match is unverified — reconcile `tokens.css` against the mockup's `<style>` block when the user provides the file.
- **Phase 2 (Core Answer Experience, mock data) built & verified 2026-07-11** — `types/answer.ts` mirrors the answer schema exactly (snake_case fields are the contract; compile-time enforcement proven by typo test); `QueryInput` + composed `AnswerCard` (badge, source cards w/ seal, confidence meter, limitations, next-step buttons, risk-tiered disclaimer, minimal escalation notice); 3 keyword-routed mock scenarios all visually verified, plus loading/empty states. `/?q=…` auto-submits (dev/screenshot trigger). Next up: **Phase 3 — Extended UI Flows & Polish**.
- `04_ANSWER_SCHEMA_AND_PROMPTS.md` is unchanged from the old plan and is now the mock-data contract Phase 2's UI will be built against — treat its schema as authoritative when typing mock data.
- Full open-item list: `docs/project-context/11_KNOWN_LIMITATIONS_BACKLOG.md`.

## Working conventions

- Produce real, run code — don't mark something done on the strength of it looking correct. Actually execute it and show the output.
- If you hit a genuine ambiguity not resolved in `docs/project-context/`, ask rather than guessing — especially anything touching the answer schema, citation handling, or scope boundaries.
- Update `docs/project-context/02_ROADMAP_PHASES.md`'s checkboxes and this file's "Current state" section at the end of any phase-level work, so the next session (or the user's Claude.ai project chat) can resume accurately.
