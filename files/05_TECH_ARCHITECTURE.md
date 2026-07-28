# Tech Architecture — Decisions & Rationale

Reference for Phase 1 (setup), Phase 3 (retrieval), Phase 6 (API), Phase 9 (ops).

## Stack (locked)

| Layer | Choice | Rationale |
|---|---|---|
| Language/framework | Python + FastAPI | Team preference; strong async support for I/O-bound RAG calls; native fit with LangChain/LlamaIndex ecosystem |
| Orchestration | LangChain and/or LlamaIndex | Both support structured outputs and tool use; pick LlamaIndex if the priority is retrieval-pipeline ergonomics, LangChain if the priority is broader agent/tool orchestration — many teams use LlamaIndex for ingestion/retrieval and LangChain for the agent/orchestration layer on top. Decide in Phase 1's ADR once the ingestion pipeline shape (Phase 2) is clearer. |
| Retrieval store (v1) | PostgreSQL + pgvector + Postgres full-text (lexical) | Fewest moving parts for first private beta; one transactional system with ACID semantics, joins, and vector similarity together |
| Retrieval store (graduate to, if needed) | OpenSearch (search-quality-dominant path) or Qdrant/Milvus + search gateway (scale/multitenancy-dominant path) | Only if corpus size or search quality becomes the bottleneck — don't pre-optimize |
| Reranking | Cross-encoder reranker (open-source, e.g., a BGE/Cohere-style reranker) or LLM-based rerank pass | Needed because legal text is exact-term-heavy (section numbers, case citations) — pure dense retrieval underperforms |
| LLM/embeddings | Vendor-agnostic via structured-output/tool-use contracts | Keep orchestration layer swappable; don't hardcode to one vendor's SDK idioms in business logic |
| Deployment | Containerized (Docker Compose for dev; move to your chosen cloud's managed container/K8s service for staging/prod) | Standard, portable |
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

## Open ADRs to finalize in Phase 1

- [ ] LangChain vs. LlamaIndex vs. both (see rationale above — decide after Phase 2 pipeline shape is known)
- [ ] Specific reranker model/vendor
- [ ] Hosting target (which cloud, or self-hosted)
- [ ] LLM vendor(s) for generation and embeddings
