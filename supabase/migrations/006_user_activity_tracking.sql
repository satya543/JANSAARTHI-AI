-- Privacy-safe active-user timestamps for shared Grafana counts.
-- Additive only: this does not alter or remove existing application data.
CREATE TABLE IF NOT EXISTS public.user_activity (
    user_id uuid PRIMARY KEY REFERENCES auth.users (id) ON DELETE CASCADE,
    last_seen_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS user_activity_last_seen_at_idx
    ON public.user_activity (last_seen_at DESC);

ALTER TABLE public.user_activity ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.user_activity FROM PUBLIC, anon, authenticated;
GRANT ALL ON TABLE public.user_activity TO service_role;
