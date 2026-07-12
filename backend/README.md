# Lexora — Backend

FastAPI backend for Lexora. Phases 4–6 of the UI-first roadmap — see
`../docs/project-context/02_ROADMAP_PHASES.md`. Phase 4 is the app
skeleton + health check; Phase 5 adds the India source ingestion pipeline
(`ingestion/`); Phase 6 adds hybrid retrieval (`retrieval/`). No generation
logic yet (that's Phase 7).

## Architecture decisions

Four decisions were locked before Phase 4 and are documented as resolved
ADRs in [`docs/adr/`](docs/adr/), plus two more added in later phases as
the code that needed them landed:

- [0001](docs/adr/0001-retrieval-store-postgres-pgvector.md) — retrieval store: PostgreSQL + pgvector
- [0002](docs/adr/0002-orchestration-split-llamaindex-langchain.md) — orchestration: LlamaIndex (ingestion/retrieval) + LangChain/LangGraph (agent/generation)
- [0003](docs/adr/0003-llm-vendor-gemini-groq-local-embeddings.md) — LLM vendor: Gemini + Groq (generation), local open-source (embeddings/reranking)
- [0004](docs/adr/0004-hosting-local-docker-compose-only.md) — hosting: N/A, local Docker Compose only
- [0005](docs/adr/0005-embedding-reranker-models.md) — embedding/reranker models: `BAAI/bge-small-en-v1.5` + `cross-encoder/ms-marco-MiniLM-L-6-v2`, benchmarked for real on this machine (Phase 6)
- [0006](docs/adr/0006-abstention-threshold.md) — retrieval abstention threshold (`-8.0`), derived from real reranker score samples on this corpus (Phase 6)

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

## Ingestion pipeline (Phase 5)

Ingests India Code's three launch-scope central Acts (Consumer Protection
Act 2019, Indian Contract Act 1872, Payment of Wages Act 1936) into the
`documents` / `chunks` tables — section-aware, hash-deduped, versioned.
Landlord-tenant is deliberately absent (state-law, no central Act — a known
gap, see the backlog); eCourts/judgment ingestion is deliberately out of
scope (ToS review not done).

```sh
cd backend
docker compose up -d              # real Postgres/pgvector must be running
uv run python -m ingestion.cli ingest          # all 3 Acts (cached PDFs after first run)
uv run python -m ingestion.cli ingest --act indian_contract_act_1872   # one Act
uv run python -m ingestion.cli status          # row counts + completeness, from the DB
uv run python -m ingestion.cli refresh         # source-freshness job: re-fetches + re-runs all 3
```

**Freshness job / cron:** `refresh` is the entrypoint a scheduler should
call. Local example (weekly, Sunday 3am):

```cron
0 3 * * 0 cd /path/to/LexoraAI/backend && /path/to/uv run python -m ingestion.cli refresh >> ingestion/refresh.log 2>&1
```

It's safe to run repeatedly: document-level content hashing means an
unchanged source is a no-op (metadata timestamps refresh only), and
chunk-level content hashing means only chunks whose text actually changed
get written — verified by running `ingest` and `refresh` back-to-back
against the real database with zero duplicate/growth in row counts each
time.

**How section parsing works:** every India Code Act PDF opens with an
authoritative "ARRANGEMENT OF SECTIONS" table of contents. The parser
(`ingestion/statute_parser.py`) treats that as ground truth and does a
sequential anchor match through the body — see the module's docstring for
the specific real-PDF quirks this had to work around (amendment footnotes
numbered like real sections; inconsistent/absent whitespace after a
section's own period, e.g. a real section 151 printed as `1151.` with a
footnote digit glued directly on). `ingestion/chunker.py` then splits each
section into sub-section chunks where the text has a clean sequential
`(1) ... (2) ...` enumeration, and labels each chunk `contains_rule_text`
/ `contains_deadline` / `contains_exceptions` via keyword heuristics.

## Retrieval layer (Phase 6)

Hybrid search over the ingested chunks: dense (pgvector cosine similarity)
+ lexical (Postgres full-text, plus an exact citation-lookup path) merged
via Reciprocal Rank Fusion and reranked with a local cross-encoder.
Citation-exact matches (e.g. "Section 15(3)") bypass reranking entirely —
see `retrieval/pipeline.py`'s docstring for why. Stops at ranked chunks;
no prompting or answer generation (that's Phase 7).

```sh
cd backend
docker compose up -d                     # real Postgres/pgvector must be running
uv run python -m retrieval.embed         # backfill embeddings for any chunk missing one
uv run python -m retrieval.eval          # run the gold query set, print real Recall@k/MRR/nDCG
```

```python
from ingestion.db import get_session
from retrieval.pipeline import hybrid_search

session = get_session()
response = hybrid_search(session, "Section 15(3) of the Payment of Wages Act")
if response.abstain:
    ...  # insufficient_retrieval_confidence or no_candidates_retrieved
else:
    for r in response.results:
        print(r.chunk.citation, r.rerank_score, r.fusion_sources)
```

`retrieval/gold_queries.py` holds the 21-query hand-verified India gold
set (7 exact-term-heavy) used by the eval harness — see the Phase 6 report
for the real numbers it produced, or just run `retrieval.eval` yourself.

**HF_HUB_DISABLE_XET=1** is set automatically by `retrieval/embeddings.py`
before loading either model — the default Hugging Face fast-download
backend caused a hard crash (SIGKILL) on first load on this machine during
Phase 6; disabling it fixed the problem immediately.

## Structure

```
app/
  main.py        # app factory: FastAPI instance, CORS middleware, router registration
  config.py       # pydantic-settings: DATABASE_URL, API keys, CORS origins
  routers/
    health.py     # GET /health — the only real endpoint this phase
ingestion/
  sources.py       # registry: the 3 in-scope Acts, citations, dates, practice areas
  statute_parser.py  # section-aware parser (TOC ground truth + sequential anchor match)
  chunker.py        # sub-section splitting + rule/deadline/exception labels
  db_models.py       # SQLAlchemy: documents, chunks (embedding column now populated, Phase 6)
  db.py              # sync engine/session for ingestion (separate from app's async engine)
  pipeline.py         # fetch/cache -> parse -> chunk -> hash -> dedup/version -> write
  cli.py               # ingest / status / refresh commands
  raw/                  # cached source PDFs (gitignored)
retrieval/
  embeddings.py      # model loading (BGE-small embeddings, MS MARCO MiniLM reranker)
  embed.py            # backfills chunks.embedding for any row missing one
  dense.py             # pgvector cosine-similarity search
  lexical.py            # Postgres full-text search + citation-exact-match lookup
  fusion.py              # Reciprocal Rank Fusion
  pipeline.py              # hybrid_search: fusion + rerank + abstention, Phase 7's entrypoint
  gold_queries.py           # 21-query hand-verified India gold set
  eval.py                    # Recall@k / MRR / nDCG harness, dense-only vs. lexical-only vs. hybrid
tests/
  test_health.py     # real passing test against the health endpoint
  test_statute_parser.py  # synthetic-Act unit tests for the parser's edge cases
  test_chunker.py          # sub-section splitting + footnote stripping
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
