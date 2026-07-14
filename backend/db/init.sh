#!/bin/bash
# Runs once, on first container start (docker-entrypoint-initdb.d convention,
# which also accepts executable .sh scripts alongside plain .sql files —
# used here specifically so the lexora_app password is never a literal
# value in a tracked file, unlike the earlier init.sql version of this
# script).
set -euo pipefail

: "${LEXORA_APP_PASSWORD:?LEXORA_APP_PASSWORD must be set (see backend/.env.example) — required to create the lexora_app role below}"

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
-- The pgvector/pgvector image ships the extension; this just enables it in
-- the app database.
CREATE EXTENSION IF NOT EXISTS vector;

-- Feature #5 (user accounts + personal-document RAG): a genuinely
-- non-superuser, non-BYPASSRLS role for the app's regular queries. Real
-- bug found writing this feature's isolation tests: Postgres superusers
-- unconditionally bypass Row-Level Security, regardless of FORCE ROW
-- LEVEL SECURITY — and 'lexora' (POSTGRES_USER above) is the Postgres
-- bootstrap superuser, which Postgres refuses to ever strip SUPERUSER
-- from. RLS (accounts/rls.py) can only have any effect at all if regular
-- queries run as a role like this one instead. Password comes from the
-- LEXORA_APP_PASSWORD env var (docker-compose.yml forwards it from
-- backend/.env, gitignored) rather than a literal in this script, so a
-- real credential is never committed to git. Must match ingestion/db.py's
-- DATABASE_URL and docker-compose.yml's api service DATABASE_URL.
DO \$\$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'lexora_app') THEN
    CREATE ROLE lexora_app WITH LOGIN PASSWORD '${LEXORA_APP_PASSWORD}' NOSUPERUSER NOBYPASSRLS;
  END IF;
END
\$\$;

GRANT ALL PRIVILEGES ON DATABASE lexora TO lexora_app;
GRANT ALL PRIVILEGES ON SCHEMA public TO lexora_app;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO lexora_app;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO lexora_app;
ALTER DEFAULT PRIVILEGES FOR ROLE lexora IN SCHEMA public GRANT ALL PRIVILEGES ON TABLES TO lexora_app;
ALTER DEFAULT PRIVILEGES FOR ROLE lexora IN SCHEMA public GRANT ALL PRIVILEGES ON SEQUENCES TO lexora_app;
EOSQL
