# JANSAARTHI-AI V5.0 — Database Migrations Status

1. `001_initial_schema.sql`: **Applied** (14 core tables + RLS).
2. `002_grants.sql`: **Applied** (PostgREST role grants).
3. `003_jina_embeddings_v3.sql`: **Applied** (`10,494` `halfvec(1024)` Jina v3 vectors + `match_schemes` RPC).
4. `004_v3_platform_tables.sql`: **Pending Manual Apply in Supabase SQL Editor** — creates `auth_otps`, `rate_limit_buckets`, `check_rate_limit()`, `user_preferences`, `form_extractions`, `ai_usage_logs`, `monitoring_alerts`, `admin_audit_logs`, and `search_schemes_fts()`.
