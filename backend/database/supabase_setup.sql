-- ==============================================================================
-- ORVAN AI Customer Support Employee Platform
-- Supabase Setup: pgvector Knowledge Search + Tenant-Isolated RPC
-- Run this once in your Supabase Dashboard -> SQL Editor -> New Query
-- ==============================================================================

-- 1. Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- 2. Create tenant-isolated vector table for 768-dim Gemini embeddings
CREATE TABLE IF NOT EXISTS knowledge_chunks (
    id TEXT PRIMARY KEY,
    vector_id TEXT NOT NULL,
    tenant_id TEXT NOT NULL,
    ai_employee_id TEXT NOT NULL,
    document_id TEXT NOT NULL,
    chunk_id TEXT NOT NULL,
    text_content TEXT NOT NULL,
    access_scope TEXT DEFAULT 'public',
    embedding vector(768) NOT NULL,
    created_at BIGINT NOT NULL DEFAULT EXTRACT(EPOCH FROM NOW())::BIGINT
);

-- 3. Indexes for fast tenant filtering and cosine vector search
CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_tenant
    ON knowledge_chunks (tenant_id);

CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_doc
    ON knowledge_chunks (tenant_id, document_id);

CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_embedding
    ON knowledge_chunks USING hnsw (embedding vector_cosine_ops);

-- 4. Enable Row Level Security (backend service_role bypasses RLS; blocks anon client access)
ALTER TABLE knowledge_chunks ENABLE ROW LEVEL SECURITY;

-- 5. Cosine similarity search function strictly scoped by tenant_id
CREATE OR REPLACE FUNCTION match_knowledge_chunks (
    query_embedding vector(768),
    filter_tenant_id TEXT,
    match_count INT DEFAULT 4
)
RETURNS TABLE (
    chunk_id TEXT,
    vector_id TEXT,
    document_id TEXT,
    text_content TEXT,
    access_scope TEXT,
    similarity DOUBLE PRECISION
)
LANGUAGE sql STABLE
AS $$
    SELECT
        kc.chunk_id,
        kc.vector_id,
        kc.document_id,
        kc.text_content,
        kc.access_scope,
        1 - (kc.embedding <=> query_embedding) AS similarity
    FROM knowledge_chunks kc
    WHERE kc.tenant_id = filter_tenant_id
    ORDER BY kc.embedding <=> query_embedding
    LIMIT match_count;
$$;
