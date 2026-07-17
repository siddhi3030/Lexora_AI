<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:7C3AED,45:2563EB,100:06B6D4&height=220&section=header&text=LexoraAI&fontSize=64&fontColor=ffffff&animation=fadeIn&fontAlignY=38&desc=Citation-verified%20legal%20information%20for%20India&descSize=20&descAlignY=60" alt="LexoraAI banner" />

<p>
  <strong>A jurisdiction-aware retrieval-augmented generation system that answers plain-language legal questions using retrieved statute text, deterministic safety checks, and verified citations.</strong>
</p>

<p>
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black" alt="React 19" />
  <img src="https://img.shields.io/badge/TypeScript-5.x-3178C6?style=for-the-badge&logo=typescript&logoColor=white" alt="TypeScript" />
  <img src="https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL" />
  <img src="https://img.shields.io/badge/pgvector-7C3AED?style=for-the-badge" alt="pgvector" />
  <img src="https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker Compose" />
</p>

<p>
  <a href="#-getting-started"><img src="https://img.shields.io/badge/Get_Started-111827?style=for-the-badge&logo=rocket&logoColor=white" alt="Get started" /></a>
  <a href="#-system-architecture"><img src="https://img.shields.io/badge/Architecture-111827?style=for-the-badge&logo=diagramsdotnet&logoColor=white" alt="Architecture" /></a>
  <a href="#-documentation"><img src="https://img.shields.io/badge/Documentation-111827?style=for-the-badge&logo=readthedocs&logoColor=white" alt="Documentation" /></a>
</p>

> **Legal disclaimer:** LexoraAI provides general legal information, not legal advice.

</div>

---

## ✨ What LexoraAI Does

LexoraAI is built to reduce one of the biggest risks in consumer-facing legal AI: fluent answers that contain unsupported claims or fabricated citations.

Instead of generating from model memory alone, LexoraAI retrieves relevant statutory text first, evaluates whether the request is supported, generates only from retrieved evidence, verifies quotations against the source, and abstains when confidence is insufficient.

The initial corpus is deliberately narrow:

- **Consumer Protection Act, 2019**
- **Indian Contract Act, 1872**
- **Payment of Wages Act, 1936**

---

## 🧩 Core Capabilities

<table>
<tr>
<td width="33%" align="center" valign="top">

### 🛡️ Citation Verified
Every displayed quote is checked against retrieved source text before it reaches the user.

</td>
<td width="33%" align="center" valign="top">

### ⚖️ Jurisdiction Aware
The system requests clarification when state or jurisdiction is required for a reliable answer.

</td>
<td width="33%" align="center" valign="top">

### 🔒 Privacy First
Consent gating, privacy-minimized audit logs, and account-level document isolation are built into the pipeline.

</td>
</tr>
<tr>
<td width="33%" align="center" valign="top">

### 🚨 Safety by Design
Scope checks, refusals, abstention, and escalation are implemented in code rather than left entirely to prompting.

</td>
<td width="33%" align="center" valign="top">

### 📄 Personal Document RAG
Users can upload documents and retrieve grounded answers without mixing data across accounts.

</td>
<td width="33%" align="center" valign="top">

### 📊 Audit & Traceability
Structured audit events make retrieval, generation, consent, and safety decisions easier to inspect.

</td>
</tr>
</table>

---

## 🔍 Why It Is Different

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
    A[User Question] --> B[Jurisdiction Check]
    B -->|Ambiguous| C[Request Clarification]
    B -->|Resolved| D[Scope and Risk Classifier]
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
    Q --> R[Privacy-Minimized Audit Event]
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
│   └── src/routes/      # Application routes and interaction flows
├── docs/project-context/ # Architecture, compliance and evaluation notes
└── docker-compose.yml    # Local application services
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

### 2. Start the backend and database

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