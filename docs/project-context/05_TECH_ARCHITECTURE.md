# Tech Architecture — Decisions & Rationale

Reference for Phase 1/4 (setup), Phase 6 (retrieval), Phase 9 (API/integration — the final build phase). **Roadmap is now UI-first (v2), scoped to Phases 1–9 — see `02_ROADMAP_PHASES.md`.**

## Stack (locked)

| Layer | Choice | Rationale |
|---|---|---|
| Frontend | **React + Vite (TypeScript)** | Chosen 2026-07-11. More structure than plain HTML/JS, room to grow into a real SPA, without Next.js's heavier setup (no SSR need for a client-rendered consumer app hitting a FastAPI backend). |
| Language/framework | Python + FastAPI | Team preference; strong async support for I/O-bound RAG calls; native fit with LangChain/LlamaIndex ecosystem |
| Orchestration | LangChain and/or LlamaIndex | Both support structured outputs and tool use; pick LlamaIndex if the priority is retrieval-pipeline ergonomics, LangChain if the priority is broader agent/tool orchestration — many teams use LlamaIndex for ingestion/retrieval and LangChain for the agent/orchestration layer on top. Decide in Phase 1's ADR once the ingestion pipeline shape (Phase 2) is clearer. |
| Retrieval store (v1) | PostgreSQL + pgvector + Postgres full-text (lexical) | Fewest moving parts for first private beta; one transactional system with ACID semantics, joins, and vector similarity together |
| Retrieval store (graduate to, if needed) | OpenSearch (search-quality-dominant path) or Qdrant/Milvus + search gateway (scale/multitenancy-dominant path) | Only if corpus size or search quality becomes the bottleneck — don't pre-optimize |
| Reranking | Cross-encoder reranker, **open-source and local only** (e.g., a BGE-family reranker via sentence-transformers) | Legal text is exact-term-heavy (section numbers, case citations) — pure dense retrieval underperforms. Must be local/free per the $0 budget constraint — no paid rerank APIs (e.g. Cohere Rerank). |
| LLM/embeddings | **Generation:** free-tier hosted APIs behind a vendor-agnostic abstraction — Google Gemini API (primary, via Google AI Studio) + Groq (fast/fallback for cheap tasks like classification/routing). **Embeddings:** local, open-source, CPU-friendly (e.g. sentence-transformers/BGE) | Keeps the $0 budget while getting frontier-class generation quality; local embeddings avoid burning free-tier quota on bulk indexing and keep ingested legal text off third-party servers during that step. Provider-abstraction layer required — free tiers change without notice, so swapping providers must be a config change, not a rewrite. |
| Deployment | **Local only, via Docker Compose.** No cloud target — hosting is out of scope until there's a budget (see ADR-004) | Project constraint: $0 end-to-end, no deployment needed. Prototype goal = Phases 1–8 running on the builder's own machine. |
| Observability | OpenTelemetry-compatible tracing + metrics | Needed for the audit-reproducibility requirement, not optional for a legal product |

## Hybrid retrieval design

1. Lexical (Postgres full-text or a dedicated inverted index) for exact-term matches: section numbers, rule numbers, case citations, court names, agency acronyms.
2. Dense retrieval (pgvector) for semantic/paraphrase matches.
3. Merge + rerank the combined candidate set before passing to generation.
4. Hard abstention threshold: if top-reranked results don't clear a minimum relevance/confidence bar, the system must abstain or ask clarifying questions rather than generate from weak retrieval.

## Data flow (high level)

```
Official India sources (India Code, eCourts-derived, state gazettes)
        │
        ▼
Source-specific ingestion (section-aware / court-metadata-aware parsers)
        │
        ▼
Chunking + annotation (jurisdiction, source_type, citation, effective_date, practice_areas, risk_tags)
        │
        ▼
Indexing: lexical index + pgvector embeddings
        │
        ▼
Query time: hybrid retrieval → rerank → abstention check
        │
        ▼
Structured generation (schema-conformant, tool-use enforced)
        │
        ▼
Quote-and-cite validation (reject/flag ungrounded claims)
        │
        ▼
Answer object (see 04_ANSWER_SCHEMA_AND_PROMPTS.md) → API → Frontend
```

## Fine-tuning policy

Conservative by default, per the source report: use the base LLM for reasoning/drafting; fine-tune small domain models only for narrow, stable subtasks — classification, issue spotting, citation extraction, clause classification, answer-risk scoring. Never fine-tune toward "being a lawyer" end-to-end.

## Security/privacy baseline (build in from Phase 1, not bolted on later)

- Encryption in transit and at rest
- Tenancy isolation (even pre-multi-tenant, design the schema as if it's coming)
- Secrets management (no secrets in repo/env files committed to git)
- Prompt-injection defense + output validation
- DLP scanning on uploads (consumer users will upload documents/photos of notices)
- Configurable retention/deletion — required for DPDP Act alignment, see `06_COMPLIANCE_SAFETY_CHECKLIST.md`

## Budget constraint: $0 end-to-end (added 2026-07-10)

The user has a hard $0 budget for this build, and does not need or want deployment/hosting — the goal is a **fully working local prototype**, not a hosted beta. This is a locked project constraint, not a temporary cost-cutting measure, and it resolves two of the open ADRs below directly:

- **ADR-004 (hosting): resolved as N/A / deferred.** Docker Compose on the builder's own machine is the entire "deployment" story for now. Don't stand up any cloud infrastructure. Revisit this ADR only when there's an actual budget and a reason to deploy (e.g. real beta users).
- **ADR-003 (LLM vendor): resolved as free-tier hosted for generation, local open-source for embeddings/reranker** — see the stack table above for specifics.
- **Scope consequence:** Phase 9 (Deployment, Observability & Ops) and Phase 10 (Private Beta Launch) are **deferred, not part of the current build target**. See `02_ROADMAP_PHASES.md`. The prototype is complete when Phase 8 (Evaluation) is done.
- **Risk to manage:** free LLM tiers are rate-limited and can change quietly (models get deprecated, quotas shrink). Fine for a solo local prototype; not something to build a real product's uptime on later without revisiting.

## Open ADRs to finalize in Phase 1

- [x] LangChain vs. LlamaIndex vs. both — **resolved:** LlamaIndex for ingestion/retrieval, LangChain/LangGraph for the agent/generation layer (ADR-002, confirmed 2026-07-10). **Refined in Phase 7 (ADR-007, 2026-07-12):** generation actually uses direct Gemini/Groq provider calls, not LangChain/LangGraph — audit-reproducibility on the citation-validation path won out over agent-framework convenience, consistent with the reasoning ADR-002 was confirmed under in the first place. LlamaIndex for retrieval is unaffected.
- [ ] Specific reranker model/vendor — open-source/local is locked (see budget constraint above); exact model choice deferred to Phase 3
- [x] Hosting target — **resolved: N/A, local-only, deferred** (see budget constraint above)
- [x] LLM vendor(s) for generation and embeddings — **resolved:** Gemini (primary) + Groq (fast/fallback) for generation, local open-source for embeddings/reranker (see budget constraint above)
