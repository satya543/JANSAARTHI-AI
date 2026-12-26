-- JANSAARTHI-AI V3: Additive Platform Transformation Tables, Indexes & RLS
-- Preserves all 14 core tables and existing 10,494 schemes + Jina v3 1024-dim embeddings.

-- 1. Email OTP Verification Records (hashed 6-digit codes, 5-min expiry, single-use)
CREATE TABLE IF NOT EXISTS public.auth_otps (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email TEXT NOT NULL,
  user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
  purpose VARCHAR(24) NOT NULL CHECK (purpose IN ('register', 'login', 'reset')),
  otp_hash TEXT NOT NULL,
  attempts INTEGER NOT NULL DEFAULT 0,
  max_attempts INTEGER NOT NULL DEFAULT 5,
  is_used BOOLEAN NOT NULL DEFAULT FALSE,
  invalidated BOOLEAN NOT NULL DEFAULT FALSE,
  ip_address TEXT,
  expires_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  used_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_auth_otps_email_purpose ON public.auth_otps(email, purpose, created_at DESC);

-- 2. Shared Multi-Worker Rate Limiting Buckets + Atomic Check RPC
CREATE TABLE IF NOT EXISTS public.rate_limit_buckets (
  bucket_key TEXT PRIMARY KEY,
  attempt_count INTEGER NOT NULL DEFAULT 0,
  window_start TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE OR REPLACE FUNCTION public.check_rate_limit(
  p_key TEXT,
  p_max_requests INTEGER,
  p_window_seconds INTEGER
)
RETURNS TABLE (
  allowed BOOLEAN,
  current_count INTEGER,
  retry_after_seconds INTEGER
)
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
  v_now TIMESTAMPTZ := NOW();
  v_window_interval INTERVAL := make_interval(secs => p_window_seconds);
  v_count INTEGER;
  v_window_start TIMESTAMPTZ;
  v_retry INTEGER;
BEGIN
  INSERT INTO public.rate_limit_buckets (bucket_key, attempt_count, window_start, updated_at)
  VALUES (p_key, 1, v_now, v_now)
  ON CONFLICT (bucket_key) DO UPDATE
  SET
    attempt_count = CASE
      WHEN rate_limit_buckets.window_start + v_window_interval <= v_now THEN 1
      ELSE rate_limit_buckets.attempt_count + 1
    END,
    window_start = CASE
      WHEN rate_limit_buckets.window_start + v_window_interval <= v_now THEN v_now
      ELSE rate_limit_buckets.window_start
    END,
    updated_at = v_now
  RETURNING rate_limit_buckets.attempt_count, rate_limit_buckets.window_start
  INTO v_count, v_window_start;

  IF v_count > p_max_requests THEN
    v_retry := GREATEST(1, CEIL(EXTRACT(EPOCH FROM (v_window_start + v_window_interval - v_now)))::INTEGER);
    RETURN QUERY SELECT FALSE, v_count, v_retry;
  ELSE
    RETURN QUERY SELECT TRUE, v_count, 0;
  END IF;
END;
$$;

-- 3. User Preferences & Saved Scheme Searches
CREATE TABLE IF NOT EXISTS public.user_preferences (
  user_id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  preferred_state TEXT,
  beneficiary_category TEXT,
  saved_filters JSONB NOT NULL DEFAULT '{}'::jsonb,
  document_ai_consent BOOLEAN NOT NULL DEFAULT FALSE,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Intelligent Form Assistant Extractions & Drafts
CREATE TABLE IF NOT EXISTS public.form_extractions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  form_name TEXT NOT NULL,
  source_document_id UUID REFERENCES public.documents(id) ON DELETE SET NULL,
  identified_fields JSONB NOT NULL DEFAULT '[]'::jsonb,
  mapped_fields JSONB NOT NULL DEFAULT '[]'::jsonb,
  missing_fields JSONB NOT NULL DEFAULT '[]'::jsonb,
  draft_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
  user_approved BOOLEAN NOT NULL DEFAULT FALSE,
  status VARCHAR(30) NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'reviewed', 'approved', 'downloaded')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_form_extractions_user ON public.form_extractions(user_id);

-- 5. AI Usage & Gemini Token/Cost Aggregates (No PII or raw prompts stored)
CREATE TABLE IF NOT EXISTS public.ai_usage_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  provider TEXT NOT NULL,
  model TEXT NOT NULL,
  category TEXT NOT NULL DEFAULT 'rag_chat',
  endpoint TEXT,
  input_tokens INTEGER NOT NULL DEFAULT 0,
  output_tokens INTEGER NOT NULL DEFAULT 0,
  total_tokens INTEGER NOT NULL DEFAULT 0,
  is_estimated BOOLEAN NOT NULL DEFAULT FALSE,
  estimated_cost_usd NUMERIC(12, 6) NOT NULL DEFAULT 0,
  latency_ms INTEGER NOT NULL DEFAULT 0,
  success BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ai_usage_logs_created ON public.ai_usage_logs(created_at DESC);

-- 6. Monitoring Alerts & History
CREATE TABLE IF NOT EXISTS public.monitoring_alerts (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  alert_type TEXT NOT NULL,
  severity VARCHAR(20) NOT NULL CHECK (severity IN ('info', 'warning', 'critical')),
  title TEXT NOT NULL,
  message TEXT NOT NULL,
  status VARCHAR(20) NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'acknowledged', 'resolved')),
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  acknowledged_by UUID REFERENCES auth.users(id) ON DELETE SET NULL,
  resolved_by UUID REFERENCES auth.users(id) ON DELETE SET NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_monitoring_alerts_status ON public.monitoring_alerts(status, created_at DESC);

-- 7. Admin Audit Logs
CREATE TABLE IF NOT EXISTS public.admin_audit_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  admin_user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  action TEXT NOT NULL,
  target_resource TEXT,
  ip_address TEXT,
  details JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_admin_audit_logs_created ON public.admin_audit_logs(created_at DESC);

-- 8. Full-Text Search Index on public.schemes for Hybrid Retrieval
ALTER TABLE public.schemes
  ADD COLUMN IF NOT EXISTS search_tsv tsvector
  GENERATED ALWAYS AS (
    to_tsvector(
      'english',
      coalesce(name, '') || ' ' ||
      coalesce(category, '') || ' ' ||
      coalesce(ministry, '') || ' ' ||
      coalesce(state, '') || ' ' ||
      coalesce(benefit_summary, '') || ' ' ||
      coalesce(description, '')
    )
  ) STORED;

CREATE INDEX IF NOT EXISTS idx_schemes_search_tsv ON public.schemes USING gin(search_tsv);

-- Hybrid Full-Text Search RPC for schemes
CREATE OR REPLACE FUNCTION public.search_schemes_fts(
  query_text TEXT,
  match_count INTEGER DEFAULT 20,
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
  benefit_summary TEXT,
  rank DOUBLE PRECISION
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
    s.benefit_summary,
    ts_rank_cd(s.search_tsv, plainto_tsquery('english', query_text)) AS rank
  FROM public.schemes s
  WHERE
    s.search_tsv @@ plainto_tsquery('english', query_text)
    AND (filter_level IS NULL OR s.level = filter_level)
    AND (filter_state IS NULL OR s.state IS NULL OR s.state = filter_state)
  ORDER BY rank DESC
  LIMIT match_count;
$$;

-- 9. Row Level Security (RLS)
ALTER TABLE public.auth_otps ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.rate_limit_buckets ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.user_preferences ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.form_extractions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ai_usage_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.monitoring_alerts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.admin_audit_logs ENABLE ROW LEVEL SECURITY;

-- Citizen owner-only policies
DROP POLICY IF EXISTS "Users manage own preferences" ON public.user_preferences;
CREATE POLICY "Users manage own preferences" ON public.user_preferences
  FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users manage own form_extractions" ON public.form_extractions;
CREATE POLICY "Users manage own form_extractions" ON public.form_extractions
  FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

-- Service-role only tables (no anon/authenticated policies -> denied by default under RLS)
GRANT SELECT, INSERT, UPDATE, DELETE ON public.user_preferences TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.form_extractions TO authenticated;
GRANT ALL ON ALL TABLES IN SCHEMA public TO service_role;
GRANT EXECUTE ON FUNCTION public.check_rate_limit(TEXT, INTEGER, INTEGER) TO service_role;
GRANT EXECUTE ON FUNCTION public.search_schemes_fts(TEXT, INTEGER, TEXT, TEXT) TO anon, authenticated, service_role;
