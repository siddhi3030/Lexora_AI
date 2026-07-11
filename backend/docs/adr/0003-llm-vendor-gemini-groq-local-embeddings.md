# ADR-003: LLM vendor — Gemini + Groq for generation, local open-source for embeddings/reranking

**Status:** Resolved (locked prior to this phase; documented here for the rebuilt repo)
**Date:** 2026-07-11

## Context

The project has a hard, non-negotiable $0 end-to-end budget (see
`docs/project-context/05_TECH_ARCHITECTURE.md`, "Budget constraint" section,
and `CLAUDE.md`'s non-negotiables). This must cover both LLM generation
(structured answer synthesis, classification/routing) and embeddings
(indexing the ingested legal corpus) + reranking (cross-encoder scoring of
retrieval candidates), without any paid API usage.

## Decision

- **Generation:** free-tier hosted APIs behind a vendor-agnostic abstraction
  — **Google Gemini API** (primary, via Google AI Studio's free tier) with
  **Groq** as a fast/fallback provider for cheap tasks (classification,
  routing, low-stakes generation).
- **Embeddings:** local, open-source, CPU-friendly models (e.g. a
  sentence-transformers/BGE-family model), run on the builder's own machine
  — no hosted embedding API of any kind.
- **Reranking:** local, open-source cross-encoder reranker (BGE-family via
  sentence-transformers), never a paid rerank API (e.g. Cohere Rerank).

A provider-abstraction layer is required for the generation side specifically
— free tiers change quota/availability without notice, so switching
providers must be a config change, not a rewrite.

## Consequences

- Zero recurring cost, satisfying the locked budget constraint with no
  exceptions.
- Embeddings and reranking never leave the builder's machine during ingestion
  — a privacy/DPDP-alignment benefit as a side effect, not just a cost one
  (see `docs/project-context/03_INDIA_SOURCE_MAP.md`'s compliance section).
- Free-tier generation carries real operational risk: rate limits, and
  providers can deprecate models or shrink quotas with little warning. This
  is accepted as reasonable for a solo local prototype — explicitly **not**
  something to build a production uptime story on without revisiting (see
  the tech architecture doc's "Risk to manage" note).
- No embeddings/reranker code is added in this phase — Phase 6 (retrieval
  layer) is where the actual model gets chosen and wired in. This ADR locks
  the vendor category (local/open-source), not the specific model.

## Alternatives considered

- **A single paid LLM vendor (OpenAI, Anthropic, etc.) for generation** —
  rejected outright by the $0 budget constraint; not evaluated further.
- **Hosted embedding APIs** (e.g. OpenAI embeddings, Cohere embed) — rejected
  for the same budget reason, plus the ingestion-privacy benefit of keeping
  legal text local during indexing.
- **A single free-tier provider only (Gemini alone, no fallback)** — rejected
  because free-tier rate limits make a fallback path a reliability
  requirement, not a nice-to-have, at $0 budget.

## Scope note

`.env.example` (this phase) adds placeholders for `GEMINI_API_KEY` and
`GROQ_API_KEY` — never real keys — so the environment is ready when Phase 7
(generation layer) actually calls these providers. No generation code exists
yet.
