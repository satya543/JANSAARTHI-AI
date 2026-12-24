-- Grant PostgREST schema & table privileges for anon and authenticated roles
-- RLS policies in 001_initial_schema.sql enforce row-level isolation.

GRANT USAGE ON SCHEMA public TO anon, authenticated, service_role;

-- Public scheme tables: readable by anon & authenticated
GRANT SELECT ON public.schemes TO anon, authenticated;
GRANT SELECT ON public.scheme_sources TO anon, authenticated;
GRANT SELECT ON public.scheme_embeddings TO anon, authenticated;
GRANT SELECT ON public.scheme_sync_history TO anon, authenticated;
GRANT EXECUTE ON FUNCTION public.match_schemes(halfvec, INTEGER, TEXT, TEXT) TO anon, authenticated, service_role;

-- Private citizen tables: authenticated users only (enforced by auth.uid() RLS)
GRANT SELECT, INSERT, UPDATE, DELETE ON public.profiles TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.documents TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.document_chunks TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.document_versions TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.applications TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.eligibility_assessments TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.checklists TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.chat_sessions TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.chat_messages TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.notifications TO authenticated;

-- Service role full access
GRANT ALL ON ALL TABLES IN SCHEMA public TO service_role;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO service_role;
GRANT ALL ON ALL FUNCTIONS IN SCHEMA public TO service_role;
