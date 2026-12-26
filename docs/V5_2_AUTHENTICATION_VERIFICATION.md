# JANSAARTHI-AI V5.2 — Authentication & OTP Verification

- **Supabase Auth Integration:** Verified live login (`POST /api/v1/auth/login` -> `200 OK` with RS256/ES256 JWKS JWT verification) and protected route enforcement (`/dashboard` redirects unauthenticated users to `/login`).
- **6-Digit Email OTP:** Preserved V5.1 `POST /api/v1/auth/register/initiate`, `POST /api/v1/auth/login/initiate`, `POST /api/v1/auth/otp/verify`, and `POST /api/v1/auth/otp/resend` with Gmail SMTP (`smtp.gmail.com:587`) and rate-limiting (`5` attempts per `60s`).
- **Profile Enum Resilience:** Normalized `category` and `gender` in `UserOut` and `ProfileUpdateRequest` so existing profiles with uppercase values (`OBC`, `General`) never trigger HTTP 500 `ResponseValidationError`.
