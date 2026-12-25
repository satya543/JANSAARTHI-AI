-- JANSAARTHI-AI: Initial Supabase PostgreSQL + pgvector Schema
-- 14 Core Tables + Indexes + Vector Search RPC + Row Level Security (RLS)

CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS vector;

-- 1. profiles (linked to auth.users)
CREATE TABLE IF NOT EXISTS public.profiles (
  id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  full_name VARCHAR(160) NOT NULL DEFAULT '',
  email VARCHAR(200),
  phone VARCHAR(24),
  state VARCHAR(80),
  district VARCHAR(100),
  annual_income INTEGER CHECK (annual_income IS NULL OR annual_income >= 0),
  category VARCHAR(40),
  occupation VARCHAR(80),
  preferred_language VARCHAR(10) NOT NULL DEFAULT 'en' CHECK (preferred_language IN ('en', 'hi', 'te')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. schemes (Central & State Government Welfare Register)
CREATE TABLE IF NOT EXISTS public.schemes (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  external_id TEXT UNIQUE NOT NULL,
  slug TEXT UNIQUE NOT NULL,
  code VARCHAR(80),
  name TEXT NOT NULL,
  ministry TEXT,
  level VARCHAR(30) NOT NULL DEFAULT 'Central' CHECK (level IN ('Central', 'State', 'UT', 'Unknown')),
  state TEXT,
  category VARCHAR(120),
  benefit_summary TEXT,
  description TEXT,
  eligibility_rules JSONB NOT NULL DEFAULT '{}'::jsonb,
  required_documents JSONB NOT NULL DEFAULT '[]'::jsonb,
  official_url TEXT,
  source_name TEXT NOT NULL DEFAULT 'urbanmorph/schemes',
  source_url TEXT,
  license_attribution TEXT,
  content_hash TEXT NOT NULL,
  missing_fields JSONB NOT NULL DEFAULT '[]'::jsonb,
  conflicting_sources JSONB NOT NULL DEFAULT '[]'::jsonb,
  published_at TIMESTAMPTZ,
  source_updated_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_schemes_level ON public.schemes(level);
CREATE INDEX IF NOT EXISTS idx_schemes_state ON public.schemes(state);
CREATE INDEX IF NOT EXISTS idx_schemes_category ON public.schemes(category);
CREATE INDEX IF NOT EXISTS idx_schemes_content_hash ON public.schemes(content_hash);

-- 3. scheme_sources (Provenance & multi-source attribution)
CREATE TABLE IF NOT EXISTS public.scheme_sources (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  scheme_id UUID NOT NULL REFERENCES public.schemes(id) ON DELETE CASCADE,
  source_name TEXT NOT NULL,
  source_record_id TEXT,
  source_url TEXT,
  raw_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
  fetched_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE(scheme_id, source_name, source_record_id)
);

CREATE INDEX IF NOT EXISTS idx_scheme_sources_scheme ON public.scheme_sources(scheme_id);

-- 4. scheme_embeddings (Gemini gemini-embedding-001 @ 768-dim halfvec + HNSW cosine)
CREATE TABLE IF NOT EXISTS public.scheme_embeddings (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  scheme_id UUID NOT NULL REFERENCES public.schemes(id) ON DELETE CASCADE,
  chunk_index INTEGER NOT NULL DEFAULT 0,
  chunk_text TEXT NOT NULL,
  embedding halfvec(768) NOT NULL,
  embedding_model TEXT NOT NULL DEFAULT 'gemini-embedding-001',
  embedding_dimensions INTEGER NOT NULL DEFAULT 768 CHECK (embedding_dimensions = 768),
  content_hash TEXT NOT NULL,
  generated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE(scheme_id, chunk_index, embedding_model)
);

CREATE INDEX IF NOT EXISTS idx_scheme_embeddings_hnsw
  ON public.scheme_embeddings
  USING hnsw (embedding halfvec_cosine_ops)
  WITH (m = 16, ef_construction = 64);

CREATE INDEX IF NOT EXISTS idx_scheme_embeddings_hash ON public.scheme_embeddings(content_hash);

-- 5. documents (Private Citizen Vault Documents)
CREATE TABLE IF NOT EXISTS public.documents (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  file_name VARCHAR(255) NOT NULL,
  document_type VARCHAR(80) NOT NULL,
  mime_type VARCHAR(100),
  file_size_bytes BIGINT CHECK (file_size_bytes IS NULL OR file_size_bytes >= 0),
  storage_bucket TEXT NOT NULL DEFAULT 'citizen-documents',
  storage_path TEXT NOT NULL,
  status VARCHAR(40) NOT NULL DEFAULT 'processing' CHECK (status IN ('processing', 'verified', 'needs_review', 'failed')),
  extracted_data JSONB NOT NULL DEFAULT '{}'::jsonb,
  notes TEXT,
  uploaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_documents_user ON public.documents(user_id);

-- 6. document_chunks (Private OCR chunks & embeddings)
CREATE TABLE IF NOT EXISTS public.document_chunks (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  document_id UUID NOT NULL REFERENCES public.documents(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  page_number INTEGER NOT NULL DEFAULT 1,
  chunk_index INTEGER NOT NULL DEFAULT 0,
  chunk_text TEXT NOT NULL,
  embedding halfvec(768),
  embedding_model TEXT DEFAULT 'gemini-embedding-001',
  embedding_dimensions INTEGER DEFAULT 768,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_document_chunks_user ON public.document_chunks(user_id);
CREATE INDEX IF NOT EXISTS idx_document_chunks_doc ON public.document_chunks(document_id);

-- 7. applications (Citizen Scheme Applications)
CREATE TABLE IF NOT EXISTS public.applications (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  reference_number VARCHAR(60) UNIQUE NOT NULL,
  user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  scheme_id UUID REFERENCES public.schemes(id) ON DELETE SET NULL,
  scheme_name TEXT NOT NULL,
  status VARCHAR(40) NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'submitted', 'under_review', 'approved', 'action_required')),
  form_data JSONB NOT NULL DEFAULT '{}'::jsonb,
  attached_document_ids JSONB NOT NULL DEFAULT '[]'::jsonb,
  timeline JSONB NOT NULL DEFAULT '[]'::jsonb,
  submitted_at TIMESTAMPTZ,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_applications_user ON public.applications(user_id);

-- 8. eligibility_assessments
CREATE TABLE IF NOT EXISTS public.eligibility_assessments (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  input_profile JSONB NOT NULL DEFAULT '{}'::jsonb,
  matched_schemes JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_eligibility_user ON public.eligibility_assessments(user_id);

-- 9. checklists
CREATE TABLE IF NOT EXISTS public.checklists (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  scheme_id UUID REFERENCES public.schemes(id) ON DELETE SET NULL,
  scheme_name TEXT NOT NULL,
  items JSONB NOT NULL DEFAULT '[]'::jsonb,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_checklists_user ON public.checklists(user_id);

-- 10. chat_sessions
CREATE TABLE IF NOT EXISTS public.chat_sessions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  title TEXT NOT NULL DEFAULT 'New Citizen Session',
  language VARCHAR(10) NOT NULL DEFAULT 'en',
  scheme_id UUID REFERENCES public.schemes(id) ON DELETE SET NULL,
  document_id UUID REFERENCES public.documents(id) ON DELETE SET NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_user ON public.chat_sessions(user_id);

-- 11. chat_messages
CREATE TABLE IF NOT EXISTS public.chat_messages (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  session_id UUID NOT NULL REFERENCES public.chat_sessions(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  role VARCHAR(20) NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
  content TEXT NOT NULL,
  citations JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_chat_messages_session ON public.chat_messages(session_id);

-- 12. notifications
CREATE TABLE IF NOT EXISTS public.notifications (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  title TEXT NOT NULL,
  body TEXT NOT NULL,
  is_read BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_notifications_user ON public.notifications(user_id);

-- 13. document_versions
CREATE TABLE IF NOT EXISTS public.document_versions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  document_id UUID NOT NULL REFERENCES public.documents(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  version_number INTEGER NOT NULL DEFAULT 1,
  storage_path TEXT NOT NULL,
  extracted_data JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_document_versions_doc ON public.document_versions(document_id);

-- 14. scheme_sync_history (Urbanmorph & dataset release tracking)
CREATE TABLE IF NOT EXISTS public.scheme_sync_history (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  source_name TEXT NOT NULL DEFAULT 'urbanmorph/schemes',
  release_tag TEXT,
  release_hash TEXT,
  status VARCHAR(30) NOT NULL CHECK (status IN ('checked', 'no_change', 'synced', 'failed')),
  records_discovered INTEGER NOT NULL DEFAULT 0,
  records_processed INTEGER NOT NULL DEFAULT 0,
  records_inserted INTEGER NOT NULL DEFAULT 0,
  records_updated INTEGER NOT NULL DEFAULT 0,
  records_skipped INTEGER NOT NULL DEFAULT 0,
  records_failed INTEGER NOT NULL DEFAULT 0,
  records_embedded INTEGER NOT NULL DEFAULT 0,
  details JSONB NOT NULL DEFAULT '{}'::jsonb,
  started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  completed_at TIMESTAMPTZ
);

-- Vector Similarity Search RPC (halfvec(768) cosine)
CREATE OR REPLACE FUNCTION public.match_schemes(
  query_embedding halfvec(768),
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
    (filter_level IS NULL OR s.level = filter_level)
    AND (filter_state IS NULL OR s.state IS NULL OR s.state = filter_state)
  ORDER BY se.embedding <=> query_embedding
  LIMIT match_count;
$$;

-- ============================================================
-- ROW LEVEL SECURITY (RLS) POLICIES
-- ============================================================

ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.schemes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.scheme_sources ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.scheme_embeddings ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.document_chunks ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.applications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.eligibility_assessments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.checklists ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chat_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chat_messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.document_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.scheme_sync_history ENABLE ROW LEVEL SECURITY;

-- Public read-only access to schemes & embeddings
DROP POLICY IF EXISTS "Public read schemes" ON public.schemes;
CREATE POLICY "Public read schemes" ON public.schemes FOR SELECT TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "Public read scheme_sources" ON public.scheme_sources;
CREATE POLICY "Public read scheme_sources" ON public.scheme_sources FOR SELECT TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "Public read scheme_embeddings" ON public.scheme_embeddings;
CREATE POLICY "Public read scheme_embeddings" ON public.scheme_embeddings FOR SELECT TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "Public read scheme_sync_history" ON public.scheme_sync_history;
CREATE POLICY "Public read scheme_sync_history" ON public.scheme_sync_history FOR SELECT TO anon, authenticated USING (true);

-- Strict owner-only policies for all private citizen tables
DROP POLICY IF EXISTS "Users manage own profile" ON public.profiles;
CREATE POLICY "Users manage own profile" ON public.profiles
  FOR ALL TO authenticated USING (auth.uid() = id) WITH CHECK (auth.uid() = id);

DROP POLICY IF EXISTS "Users manage own documents" ON public.documents;
CREATE POLICY "Users manage own documents" ON public.documents
  FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users manage own document_chunks" ON public.document_chunks;
CREATE POLICY "Users manage own document_chunks" ON public.document_chunks
  FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users manage own document_versions" ON public.document_versions;
CREATE POLICY "Users manage own document_versions" ON public.document_versions
  FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users manage own applications" ON public.applications;
CREATE POLICY "Users manage own applications" ON public.applications
  FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users manage own eligibility" ON public.eligibility_assessments;
CREATE POLICY "Users manage own eligibility" ON public.eligibility_assessments
  FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users manage own checklists" ON public.checklists;
CREATE POLICY "Users manage own checklists" ON public.checklists
  FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users manage own chat_sessions" ON public.chat_sessions;
CREATE POLICY "Users manage own chat_sessions" ON public.chat_sessions
  FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users manage own chat_messages" ON public.chat_messages;
CREATE POLICY "Users manage own chat_messages" ON public.chat_messages
  FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users manage own notifications" ON public.notifications;
CREATE POLICY "Users manage own notifications" ON public.notifications
  FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
