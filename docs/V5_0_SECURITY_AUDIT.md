# JANSAARTHI-AI V5.0 — Security Audit

- **Secrets & `.gitignore`:** Zero `.env` files or API keys tracked in Git; `frontend/.env` is gitignored and holds only `VITE_API_BASE_URL`, `VITE_AI_BASE_URL`, `VITE_USE_MOCK_API`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_PUBLISHABLE_KEY`.
- **Authentication & OTP:** Supabase Auth (`ES256` JWKS verification) + 6-digit HMAC-SHA256 OTP (`secrets.randbelow`, 5-min TTL, max 5 attempts, single-use, anti-enumeration) + 5 attempts / 60s rate limiting (`429` + `Retry-After`).
- **Authorization & RLS:** Every private table enforces `auth.uid()` ownership; Admin endpoints enforce server-side `require_admin` RBAC + audit logging.
- **AI Security:** Untrusted document text wrapped in `<untrusted_document_data>` delimiters; PII redaction active on backend logs and monitoring request ring buffer.
