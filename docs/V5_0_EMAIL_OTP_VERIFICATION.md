# JANSAARTHI-AI V5.0 — Email OTP Verification Architecture & Status

## 1. End-to-End Pipeline
1. Citizen submits registration in `RegisterPage.jsx` -> `POST /api/v1/auth/register/initiate`.
2. Backend `OTPService.issue_otp()` generates a cryptographically secure 6-digit numeric code (`secrets.randbelow(1_000_000)`), stores only its HMAC-SHA256 hash in `public.auth_otps` (5-minute TTL, max 5 attempts, single-use, invalidates prior OTPs), and sends a branded HTML + text email with subject **`JANSAARTHI-AI — Your Email Verification Code`** via Gmail SMTP (`smtp.gmail.com:587`, STARTTLS, `EMAIL_NAME` / `EMAIL_PASSWORD`).
3. Frontend redirects to `/verify-otp` (`VerifyOtpPage.jsx`) showing masked email, 6 individual digit boxes with auto-focus/backspace/paste support, 5-minute countdown, resend cooldown, and "Change Email" option.
4. On `POST /api/v1/auth/otp/verify`, backend verifies the HMAC digest, marks the OTP consumed, confirms the user in Supabase Auth (`create_and_confirm_user_via_admin`), synchronizes `public.profiles`, and returns the authenticated session JWT.

## 2. Live Verification Evidence
- **Gmail SMTP Authentication (`smtp.gmail.com:587`):** `GMAIL_SMTP_AUTH: OK` (live verified).
- **Rate Limiting (`5 attempts / 60s`):** Tested on `/auth/register/initiate`, `/auth/login`, `/auth/otp/send`, `/auth/otp/verify`, `/auth/otp/resend`, `/auth/forgot-password`, `/auth/reset-password` (HTTP `429` + `Retry-After`).
- **Pending Live Database Step:** `public.auth_otps` and `public.rate_limit_buckets` currently return `404` on live Supabase until `supabase/migrations/004_v3_platform_tables.sql` is executed in the Supabase SQL Editor.
