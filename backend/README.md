# Lexora — Backend

FastAPI backend for Lexora. Phase 4 (Backend Architecture & Environment
Setup) of the UI-first roadmap — see
`../docs/project-context/02_ROADMAP_PHASES.md`. Scope is deliberately the
skeleton + health check only; no retrieval/generation logic yet (that's
Phases 5–7).

## Architecture decisions

Four decisions were locked before this phase and are documented as resolved
ADRs in [`docs/adr/`](docs/adr/):

- [0001](docs/adr/0001-retrieval-store-postgres-pgvector.md) — retrieval store: PostgreSQL + pgvector
- [0002](docs/adr/0002-orchestration-split-llamaindex-langchain.md) — orchestration: LlamaIndex (ingestion/retrieval) + LangChain/LangGraph (agent/generation)
- [0003](docs/adr/0003-llm-vendor-gemini-groq-local-embeddings.md) — LLM vendor: Gemini + Groq (generation), local open-source (embeddings/reranking)
- [0004](docs/adr/0004-hosting-local-docker-compose-only.md) — hosting: N/A, local Docker Compose only

## Local setup (without Docker)

Requires [`uv`](https://docs.astral.sh/uv/) (manages Python 3.12 automatically
— no system Python version required).

```sh
cd backend
uv sync --all-groups     # installs deps + dev tools into .venv
cp .env.example .env     # fill in API keys only when Phase 7 needs them
uv run uvicorn app.main:app --reload   # http://localhost:8000
```

Health check: `curl http://localhost:8000/health`

## Docker Compose (full stack: API + Postgres/pgvector)

```sh
cd backend
docker compose up --build
```

Brings up:

- `db` — Postgres 16 with the pgvector extension enabled via `db/init.sql` (no manual steps)
- `api` — the FastAPI app on `http://localhost:8000`

`docker compose down -v` to also drop the database volume.

## Scripts / commands

| Command                          | What it does                          |
| --------------------------------- | -------------------------------------- |
| `uv run uvicorn app.main:app --reload` | Dev server with autoreload        |
| `uv run ruff check .`             | Lint                                   |
| `uv run ruff format .`            | Format (write mode)                    |
| `uv run ruff format --check .`    | Format check (used by pre-commit & CI) |
| `uv run mypy app`                 | Strict type check                      |
| `uv run pytest -q`                | Run tests                              |

## CORS / frontend integration

`CORS_ALLOWED_ORIGINS` (see `.env.example`) defaults to
`http://localhost:5173` — the Vite dev server's default port
(`frontend/vite.config.ts` sets no override). No real endpoints are wired
into the frontend yet (that's Phase 9); this phase only proves the CORS
config doesn't block that integration later.

## Structure

```
app/
  main.py        # app factory: FastAPI instance, CORS middleware, router registration
  config.py       # pydantic-settings: DATABASE_URL, API keys, CORS origins
  routers/
    health.py     # GET /health — the only real endpoint this phase
tests/
  test_health.py  # real passing test against the health endpoint
docs/adr/         # 4 resolved Architecture Decision Records
db/init.sql       # enables the pgvector extension on first container boot
Dockerfile        # uv-based, multi-layer for dependency caching
docker-compose.yml
pyproject.toml    # dependencies + dev-group + ruff/mypy/pytest config
.env.example
```

## Pre-commit

The repo-root `.githooks/pre-commit` hook runs backend ruff + ruff format +
mypy alongside the existing frontend checks, when `backend/` exists and `uv`
is installed. No separate setup needed beyond `uv sync`.
