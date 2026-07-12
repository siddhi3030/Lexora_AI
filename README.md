# Lexora

Jurisdiction-aware AI legal information assistant for India (consumer
self-serve, v1). RAG-first, citation-verified, $0-budget local prototype.

- **Project memory / non-negotiables:** [`CLAUDE.md`](CLAUDE.md)
- **Roadmap (UI-first, v2):** [`docs/project-context/02_ROADMAP_PHASES.md`](docs/project-context/02_ROADMAP_PHASES.md)
- **Backend:** [`backend/`](backend/) — see its [README](backend/README.md) for backend-only details
- **Frontend:** [`frontend/`](frontend/) — see its [README](frontend/README.md) for frontend-only details

## Repo layout

```
CLAUDE.md               # project memory: non-negotiables + current state
docs/project-context/   # roadmap, architecture, schema, compliance docs
backend/                # FastAPI + Postgres/pgvector — Phase 4+
frontend/               # React + Vite (TypeScript) app — Phase 1+
.githooks/              # shared git hooks (pre-commit: lint + format + typecheck)
```

## Running the whole thing (backend + frontend together)

This is the real, end-to-end local prototype — both services running, the
real frontend calling the real backend, real Gemini/Groq-generated answers.
From a clean checkout:

**1. Backend — free API keys (one-time)**

Get a free Gemini key at [Google AI Studio](https://aistudio.google.com)
and a free Groq key at [console.groq.com](https://console.groq.com), then:

```sh
cd backend
cp .env.example .env
# edit .env, paste the two real keys in (never commit this file — it's gitignored)
```

**2. Backend — build and run**

```sh
cd backend
docker compose up --build -d
curl http://localhost:8000/health   # → {"status":"ok","service":"lexora-backend"}
```

This starts Postgres+pgvector and the FastAPI API together. First build
downloads the CPU-only PyTorch + embedding/reranker model weights (a few
hundred MB) — subsequent builds/starts are fast and cached.

**Data note:** this brings up an *empty* database. The real answers in this
prototype come from Phases 5–6's ingestion + embedding pipelines
(`backend/ingestion/`, `backend/retrieval/`) having already loaded and
embedded the 3 ingested India Code Acts — see `backend/README.md` for how
to run that pipeline against a fresh database. Without it, every query
will abstain (`no_candidates_retrieved`) since there's nothing to retrieve.

**3. Frontend**

```sh
cd frontend
npm install
npm run dev   # → http://localhost:5173
```

No `.env` needed for a standard local run — the frontend defaults to
`http://localhost:8000` for the backend. Open http://localhost:5173, ask a
real consumer-law question (e.g. *"How often must my employer pay my
wages, I work in Mumbai?"*), acknowledge the one-time consent notice, and
the real `AnswerCard` renders a real Gemini-generated, citation-verified
answer.

**Both must be running simultaneously** — the frontend is a pure client
that calls the backend over HTTP; neither embeds the other.

## What "real" means here

Every layer between the browser and Gemini/Groq is real, not mocked, by
default: Phase 6 hybrid retrieval hits the real Postgres+pgvector store,
Phase 7 generation calls the real Gemini/Groq APIs and verifies every
citation against real retrieved text, Phase 8 enforces real DPDP consent
and logs a real structured audit trail, and Phase 9 (`backend/app/routers/query.py`,
`frontend/src/api/answerService.ts`) wires all of it end to end. The
Phase 2/3 fabricated mock-data path still exists for offline frontend
component work — see `frontend/README.md`'s "Mock data (dev-only)"
section — but is not what runs by default.
