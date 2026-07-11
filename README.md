# Lexora

Jurisdiction-aware AI legal information assistant for India (consumer
self-serve, v1). RAG-first, citation-verified, $0-budget local prototype.

- **Project memory / non-negotiables:** [`CLAUDE.md`](CLAUDE.md)
- **Roadmap (UI-first, v2):** [`docs/project-context/02_ROADMAP_PHASES.md`](docs/project-context/02_ROADMAP_PHASES.md)
- **Frontend (current work):** [`frontend/`](frontend/) — see its [README](frontend/README.md) for setup

## Repo layout

```
CLAUDE.md               # project memory: non-negotiables + current state
docs/project-context/   # roadmap, architecture, schema, compliance docs
frontend/               # React + Vite (TypeScript) app — Phase 1+
.githooks/              # shared git hooks (pre-commit: lint + format + typecheck)
```

The Python/FastAPI backend arrives in Phase 4; until then the frontend is
built against mock data per the UI-first roadmap.
