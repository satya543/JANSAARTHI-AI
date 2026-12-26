# JANSAARTHI-AI V3.1 — Registration & Login Failure Root Cause

**Date:** 2026-12-26  
**Branch:** `feature/v3-platform-transformation`

---

## 1. Exact Failures Reproduced Against Live Supabase

### Evidence 1 — Live `auth.sign_up` Response
```
SIGNUP ERR: AuthApiError email rate limit exceeded
```
Supabase's built-in default email service enforces a strict hourly email limit when custom SMTP is not configured in the Supabase project dashboard. When hit, `SupabaseAuthAdapter.sign_up` caught the exception and returned a generic `401 Registration failed`.

### Evidence 2 — Live `auth.users` Inspection
```
auth.users status: 200 count: 2
  user: a83e900f-c472-4537-922b-678ea096606b confirmed: False provider: email
  user: 6cebb58b-acf1-43bb-819d-42ebd102aca6 confirmed: False provider: email
```
Both existing citizen accounts in Supabase Auth have **`email_confirmed_at = null` (`confirmed: False`)**, and `public.profiles` has **`0` rows**.

### Evidence 3 — Why Login Displayed `"Invalid email or password"`
`SupabaseAuthAdapter.sign_in` caught **all** exceptions from `sign_in_with_password` and blindly raised `UnauthorizedError("Invalid email or password", "invalid_credentials")` — even when the actual Supabase error was **`Email not confirmed`** or **`email rate limit exceeded`**.

### Evidence 4 — Why `sign_up` Misclassified Email-Confirmation Signups
When Supabase Auth created a user with email confirmation required (`response.user` present, `response.session` is `None`), `SupabaseAuthAdapter.sign_up` raised `ConflictError("An account with this email already exists; please log in")`.

### Evidence 5 — Frontend Password & Payload Mismatch
- `RegisterPage.jsx` validated `password.min(6)` (without requiring a letter + digit), whereas backend `RegisterRequest` requires `min_length=8` plus at least one letter and one digit (`422 validation_error`).
- `RegisterPage.jsx` sent `fullName`, `state`, `preferredLanguage`, whereas backend `RegisterRequest` uses `extra="forbid"` and only accepts `full_name`, `email`, `phone`, `password` (`422 validation_error`).

---

## 2. Permanent Fix Strategy
1. **Specific Error Classification in `SupabaseAuthAdapter`:**
   - Distinguish `email_not_verified` (`Email not confirmed`), `email_rate_limit` (`email rate limit exceeded`), `email_already_registered`, and `invalid_credentials`.
   - Use Supabase Auth Admin API fallback (`email_confirm=False` → send 6-digit OTP via Gmail SMTP → `email_confirm=True` only after OTP verification) when needed so registration never gets stuck on Supabase's default hourly email limit.
2. **Idempotent `public.profiles` Synchronization:**
   - Sync only columns that exist in live `public.profiles` (`id`, `full_name`, `email`, `phone`, `state`, `preferred_language`, `updated_at`).
3. **RegisterRequest & RegisterPage Alignment:**
   - Accept optional `state` and `preferred_language` on `RegisterRequest`, update frontend password validation to min 8 chars + letter + digit, and map fields cleanly.
4. **Complete V3 Editorial Redesign:**
   - Transform `LoginPage.jsx`, `RegisterPage.jsx`, `ForgotPasswordPage.jsx`, `VerifyOtpPage.jsx`, and `DashboardPage.jsx` from dark `#070B0E` into the cohesive V3 Deep Forest (`#173B32`) / Warm Ivory (`#F8F6EF`) / Antique Gold (`#B99B5C`) palette with multi-step registration and clear error classification.
