-- JANSAARTHI-AI V2: Migrate vector storage from Gemini 768-dim to Jina Embeddings v3 (1024-dim halfvec)
-- Preserves scheme rows & provenance; records obsolete Gemini embedding counts in scheme_sync_history before switching column dimensionality.

DO $$
DECLARE
  gemini_count INTEGER := 0;
BEGIN
  SELECT count(*) INTO gemini_count
  FROM public.scheme_embeddings
  WHERE embedding_model = 'gemini-embedding-001';

  IF gemini_count > 0 THEN
    INSERT INTO public.scheme_sync_history (
      source_name, release_tag, status, records_discovered, details, completed_at
    ) VALUES (
      'migration/gemini-to-jina',
      'jina-embeddings-v3-1024',
      'synced',
      gemini_count,
      jsonb_build_object(
        'archived_provider', 'google-gemini',
        'archived_model', 'gemini-embedding-001',
        'archived_dimensions', 768,
        'archived_count', gemini_count
      ),
      NOW()
    );
  END IF;
END $$;

-- Drop old 768-dim HNSW index & clear incompatible 768-dim vectors before altering column to halfvec(1024)
DROP INDEX IF EXISTS public.idx_scheme_embeddings_hnsw;
TRUNCATE TABLE public.scheme_embeddings;

ALTER TABLE public.scheme_embeddings
  ADD COLUMN IF NOT EXISTS embedding_provider TEXT NOT NULL DEFAULT 'jina',
  ADD COLUMN IF NOT EXISTS embedding_version TEXT NOT NULL DEFAULT 'v3';

ALTER TABLE public.scheme_embeddings
  ALTER COLUMN embedding TYPE halfvec(1024) USING NULL,
  ALTER COLUMN embedding_model SET DEFAULT 'jina-embeddings-v3',
  ALTER COLUMN embedding_dimensions DROP DEFAULT;

ALTER TABLE public.scheme_embeddings
  DROP CONSTRAINT IF EXISTS scheme_embeddings_embedding_dimensions_check;

ALTER TABLE public.scheme_embeddings
  ALTER COLUMN embedding_dimensions SET DEFAULT 1024,
  ADD CONSTRAINT scheme_embeddings_embedding_dimensions_check CHECK (embedding_dimensions = 1024);

CREATE INDEX idx_scheme_embeddings_hnsw
  ON public.scheme_embeddings
  USING hnsw (embedding halfvec_cosine_ops)
  WITH (m = 16, ef_construction = 64);

-- Migrate document_chunks to Jina Embeddings v3 (1024-dim halfvec)
ALTER TABLE public.document_chunks
  ADD COLUMN IF NOT EXISTS embedding_provider TEXT NOT NULL DEFAULT 'jina',
  ADD COLUMN IF NOT EXISTS embedding_version TEXT NOT NULL DEFAULT 'v3';

UPDATE public.document_chunks SET embedding = NULL WHERE embedding IS NOT NULL;

ALTER TABLE public.document_chunks
  ALTER COLUMN embedding TYPE halfvec(1024) USING NULL,
  ALTER COLUMN embedding_model SET DEFAULT 'jina-embeddings-v3',
  ALTER COLUMN embedding_dimensions SET DEFAULT 1024;

CREATE INDEX IF NOT EXISTS idx_document_chunks_hnsw
  ON public.document_chunks
  USING hnsw (embedding halfvec_cosine_ops)
  WITH (m = 16, ef_construction = 64);

-- Recreate match_schemes RPC for halfvec(1024)
DROP FUNCTION IF EXISTS public.match_schemes(halfvec, INTEGER, TEXT, TEXT);

CREATE OR REPLACE FUNCTION public.match_schemes(
  query_embedding halfvec(1024),
  match_count INTEGER DEFAULT 5,
  filter_level TEXT DEFAULT NULL,
  filter_state TEXT DEFAULT NULL
)
RETURNS TABLE (
  scheme_id UUID,
  external_id TEXT,
  slug TEXT,
  name TEXT,
  ministry TEXT,
  level VARCHAR,
  state TEXT,
  category VARCHAR,
  official_url TEXT,
  chunk_text TEXT,
  similarity DOUBLE PRECISION
)
LANGUAGE sql
STABLE
AS $$
  SELECT
    s.id AS scheme_id,
    s.external_id,
    s.slug,
    s.name,
    s.ministry,
    s.level,
    s.state,
    s.category,
    s.official_url,
    se.chunk_text,
    1 - (se.embedding <=> query_embedding) AS similarity
  FROM public.scheme_embeddings se
  JOIN public.schemes s ON s.id = se.scheme_id
  WHERE
    se.embedding_model = 'jina-embeddings-v3'
    AND (filter_level IS NULL OR s.level = filter_level)
    AND (filter_state IS NULL OR s.state IS NULL OR s.state = filter_state)
  ORDER BY se.embedding <=> query_embedding
  LIMIT match_count;
$$;

-- Add private document chunk similarity search RPC (user_id isolated)
CREATE OR REPLACE FUNCTION public.match_document_chunks(
  query_embedding halfvec(1024),
  p_user_id UUID,
  match_count INTEGER DEFAULT 5
)
RETURNS TABLE (
  chunk_id UUID,
  document_id UUID,
  page_number INTEGER,
  chunk_text TEXT,
  similarity DOUBLE PRECISION
)
LANGUAGE sql
STABLE
AS $$
  SELECT
    dc.id AS chunk_id,
    dc.document_id,
    dc.page_number,
    dc.chunk_text,
    1 - (dc.embedding <=> query_embedding) AS similarity
  FROM public.document_chunks dc
  WHERE dc.user_id = p_user_id
    AND dc.embedding IS NOT NULL
  ORDER BY dc.embedding <=> query_embedding
  LIMIT match_count;
$$;

GRANT EXECUTE ON FUNCTION public.match_schemes(halfvec, INTEGER, TEXT, TEXT) TO anon, authenticated, service_role;
GRANT EXECUTE ON FUNCTION public.match_document_chunks(halfvec, UUID, INTEGER) TO authenticated, service_role;
