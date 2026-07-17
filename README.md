<div align="center">

# LexoraAI

### Citation-verified legal information for India

LexoraAI is a jurisdiction-aware retrieval-augmented generation system that answers plain-language legal questions using retrieved statute text, deterministic safety checks, and verified citations.

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](backend/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](backend/app/)
[![React](https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black)](frontend/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.x-3178C6?style=for-the-badge&logo=typescript&logoColor=white)](frontend/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-pgvector-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](backend/db/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)](docker-compose.yml)

> **Legal disclaimer:** LexoraAI provides general legal information, not legal advice.

</div>

---

## Overview

General-purpose language models can produce fluent legal answers while inventing sections, quotations, or citations. LexoraAI treats grounding as a system requirement rather than a prompt preference.

The application retrieves relevant statutory provisions before generation, restricts unsupported requests, verifies every displayed quotation against retrieved source text, and abstains when evidence is insufficient.

The initial corpus is intentionally narrow:

- Consumer Protection Act, 2019
- Indian Contract Act, 1872
- Payment of Wages Act, 1936

## Key Features

| Area | Implementation |
|---|---|
| **Grounded answers** | Generates responses from retrieved legal sources rather than relying only on model memory |
| **Hybrid retrieval** | Combines dense vector search, lexical search, exact citation matching, reciprocal-rank fusion, and reranking |
| **Citation verification** | Checks generated quotations against retrieved source text before displaying them |
| **Safe abstention** | Returns an honest limitation when retrieval confidence or citation verification fails |
| **Scope control** | Uses deterministic classification and escalation rules for unsupported or high-risk requests |
| **Jurisdiction handling** | Requests clarification when location or jurisdiction is required |
| **Consent gating** | Obtains user consent before sending relevant content to third-party model providers |
| **Privacy-aware auditing** | Stores structured, privacy-minimized audit events with configurable retention |
| **Document isolation** | Keeps personal uploads separated by account |
| **Local-first setup** | Runs through Docker Compose with PostgreSQL and pgvector on the local machine |

## System Architecture

```mermaid
flowchart TD
    A[User Question] --> B[Jurisdiction Check]
    B -->|Ambiguous| C[Request Clarification]
    B -->|Resolved| D[Scope and Risk Classifier]
    D -->|Unsupported or High Risk| E[Escalation or Refusal]
    D -->|Supported| F[Hybrid Retrieval]
    F --> G[Dense Search]
    F --> H[Lexical and Citation Search]
    G --> I[Reciprocal Rank Fusion]
    H --> I
    I --> J[Cross-Encoder Reranking]
    J --> K{Confidence Sufficient?}
    K -->|No| L[Abstain]
    K -->|Yes| M[Consent Gate]
    M --> N[Grounded Generation]
    N --> O{Quotes Verified?}
    O -->|No| P[Bounded Retry]
    P --> O
    O -->|Still Invalid| L
    O -->|Yes| Q[Source-Cited Answer]
    Q --> R[Privacy-Minimized Audit Event]
```

## Why LexoraAI Is Different

### Citation verification is enforced in code

A generated quotation must match normalized text from a retrieved source. An invalid quotation triggers a bounded retry; persistent failure results in abstention rather than an unsupported answer.

### Retrieval is evaluated, not assumed

The project includes a gold query set for comparing dense-only and hybrid retrieval. This makes retrieval quality measurable instead of relying on a visually convincing demo.

### Safety does not depend entirely on the model

Scope checks, jurisdiction handling, consent, escalation, citation validation, and audit logging are implemented as explicit pipeline stages that cannot be bypassed by changing the prompt.

### Architecture decisions are documented

Major technical choices are recorded as Architecture Decision Records so that trade-offs, reversals, and limitations remain visible.

## Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 19, TypeScript, Vite, CSS Modules |
| **Backend** | Python 3.12, FastAPI, SQLAlchemy |
| **Database** | PostgreSQL, pgvector |
| **Retrieval** | Dense embeddings, PostgreSQL full-text search, exact citation lookup, RRF, cross-encoder reranking |
| **Generation** | Gemini primary provider, Groq fallback, provider-agnostic orchestration |
| **Quality** | Pytest, strict typing, linting, formatting, pre-commit hooks |
| **Infrastructure** | Docker Compose, local-first deployment |

## Project Structure

```text
LexoraAI/
├── backend/
│   ├── app/             # FastAPI routes and application layer
│   ├── ingestion/       # Statute parsing, chunking and versioned ingestion
│   ├── retrieval/       # Dense, lexical, fusion and reranking pipeline
│   ├── generation/      # LLM orchestration and grounded answer generation
│   ├── db/              # Database models and migrations
│   ├── tests/           # Backend automated tests
│   └── docs/adr/        # Architecture Decision Records
├── frontend/
│   ├── src/api/         # Backend API client
│   ├── src/components/  # Reusable interface components
│   └── src/routes/      # Application routes and interaction flows
├── docs/
│   └── project-context/ # Architecture, compliance and evaluation notes
└── docker-compose.yml   # Local application services
```

## Getting Started

### Prerequisites

- Docker and Docker Compose
- Node.js 20.19 or newer
- Python 3.12
- `uv` Python package manager
- Gemini API key
- Groq API key

### 1. Configure the backend

```bash
cd backend
cp .env.example .env
```

Add the required API keys and local configuration values to `.env`.

### 2. Start backend services

```bash
docker compose up --build -d
```

### 3. Ingest and index the legal corpus

```bash
uv run python -m ingestion.cli ingest
uv run python -m retrieval.embed
```

### 4. Start the frontend

```bash
cd ../frontend
npm install
npm run dev
```

Open `http://localhost:5173` in the browser.

For detailed commands and troubleshooting, see [`backend/README.md`](backend/README.md) and [`frontend/README.md`](frontend/README.md).

## Reliability and Safety Principles

- Never present an unverified legal quotation.
- Never fabricate citation metadata.
- Abstain when retrieved evidence is weak.
- Clearly separate legal information from legal advice.
- Escalate emergencies, criminal matters, and unsupported high-risk requests.
- Minimize personally identifiable information in logs.
- Keep user-uploaded documents isolated between accounts.
- Record known limitations rather than hiding them.

## Documentation

- [Technical Architecture](docs/project-context/05_TECH_ARCHITECTURE.md)
- [Compliance and Safety Checklist](docs/project-context/06_COMPLIANCE_SAFETY_CHECKLIST.md)
- [Known Limitations and Backlog](docs/project-context/11_KNOWN_LIMITATIONS_BACKLOG.md)
- [Architecture Decision Records](backend/docs/adr/)

## Limitations

LexoraAI is a local prototype built around a deliberately limited legal corpus. It is not a law firm, does not establish a lawyer-client relationship, and should not be used as the sole basis for urgent or high-stakes legal decisions.

## Contributing

Contributions that improve retrieval quality, citation verification, regional-language support, accessibility, testing, or documentation are welcome. Open an issue before proposing major architectural changes.

---

<div align="center">

**Built by [Siddhi Gupta](https://github.com/siddhi3030)**

*Retrieved first. Verified before display. Honest when uncertain.*

</div>
