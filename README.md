<div align="center">

# Lexora

**A jurisdiction-aware, citation-verified RAG system for Indian legal information**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](backend/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.x-3178C6?logo=typescript&logoColor=white)](frontend/)
[![FastAPI](https://img.shields.io/badge/FastAPI-async_API-009688?logo=fastapi&logoColor=white)](backend/app/)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=white)](frontend/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-pgvector-4169E1?logo=postgresql&logoColor=white)](backend/db/)
[![License](https://img.shields.io/badge/budget-%240%20end--to--end-informational)](docs/project-context/05_TECH_ARCHITECTURE.md)

</div>

---

Lexora answers plain-language consumer legal questions for India — contract disputes, employment/wage issues, consumer protection — by retrieving and citing real statute text, never generating from parametric memory. Every claim traces to a source; every source is checked against a real citation before it ships.

Built end to end (data ingestion → hybrid retrieval → grounded generation → safety layer → full-stack app) as a fully self-contained, $0-infrastructure system: free-tier LLM APIs, locally-run embedding/reranking models, and a local Postgres+pgvector store — no cloud spend anywhere in the stack.

## Why this project

Most RAG demos stop at "retrieve and summarize." Lexora is built around the failure modes that actually matter in a legal-information product:

- **Fabricated citations are treated as a hard failure, not a quality issue.** Every quote a model produces is checked as an exact, normalized substring of the real retrieved text before an answer ships — a bounded retry, then an honest abstention, never a best-effort guess.
- **Retrieval strategy is chosen with evidence, not assumption.** A 21-query gold set shows hybrid (dense + lexical + citation-exact match, fused and reranked) beating dense-only retrieval across the board — and on exact-citation-style queries ("Section 15(3) of the Wages Act"), hybrid hits a perfect 1.000 Recall@5/MRR/nDCG@5 against dense-only's 0.43/0.36/0.38.
- **Safety is enforced in code, not prompted for.** Scope/escalation decisions, consent gating before any third-party LLM call, and PII-redacted structured audit logging are deterministic pipeline steps — never left to a model's judgment.
- **Every architectural decision is written down and justified** as a real ADR, including the ones that changed mid-build when reality disagreed with the plan.

## How it works

```
 User query
     │
     ▼
 State / jurisdiction check ──── ambiguous ──▶ clarify state before continuing
     │ resolved
     ▼
 Rule-based scope classifier ─── out of scope ──▶ deterministic escalation
     │ in scope                                    (free legal aid resources,
     ▼                                              zero LLM calls)
 Hybrid retrieval
   dense (pgvector cosine) + lexical (full-text + exact citation lookup)
   → Reciprocal Rank Fusion → cross-encoder rerank
     │
     ▼
 Confidence gate ──── low confidence ──▶ honest abstention (no guess)
     │ confident
     ▼
 Consent gate (DPDP) ──▶ LLM generation (Gemini, Groq fallback)
     │
     ▼
 Citation verification gate ── quote not found in source ──▶ bounded retry → abstain
     │ verified
     ▼
 Structured, source-cited answer + audit log entry
```

## Highlights

| Area | What's real |
|---|---|
| **Retrieval** | Hybrid dense + lexical + citation-exact search, RRF fusion, cross-encoder reranking, an empirically-derived abstention threshold — evaluated against a hand-built gold query set, not asserted |
| **Generation** | Gemini primary / Groq fallback behind a provider-agnostic interface; structured-output enforcement; the model never invents citation metadata — only the retrieval pipeline supplies it |
| **Anti-hallucination** | A normalized exact-substring citation gate rejects any quote that isn't verifiably real, with a bounded regeneration retry before the system abstains |
| **Safety & compliance** | DPDP-aligned consent gating, PII-redacted structured audit logs with a configurable retention window, prompt-injection defenses (structural delimiting + heuristic detection), rule-based scope enforcement that a model can't override |
| **Data pipeline** | Section-aware statute parsing (Chapter → Part → Section → Sub-section) of real government PDFs, hash-based dedup, document versioning |
| **Engineering discipline** | 50+ automated tests, strict typing end to end (mypy `--strict`, TypeScript strict mode), linting/formatting gated by pre-commit hooks, 7 written ADRs for every major architecture decision |

## Tech stack

**Backend** — Python 3.12, FastAPI, SQLAlchemy, PostgreSQL + pgvector, `sentence-transformers` (local CPU embeddings + reranking), Gemini & Groq SDKs, `uv` for dependency management

**Frontend** — React 19, TypeScript, Vite, CSS Modules with a token-based design system

**Infra** — Docker Compose (the only deployment target — no cloud hosting by design)

## Getting started

Requires Docker, Node ≥ 20.19, and free API keys from [Google AI Studio](https://aistudio.google.com) and [Groq](https://console.groq.com).

```sh
# Backend
cd backend
cp .env.example .env        # paste in your free Gemini + Groq keys
docker compose up --build -d
uv run python -m ingestion.cli ingest   # loads and section-parses the source Acts
uv run python -m retrieval.embed        # embeds all chunks

# Frontend
cd frontend
npm install
npm run dev                 # → http://localhost:5173
```

See [`backend/README.md`](backend/README.md) and [`frontend/README.md`](frontend/README.md) for full setup, API details, and the test/lint commands.

## Project structure

```
backend/
  ingestion/     # statute parsing, chunking, versioned ingestion pipeline
  retrieval/     # hybrid search: dense + lexical + fusion + reranking
  generation/    # LLM orchestration, citation gate, safety/consent/audit
  app/           # FastAPI routes
  docs/adr/      # architecture decision records
frontend/
  src/api/       # backend client
  src/components/  # design-system components (query, answer, consent flows)
  src/routes/    # application state machine
docs/project-context/  # architecture, schema, compliance, and eval documentation
```

## Documentation

- [`docs/project-context/05_TECH_ARCHITECTURE.md`](docs/project-context/05_TECH_ARCHITECTURE.md) — architecture rationale and the $0-budget constraint
- [`docs/project-context/06_COMPLIANCE_SAFETY_CHECKLIST.md`](docs/project-context/06_COMPLIANCE_SAFETY_CHECKLIST.md) — the safety/compliance model this system is built against
- [`backend/docs/adr/`](backend/docs/adr/) — 7 architecture decision records
- [`docs/project-context/11_KNOWN_LIMITATIONS_BACKLOG.md`](docs/project-context/11_KNOWN_LIMITATIONS_BACKLOG.md) — an honest, maintained list of what's known-incomplete and why

---

*General legal information, not legal advice. Every citation traces to a retrieved official source — Lexora never generates one from memory.*
