-- Personal RAG Schema
-- Chapter 01 - STEP 09-A Supplement
-- Owner: ax2_wjs0951467_wq_user
--
-- Initial setup only.
-- Already applied and verified on 2026-12-09.
-- Do not execute again on the existing database.
-- Do not execute using an administrator account.

BEGIN;

-- 1. Verify personal DB account
DO $$
BEGIN
    IF current_user <> 'ax2_wjs0951467_wq_user'
       OR session_user <> 'ax2_wjs0951467_wq_user' THEN
        RAISE EXCEPTION 'Invalid personal DB account';
    END IF;
END
$$;

-- 2. Set personal search path
SET LOCAL search_path TO
    ax2_wjs0951467_wq, extensions;

-- 3. Create personal RAG table
CREATE TABLE ax2_wjs0951467_wq.poc_chunks (
    id text PRIMARY KEY,
    source text NOT NULL,
    page integer NOT NULL,
    content text NOT NULL,
    embedding extensions.vector(1536) NOT NULL
);

-- 4. Enable Row Level Security
ALTER TABLE ax2_wjs0951467_wq.poc_chunks
ENABLE ROW LEVEL SECURITY;

-- 5. Restrict table access
REVOKE ALL
ON ax2_wjs0951467_wq.poc_chunks
FROM PUBLIC, anon, authenticated, service_role;

GRANT SELECT, INSERT, UPDATE
ON ax2_wjs0951467_wq.poc_chunks
TO ax2_wjs0951467_wq_user;

-- 6. Create personal vector search function
CREATE FUNCTION ax2_wjs0951467_wq.poc_match_chunks(
    query_embedding extensions.vector(1536),
    match_count integer DEFAULT 4
)
RETURNS TABLE (
    id text,
    source text,
    page integer,
    content text,
    similarity double precision
)
LANGUAGE sql
STABLE
SECURITY INVOKER
SET search_path = pg_catalog, extensions
AS $$
    SELECT
        c.id,
        c.source,
        c.page,
        c.content,
        1 - (
            c.embedding OPERATOR(extensions.<=>)
            query_embedding
        )
    FROM ax2_wjs0951467_wq.poc_chunks c
    ORDER BY
        c.embedding OPERATOR(extensions.<=>)
        query_embedding
    LIMIT LEAST(GREATEST(match_count, 1), 10)
$$;

-- 7. Restrict function access
REVOKE ALL ON FUNCTION
ax2_wjs0951467_wq.poc_match_chunks(
    extensions.vector, integer
)
FROM PUBLIC, anon, authenticated, service_role;

GRANT EXECUTE ON FUNCTION
ax2_wjs0951467_wq.poc_match_chunks(
    extensions.vector, integer
)
TO ax2_wjs0951467_wq_user;

COMMIT;