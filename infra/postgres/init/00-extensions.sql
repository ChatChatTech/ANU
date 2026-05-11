-- ANU baseline Postgres setup.
-- Runs on first cluster init only (docker-entrypoint-initdb.d).
-- Idempotent.

-- pgvector — embeddings + ANN search
CREATE EXTENSION IF NOT EXISTS vector;

-- Apache AGE — graph queries (catalog relationships, transcripts)
CREATE EXTENSION IF NOT EXISTS age;

-- Useful core extensions
CREATE EXTENSION IF NOT EXISTS pg_trgm;    -- fuzzy text search
CREATE EXTENSION IF NOT EXISTS btree_gin;  -- composite indexes
CREATE EXTENSION IF NOT EXISTS "uuid-ossp"; -- uuid generation (legacy app code uses uuid_generate_v4)
CREATE EXTENSION IF NOT EXISTS pgcrypto;    -- gen_random_uuid, digest, etc.

-- pgmq (Postgres queue) — Phase 0 background tasks; later we add Arq.
-- Optional: not all images ship it; skip silently if absent.
DO $$
BEGIN
  BEGIN
    EXECUTE 'CREATE EXTENSION IF NOT EXISTS pgmq';
  EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE 'pgmq not available, skipping (will use Redis/Arq queue instead)';
  END;
END $$;

-- AGE graph workspace
LOAD 'age';
SET search_path = ag_catalog, "$user", public;

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM ag_catalog.ag_graph WHERE name = 'anu_kg') THEN
    PERFORM ag_catalog.create_graph('anu_kg');
  END IF;
END $$;

-- App role for the API/worker/mcp (already exists as POSTGRES_USER=anu, this is a no-op).
-- Future: split read-only role for analytics.
