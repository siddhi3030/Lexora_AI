# ADR-001: Retrieval store — PostgreSQL + pgvector

**Status:** Resolved (locked prior to this phase; documented here for the rebuilt repo)
**Date:** 2026-07-11

## Context

Lexora's retrieval layer needs both dense vector similarity (semantic/paraphrase
matches over ingested Indian legal text) and lexical/full-text search (exact-term
matches: section numbers, case citations, court names). The v1 target is a single
private-beta-scale corpus (India Code central Acts + selected state law), not a
multi-tenant or web-scale search product. The project has a locked $0 budget
(see `docs/project-context/05_TECH_ARCHITECTURE.md`, "Budget constraint" section).

## Decision

Use **PostgreSQL with the pgvector extension** as the v1 retrieval store, combining:

- pgvector for dense embedding similarity search
- Postgres native full-text search (`tsvector`/`tsquery`) for lexical matching
- Application-level merge + rerank of the two candidate sets before generation

This is provisioned locally via Docker Compose using the `pgvector/pgvector`
image, which ships the extension pre-built — no paid managed vector DB, no
separate search cluster.

## Consequences

- One transactional system for both structured metadata (jurisdiction, source
  type, citation, effective date) and vector search — ACID semantics and joins
  come for free, which matters for the citation-verification gate (every
  surfaced citation must trace to a real row in this store).
- Fewer moving parts for a solo local prototype than a dedicated vector DB.
- Free and self-hostable, satisfying the $0 budget constraint with no
  asterisks (no free-tier quota to watch, unlike a hosted vector DB's free tier).
- Ceiling: pgvector's ANN indexing (IVFFlat/HNSW) is adequate at prototype
  scale but not benchmarked against dedicated vector engines at large corpus
  sizes. Acceptable — the roadmap explicitly defers scale concerns.

## Alternatives considered

- **OpenSearch** — stronger hybrid lexical+vector search out of the box, but
  heavier to self-host locally and adds a second stateful system alongside
  Postgres for no v1 benefit.
- **Qdrant / Milvus + search gateway** — better for scale/multi-tenancy, both
  irrelevant at this stage; adds infrastructure the $0/local-only constraint
  doesn't reward.
- **Managed vector DB free tiers** (e.g. Pinecone free tier) — rejected on
  principle: the budget constraint is "no cloud spend of any kind," and free
  tiers are also a quota/deprecation risk the project explicitly avoids
  (see the tech architecture doc's "free tiers change without notice" note).

## Revisit when

Corpus size or query latency becomes the actual bottleneck — not before. See
`docs/project-context/05_TECH_ARCHITECTURE.md`'s "graduate to" row for the
scale-path options already scoped (OpenSearch or Qdrant/Milvus).
