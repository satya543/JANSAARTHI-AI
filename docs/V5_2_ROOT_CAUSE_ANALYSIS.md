# JANSAARTHI-AI V5.2 — Root Cause Analysis

## Issue A — Eligibility `"Database schema mismatch detected."`
- **Expected behavior:** Submitting the Eligibility Wizard evaluates candidate schemes and returns real eligible/partial matches from `public.schemes` while persisting the assessment in `public.eligibility_assessments`.
- **Actual behavior:** `POST /api/v1/eligibility/assess` returned HTTP 500 with `"Database schema mismatch detected."` (`database_schema_mismatch`, PostgREST `PGRST204`).
- **Failing component:** `backend/app/services/eligibility_service.py` & `backend/app/repositories/eligibility.py`.
- **Root cause:**
  1. Live `public.eligibility_assessments` columns are `(id, user_id, input_profile, matched_schemes, created_at)`, whereas `EligibilityService.assess()` inserted `scheme_id`, `scheme_slug`, `scheme_name`, `status`, `eligible`, `score`, `matched_criteria`, `unmet_criteria`, `missing_information`, `profile_snapshot`.
  2. `EligibilityService._evaluate()` read `scheme.get("eligibility_criteria")` instead of live `eligibility_rules`.
  3. `EligibilityProfileOverride` rejected uppercase enum values like `'OBC'` or `'Female'` with HTTP 422.
- **Fix implemented:**
  - Updated `EligibilityService.assess()` to persist one structured row (`user_id`, `input_profile`, `matched_schemes`, `created_at`) and unpack `matched_schemes` in `history()` and `get_assessment()`.
  - Updated `EligibilityService._evaluate()` to read `eligibility_rules` and support `age` and `beneficiary_categories` (`woman`, `student`, `farmer`, `disability`).
  - Added enum case normalization in `EligibilityProfileOverride` and `UserOut` / `ProfileUpdateRequest`.
- **Verification:** `POST /api/v1/eligibility/assess` returned `200 OK` (`total=30, eligible=30`) against live Supabase.

## Issue B — AI Assistant Not Returning Grounded Gemini Responses
- **Expected behavior:** Submitting a question on `/assistant` invokes Jina v3 embeddings -> Supabase `match_schemes` pgvector -> Gemini `gemini-flash-lite-latest`, displays the grounded answer with citations, and persists conversation history.
- **Actual behavior:** `POST /api/v1/chat/query` failed with `PGRST204` (`chat_sessions` / `chat_messages` schema mismatch) and `HttpAIService` pointed to `http://127.0.0.1:8001` (not running); `AssistantPage` / `ChatHistoryPage` read `res.conversations` instead of `res.sessions`.
- **Root cause:**
  1. `ChatService.query()` inserted non-existent columns (`last_message`, `message_count` on `chat_sessions`; `language`, `provider` on `chat_messages`).
  2. `app.state.ai_service` used `HttpAIService` only, without an in-process `RAGPipeline` fallback when port `:8001` is offline.
  3. `HybridAIService._get_rag_pipeline()` needed `.env` / `backend/.env` loaded before `get_ai_config()`.
  4. `aiService.getHistory()` in `frontend/src/services/domainServices.js` did not normalize `res.sessions` -> `conversations` or `session_id` parameter.
- **Fix implemented:**
  - Added `HybridAIService` in `backend/app/services/ai_client.py` and wired it in `backend/app/main.py`.
  - Added `_LIVE_TABLE_COLUMNS` & `_LIVE_COLUMN_ALIASES` in `backend/app/integrations/supabase/gateway.py`.
  - Normalized `aiService.getHistory` in `frontend/src/services/domainServices.js` and updated `ChatHistoryPage.jsx` and `ChatbotInterface.jsx`.
- **Verification:** Live `POST /api/v1/chat/query` returned `200 OK`, `provider="ai"`, `citations=5` in English, Hindi, and Telugu.

## Issue C — Additional Schema & Contract Fixes
- **`SchemeOut` (`backend/app/schemas/scheme.py`):** Live `public.schemes` rows can contain `null` for `description`, `category`, `state`, `slug`, or string items in `required_documents`. Added `@field_validator` coercions so `GET /api/v1/schemes/` (`10,494` schemes) and `GET /api/v1/schemes/compare` return `200 OK`.
- **`ChecklistPage.jsx`:** Replaced `MOCK_SCHEMES` and `GET /checklists/{schemeId}` with live `schemeService.getSchemes()` and `POST /checklists/generate`.
- **`TrackerPage.jsx`:** Updated to read `res.items`, `application_number`, `scheme_name`, and `timeline`.
- **`ProfileSettingsPage.jsx`:** Mapped form submission to snake_case fields expected by `ProfileUpdateRequest`.
