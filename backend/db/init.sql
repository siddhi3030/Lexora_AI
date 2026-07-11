-- Runs once, on first container start (docker-entrypoint-initdb.d convention).
-- The pgvector/pgvector image ships the extension; this just enables it in
-- the app database. Retrieval-layer tables arrive in Phase 5/6 — this phase
-- only proves the extension loads.
CREATE EXTENSION IF NOT EXISTS vector;
