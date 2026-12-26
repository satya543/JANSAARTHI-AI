# JANSAARTHI-AI V5.1 — Database Recovery & Docker Orchestration Report

- **Distinct DB Error Classification (`gateway.py`):** `_translate_db_error()` now differentiates `database_table_missing` (`PGRST205`), `database_schema_mismatch` (`PGRST204`), `database_permission_denied` (`42501`), `database_timeout` (`504`), and `database_connection_failed` (`503`).
- **Docker Desktop & OCR Auto-Start:** `start-docker.ps1` / `stop-docker.ps1` / `check-docker.ps1` detect `Docker Desktop.exe` in both `%LOCALAPPDATA%\Programs\DockerDesktop\` and `C:\Program Files\Docker\Docker\`, wait for `docker info`, and start `docker/ocr-compose.yml` (`jansaarthi-ocr` passed health check during `start-all.ps1` execution).
- **Hosted vs Local Supabase:** `start-all.ps1` supports `-SupabaseMode CLOUD` (default, hosted Supabase) and `-SupabaseMode LOCAL` (requires Supabase CLI, not currently installed on this machine).
- **Pending Manual SQL:** Apply `supabase/migrations/004_v3_platform_tables.sql` in the Supabase SQL Editor for persistent DB storage of `auth_otps`, `rate_limit_buckets`, `form_extractions`, `ai_usage_logs`, `monitoring_alerts`, `admin_audit_logs`, and `user_preferences`.
