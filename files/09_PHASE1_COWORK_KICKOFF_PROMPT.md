# Phase 1 Kickoff Prompt — for Cowork

Paste this as the first message in a new Cowork session. Attach `00_CLAUDE_PROJECT_INSTRUCTIONS.md`, `01_PROJECT_BRIEF.md`, `02_ROADMAP_PHASES.md`, and `05_TECH_ARCHITECTURE.md` to that session first — Cowork doesn't inherit this chat's memory.

---

```
I'm building Lexora — a jurisdiction-aware AI legal information assistant
for India, targeting consumer self-serve users. I need you to execute
Phase 1: Architecture & Environment Setup of a 10-phase build plan.

CONTEXT
Read all attached files before starting:
- 00_CLAUDE_PROJECT_INSTRUCTIONS.md — how to work on this project
- 01_PROJECT_BRIEF.md — product brief
- 02_ROADMAP_PHASES.md — full phase plan (Phase 1 is your task, see that section)
- 05_TECH_ARCHITECTURE.md — stack decisions and open ADRs

Locked decisions: India jurisdiction, consumer self-serve users, Python +
FastAPI + LangChain/LlamaIndex, PostgreSQL + pgvector for the v1 retrieval
store, RAG-first architecture. Hybrid retrieval (lexical + dense + rerank)
is Phase 3's job, not this one — don't build it prematurely here.

YOUR TASK: PHASE 1 — ARCHITECTURE & ENVIRONMENT SETUP
Goal: stand up the repo, dev environment, and core architecture decisions
as code/config — not just documentation.

DELIVERABLES

1. Repo scaffold
   - FastAPI app skeleton (app/ package, main.py with an app factory,
     an empty routers/ folder ready for Phase 6)
   - pyproject.toml with dev/prod dependency groups
   - docker-compose.yml bringing up: the FastAPI app, PostgreSQL with the
     pgvector extension enabled, and any supporting service the lexical
     index will eventually need (stub it if Phase 3 hasn't decided the
     exact lexical approach yet)
   - Pre-commit hooks: ruff (lint) + ruff format or black, plus a basic
     type-check hook (mypy or pyright) if reasonable
   - .env.example documenting required env vars (DB connection string,
     LLM/embedding API key placeholders — never real secrets)
   - .gitignore appropriate for Python/Docker

2. Architecture Decision Records — one markdown file per decision under
   docs/adr/, using a standard ADR template (context, decision,
   consequences, alternatives considered):
   - ADR-001: Retrieval store — confirm PostgreSQL + pgvector for v1;
     document why, and the graduation trigger to OpenSearch/Qdrant/Milvus
   - ADR-002: Orchestration framework — LangChain vs. LlamaIndex vs. both.
     This is still OPEN. Give me a recommendation with reasoning, but
     flag it clearly as needing my confirmation — don't silently decide it.
   - ADR-003: Embeddings/LLM vendor approach — keep the orchestration
     layer vendor-agnostic via structured-output/tool-use contracts, per
     05_TECH_ARCHITECTURE.md
   - ADR-004: Hosting target — propose 1–2 reasonable options with
     tradeoffs. This is also OPEN — flag it, don't lock it in.

3. CI skeleton
   - CI workflow (GitHub Actions unless I tell you otherwise) running
     lint + tests on every push/PR
   - One real passing test (e.g., a health-check test) so the pipeline
     has something to actually run

4. Health-check endpoint — GET /health returning 200 with basic status JSON

EXIT CRITERIA — verify all before declaring Phase 1 done
[ ] `docker compose up` brings up API + Postgres/pgvector with no manual steps
[ ] Health-check endpoint returns 200 once the stack is up
[ ] CI runs successfully on a trivial commit
[ ] All four ADRs exist under docs/adr/, ADR-002 and ADR-004 marked "needs confirmation"
[ ] Pre-commit hooks run cleanly on the initial commit

HOW TO WORK
- Go through the deliverables in order. Don't skip the ADRs to get to code
  faster — this project treats them as real decisions, not paperwork.
- Where 05_TECH_ARCHITECTURE.md already made a call, implement it as-is —
  don't re-litigate it.
- Where a decision is explicitly open (ADR-002, ADR-004), recommend and
  stop — don't write code that assumes a choice I haven't confirmed.
- Produce real files in a working repo structure, not descriptions of files.
- If you hit an ambiguity not covered in the attached files (e.g. a
  specific cloud account, a specific API key source), ask me directly
  instead of guessing.

WHEN DONE, GIVE ME
1. A summary of what was built
2. The exit-criteria checklist, each item marked done/not done
3. The specific open decisions (ADR-002, ADR-004) that need my input
4. A one-line status update I can hand back to Claude in my main project
   chat to update the Lexora phase tracker
```
