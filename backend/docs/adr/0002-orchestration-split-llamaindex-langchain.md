# ADR-002: Orchestration split — LlamaIndex (ingestion/retrieval) + LangChain/LangGraph (agent/generation)

**Status:** Resolved (locked prior to this phase; documented here for the rebuilt repo)
**Date:** 2026-07-11

## Context

Lexora needs two distinct kinds of orchestration: (1) ingestion and retrieval
— parsing India Code Acts, chunking with legal-specific annotation, indexing,
hybrid search — and (2) an agent/generation layer that takes retrieved
context, produces a structured answer object, and runs the mandatory
quote-and-cite validation gate before anything reaches the user. This is a
legal-information product where a hallucinated citation is a compliance
incident, not a quality bug (see `docs/project-context/06_COMPLIANCE_SAFETY_CHECKLIST.md`
on the Supreme Court's Feb 2026 sanctions over fabricated AI citations) — so
the generation layer specifically needs explicit, auditable tool-calling
rather than a black-box agent loop.

## Decision

Split orchestration by concern:

- **LlamaIndex** for ingestion and retrieval — its retrieval-pipeline
  ergonomics (loaders, chunking strategies, index construction, hybrid query
  engines) are a better fit for the ingestion/retrieval side specifically.
- **LangChain / LangGraph** for the agent/generation layer — explicit graph-
  based tool-calling gives an auditable, inspectable execution path from
  "retrieved sources" to "structured answer object," which the
  citation-validation gate depends on. LangGraph's explicit state machine is
  preferred over a more autonomous agent loop for exactly this
  audit-reproducibility reason.

## Consequences

- Two libraries in the dependency tree instead of one, with a real seam
  between them (retrieval output → generation input) that must stay
  contract-shaped. Mitigated by the UI-first approach already taken: the
  answer-object schema (`04_ANSWER_SCHEMA_AND_PROMPTS.md`) is already locked
  from the frontend build, so the generation layer has a fixed target.
- Each library is used for what it's best at rather than forcing one
  framework to do both jobs adequately.
- Explicit tool-calling in the generation graph makes the quote-and-cite
  validation step a first-class, inspectable node — not something buried
  inside an opaque agent's reasoning trace.

## Alternatives considered

- **LlamaIndex only, end-to-end** — its agent/query-engine abstractions can
  do generation too, but are less oriented toward explicit multi-step
  tool-calling graphs than LangGraph; would make the citation-validation
  gate harder to audit as a distinct step.
- **LangChain only, end-to-end** — capable, but its ingestion/retrieval
  ergonomics are less purpose-built than LlamaIndex's for the chunking/
  annotation-heavy Indian-statute ingestion work in Phase 5.
- **A single custom orchestration layer (no framework)** — rejected as
  premature engineering investment for a solo $0-budget prototype; both
  chosen libraries are free and open-source, so there's no budget reason to
  avoid them.

## Scope note

Neither library's actual usage is implemented yet — this ADR and the
environment (Phase 4) come before ingestion (Phase 5), retrieval (Phase 6),
and generation (Phase 7) build against it. No retrieval or generation code is
added in this phase.
