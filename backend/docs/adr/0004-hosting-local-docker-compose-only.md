# ADR-004: Hosting — N/A / deferred, local Docker Compose only

**Status:** Resolved (locked prior to this phase; documented here for the rebuilt repo)
**Date:** 2026-07-11

## Context

The project's budget constraint (`docs/project-context/05_TECH_ARCHITECTURE.md`)
is $0 end-to-end, and the stated goal is a fully working **local prototype**,
not a hosted beta — there is no current need or intent to serve real users
over the internet. Phases 11 (Deployment, Observability & Ops) and 12
(Private Beta Launch) are explicitly deferred in the roadmap
(`docs/project-context/02_ROADMAP_PHASES.md`) until there's an actual budget
and a reason to deploy.

## Decision

**No cloud hosting target of any kind.** The entire "deployment" story for
the prototype (Phases 1–10) is `docker compose up` on the builder's own
machine. This applies to both the frontend (already local-only, Vite dev
server) and the backend introduced in this phase (FastAPI + Postgres/pgvector
via `backend/docker-compose.yml`).

## Consequences

- Zero hosting cost, zero cloud account/IAM surface to secure — the smallest
  possible security posture for a prototype handling legal questions.
- No production uptime, scaling, or multi-user concurrency concerns to design
  for yet; the docker-compose stack is single-machine, single-user by
  construction.
- Anything that implies a cloud target — managed database, CDN, container
  registry, cloud secrets manager, autoscaling — is out of scope and must not
  be scaffolded, suggested, or configured until this ADR is revisited.
- Revisiting this ADR is itself a future decision point, not an assumed next
  step: it happens "when there's an actual budget and a reason to deploy
  (e.g. real beta users)" per the tech architecture doc, not on a timeline.

## Alternatives considered

- **Free-tier cloud hosting** (e.g. a PaaS free tier for the API, a free
  managed Postgres tier) — rejected: even nominally "free" cloud tiers carry
  account/quota/ToS surface the $0/local-only constraint is explicitly
  avoiding, and the project's stated goal is a local prototype, not an
  internet-facing beta.
- **Serverless functions for the API** — same rejection as above, plus adds
  cold-start/state complexity irrelevant to a single-user local tool.

## Scope note

This phase's `docker-compose.yml` is deliberately the full extent of
"deployment" work — no Dockerfile optimizations for a registry push, no CI
deploy step, no cloud provider config anywhere in the repo.
