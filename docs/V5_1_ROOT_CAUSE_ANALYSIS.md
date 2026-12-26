# JANSAARTHI-AI V5.1 — Root Cause Analysis

**Date:** 2026-12-26  
**Branch:** `feature/v5-1-infrastructure-auth-ui-recovery`

---

## 1. Why Registration Displayed `"The database is currently unavailable. Please try again later."`
- `check-services.ps1` probed `public.schemes?select=id&limit=1` (`200 OK`) and reported `DATABASE: CONNECTED`.
- However, `POST /api/v1/auth/register/initiate` queried `public.auth_otps` via `OTPService.issue_otp()`.
- Because `supabase/migrations/004_v3_platform_tables.sql` had not been applied in the hosted Supabase SQL Editor, PostgREST returned `PGRST205` (`Could not find the table 'public.auth_otps' in the schema cache`).
- `backend/app/integrations/supabase/gateway.py:_translate_db_error()` mapped **every** unrecognized PostgREST exception to `DatabaseUnavailableError("The database is currently unavailable. Please try again later.")`.

## 2. Why Docker Desktop Did Not Auto-Start in V5.0
- `docker.exe` is installed in the user-local path `C:\Users\J SATYA\AppData\Local\Programs\DockerDesktop\resources\bin\docker.exe`, and Docker Desktop is at `C:\Users\J SATYA\AppData\Local\Programs\DockerDesktop\Docker Desktop.exe`.
- `start-all.ps1` only checked `C:\Program Files\Docker\Docker\Docker Desktop.exe`.

## 3. Supabase CLI Status
- `supabase` CLI is not installed on this Windows machine (`Get-Command supabase` returned empty). The project connects to hosted Cloud Supabase (`https://dmnvahgyinxkbvhtkckz.supabase.co`). Startup scripts explicitly distinguish `CLOUD` vs `LOCAL` mode and report when `supabase` CLI is absent.

## 4. Mandatory Email OTP Enforcement
- `RegisterPage.jsx` now exclusively calls `authService.initiateRegister()` (`POST /api/v1/auth/register/initiate`), which never returns an access token or creates an authenticated session, and redirects to `/verify-otp`.
- `OTPService` validates the SMTP `sendmail()` return dictionary and, when `public.auth_otps` is missing (`database_table_missing`) in non-production dev mode, uses a process-local HMAC-hashed OTP store with a clear warning so live Gmail SMTP OTP delivery can still be verified end-to-end.
