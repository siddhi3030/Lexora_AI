<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:7C3AED,45:2563EB,100:06B6D4&height=220&section=header&text=LexoraAI&fontSize=64&fontColor=ffffff&animation=fadeIn&fontAlignY=38&desc=Citation-verified%20legal%20information%20for%20India&descSize=20&descAlignY=60" alt="LexoraAI banner" />

<p>
  <strong>Understand Indian law. Compare documents. Spot risky clauses.<br />
  Get grounded answers in English or Hindi—with citations you can verify.</strong>
</p>

<p>
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black" alt="React 19" />
  <img src="https://img.shields.io/badge/TypeScript-5.x-3178C6?style=for-the-badge&logo=typescript&logoColor=white" alt="TypeScript" />
  <img src="https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL" />
  <img src="https://img.shields.io/badge/pgvector-7C3AED?style=for-the-badge" alt="pgvector" />
  <img src="https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker Compose" />
  <img src="https://img.shields.io/badge/English_%7C_हिन्दी-Bilingual-FF9933?style=for-the-badge" alt="English and Hindi" />
</p>

<p>
  <a href="#-getting-started"><img src="https://img.shields.io/badge/Get_Started-111827?style=for-the-badge&logo=rocket&logoColor=white" alt="Get started" /></a>
  <a href="#-system-architecture"><img src="https://img.shields.io/badge/Architecture-111827?style=for-the-badge&logo=diagramsdotnet&logoColor=white" alt="Architecture" /></a>
  <a href="#-documentation"><img src="https://img.shields.io/badge/Documentation-111827?style=for-the-badge&logo=readthedocs&logoColor=white" alt="Documentation" /></a>
</p>

> **Legal disclaimer:** LexoraAI provides general legal information, not legal advice.

</div>

---

## ✨ Legal information that shows its work

LexoraAI is a bilingual, jurisdiction-aware legal information assistant for India. It helps people ask plain-language legal questions, understand their own documents, compare agreements, and identify clauses that deserve closer attention.

Instead of relying on model memory alone, LexoraAI retrieves relevant statutory text, evaluates whether the request is supported, generates from the retrieved evidence, and verifies quotations before displaying them. When the evidence is weak, it says so.

The initial corpus is deliberately narrow:

- **Consumer Protection Act, 2019**
- **Indian Contract Act, 1872**
- **Payment of Wages Act, 1936**

---

## 🌟 Feature Highlights

<table>
<tr>
<td width="33%" align="center" valign="top">

### 💬 Grounded Legal Q&A
Ask questions in everyday language and receive structured, source-cited legal information.

</td>
<td width="33%" align="center" valign="top">

### 🇮🇳 English + हिन्दी
Switch languages across the interface and receive answers in the language you selected.

</td>
<td width="33%" align="center" valign="top">

### 📑 Smart Summaries
Turn one or multiple uploaded documents into clear, focused summaries.

</td>
</tr>
<tr>
<td width="33%" align="center" valign="top">

### 🔍 Document Comparison
Compare documents clause by clause and surface meaningful differences.

</td>
<td width="33%" align="center" valign="top">

### 🛡️ Risk Scanning
Scan documents for potentially risky language, with evidence and plain-language explanations.

</td>
<td width="33%" align="center" valign="top">

### 🔐 Private by Design
Consent gates, minimized audit logs, and account-level isolation protect personal documents.

</td>
</tr>
</table>

---

## 🧭 How LexoraAI helps

| Need | Experience |
|---|---|
| **Ask a legal question** | Select your state, ask naturally, and receive a structured answer with sources and next steps |
| **Understand a document** | Upload a document and generate a concise, plain-language summary |
| **Compare agreements** | Select documents and review clause-level additions, removals, and changes |
| **Review before signing** | Scan a document for risky clauses and see why each finding matters |
| **Continue the conversation** | Ask follow-up questions while preserving the relevant context |
| **Use Hindi** | Switch the interface and answer language between English and Hindi |

---

## 🔍 Safety is part of the architecture

| Area | What LexoraAI enforces |
|---|---|
| **Grounding** | Answers are generated from retrieved legal sources rather than model memory alone |
| **Hybrid retrieval** | Dense search, lexical search, exact citation matching, reciprocal-rank fusion, and reranking |
| **Citation validation** | Quotations must match normalized retrieved source text |
| **Honest abstention** | Weak evidence produces a limitation, not a confident guess |
| **Scope control** | Unsupported and high-risk requests are handled deterministically |
| **Consent** | User approval is required before relevant content is sent to third-party model providers |
| **Privacy** | Logs minimize PII and personal uploads remain isolated by account |
| **Engineering discipline** | Strict typing, tests, linting, pre-commit hooks, and written architecture decisions |

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    A[Question or Document] --> B{Choose a workflow}
    B -->|Legal question| C[Jurisdiction and scope checks]
    B -->|Summarize| S[Document summary pipeline]
    B -->|Compare| T[Clause comparison pipeline]
    B -->|Scan| U[Risk scanning pipeline]
    C -->|Ambiguous| V[Request clarification]
    C -->|Resolved| D[Scope and risk classifier]
    D -->|Unsupported / High Risk| E[Escalation or Refusal]
    D -->|Supported| F[Hybrid Retrieval]
    F --> G[Dense Vector Search]
    F --> H[Lexical + Citation Search]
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
    S --> W[Structured result]
    T --> W
    U --> W
    Q --> X{Selected language}
    W --> X
    X -->|English| R[Explainable user result]
    X -->|Hindi| R
    R --> Y[Privacy-minimized audit event]
```

---

## 🧰 Technology Stack

<div align="center">

### Backend and Retrieval

<img src="https://skillicons.dev/icons?i=python,fastapi,postgres,docker" alt="Backend stack" />

`SQLAlchemy` · `pgvector` · `sentence-transformers` · `RRF` · `cross-encoder reranking`

### Frontend

<img src="https://skillicons.dev/icons?i=react,typescript,vite,css" alt="Frontend stack" />

### Engineering

<img src="https://skillicons.dev/icons?i=git,github,pytest" alt="Engineering tools" />

</div>

| Layer | Technologies |
|---|---|
| **Frontend** | React 19, TypeScript, Vite, CSS Modules |
| **Backend** | Python 3.12, FastAPI, SQLAlchemy |
| **Database** | PostgreSQL, pgvector |
| **Retrieval** | Dense embeddings, full-text search, exact citation lookup, RRF, cross-encoder reranking |
| **Generation** | Gemini primary provider, Groq fallback, provider-agnostic orchestration |
| **Quality** | Pytest, strict typing, linting, formatting, pre-commit hooks |
| **Infrastructure** | Docker Compose, local-first deployment |

---

## 📁 Project Structure

```text
LexoraAI/
├── backend/
│   ├── app/             # FastAPI routes and application layer
│   ├── ingestion/       # Parsing, chunking and versioned ingestion
│   ├── retrieval/       # Dense, lexical, fusion and reranking pipeline
│   ├── generation/      # Grounded generation and citation verification
│   ├── db/              # Database models and migrations
│   ├── tests/           # Automated backend tests
│   └── docs/adr/        # Architecture Decision Records
├── frontend/
│   ├── src/api/         # Backend API client
│   ├── src/components/  # Reusable interface components
│   ├── src/locales/     # English and Hindi translations
│   └── src/routes/      # Application routes and interaction flows
├── docs/project-context/ # Architecture, compliance and evaluation notes
└── backend/docker-compose.yml # Local application services
```

---

## 🚀 Getting Started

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

### 2. Start the API and database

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

Open `http://localhost:5173`.

For detailed setup and troubleshooting, see [`backend/README.md`](backend/README.md) and [`frontend/README.md`](frontend/README.md).

---

## 🧪 Quality Checks

The repository uses a pre-commit pipeline for frontend linting, formatting and type-checking, plus backend linting and formatting.

```bash
# Frontend
cd frontend
npm run lint
npm run format:check
npm run typecheck

# Backend
cd ../backend
uv run ruff check .
uv run ruff format --check .
uv run pytest -q
```

---

## ✅ Reliability and Safety Principles

- Never display an unverified legal quotation.
- Never fabricate citation metadata.
- Abstain when retrieved evidence is weak.
- Separate legal information from legal advice.
- Escalate emergencies, criminal matters, and unsupported high-risk requests.
- Minimize personally identifiable information in logs.
- Keep personal documents isolated between accounts.
- Record known limitations rather than hiding them.

---

## 📚 Documentation

- [Feature Inventory](docs/project-context/00_FEATURE_INVENTORY.md)
- [Technical Architecture](docs/project-context/05_TECH_ARCHITECTURE.md)
- [Compliance and Safety Checklist](docs/project-context/06_COMPLIANCE_SAFETY_CHECKLIST.md)
- [Known Limitations and Backlog](docs/project-context/11_KNOWN_LIMITATIONS_BACKLOG.md)
- [Architecture Decision Records](backend/docs/adr/)
- [Backend Setup](backend/README.md)
- [Frontend Setup](frontend/README.md)

---

## ⚠️ Current Limitations

LexoraAI is a local prototype built around a deliberately limited legal corpus. It is not a law firm, does not establish a lawyer-client relationship, and should not be used as the sole basis for urgent or high-stakes legal decisions.

---

## 🤝 Contributing

Contributions that improve retrieval quality, citation verification, regional-language support, accessibility, testing, or documentation are welcome. Open an issue before proposing major architectural changes.

---

<div align="center">

### Built by [Siddhi Gupta](https://github.com/siddhi3030)

**Retrieved first. Verified before display. Honest when uncertain.**

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:06B6D4,50:2563EB,100:7C3AED&height=120&section=footer" alt="Footer" />

</div>
