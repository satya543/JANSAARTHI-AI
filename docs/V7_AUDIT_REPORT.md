# JANSAARTHI-AI V7.0 — Repository Audit Report

**Branch:** `feature/v6-production-transformation`  
**Audit Date:** 2026-12-26

## Diagnosed Root Causes

| Area | Affected File(s) | Root Cause | Required Fix | Regression Risk |
| :--- | :--- | :--- | :--- | :--- |
| **Document Upload HTTP 405** | `frontend/src/services/domainServices.js`, `frontend/src/pages/DocumentUploadPage.jsx`, `backend/app/api/v1/documents.py` | Frontend called `POST /documents` instead of `POST /documents/upload`, sent display labels (`'Aadhaar Card'`) instead of `DocumentType` enum (`'aadhaar'`), and read `res.document` instead of `res`. | Route to `POST /documents/upload`, send valid `DocumentType` codes, normalize response, and run OCR via `/documents/{id}/process`. | Low — backend route unchanged, tests cover `/upload`. |
| **Document History Crash (`undefined.length`)** | `frontend/src/pages/DocumentHistoryPage.jsx`, `frontend/src/services/domainServices.js` | Page read `res.documents` (`undefined`) instead of `res.items` (`Page[DocumentOut]`), and camelCase `fileName`/`documentType`/`uploadedAt`. | Normalize `documentService.getDocuments()` (`items` + `documents`, `fileName`, `documentType`, `uploadedAt`), add search/filter/download/retry OCR. | Low — preserves mock mode compatibility. |
| **Live `documents` Column Mapping** | `backend/app/integrations/supabase/gateway.py`, `backend/app/services/document_service.py` | Live `public.documents` uses `mime_type`, `file_size_bytes`, `storage_bucket`, `notes`, `uploaded_at`. | Map `content_type` -> `mime_type`, `size_bytes` -> `file_size_bytes` in `_LIVE_COLUMN_ALIASES` and include `storage_bucket`. | Low — unit tests pass via gateway. |
| **Login Bypassing 6-Digit Email OTP** | `frontend/src/pages/LoginPage.jsx`, `frontend/src/pages/VerifyOtpPage.jsx` | `LoginPage` called `POST /auth/login` directly instead of `POST /auth/login/initiate` -> `/verify-otp`. | Route `LoginPage` through `authService.initiateLogin()` -> `/verify-otp` (`purpose: 'login'`, `60s` resend cooldown). | Low — backend `/auth/login` preserved for existing API tests. |
| **Dark Grey Loading Rectangles** | `frontend/src/components/Skeleton.jsx` | Legacy `#121B20` dark placeholders clashed with light theme. | Replace with unified Ice White / Forest Green shimmer skeletons (`PageLoading`, `SchemeCardSkeleton`, `DocumentCardSkeleton`, `DashboardSkeleton`, `ChatMessageSkeleton`, `OCRProcessingIndicator`, etc.). | None. |
| **Raw Markdown Asterisks in Chat** | `frontend/src/components/ChatbotInterface.jsx` | Rendered plain `<p>{msg.text}</p>`, showing `**Scheme**` literally. | Add XSS-safe `SafeMarkdown.jsx` component. | None. |
| **Scheme/Eligibility UX & Telugu TTS** | `EligibilityWizardPage.jsx`, `VoiceAssistantPage.jsx`, `SchemesPage.jsx` | Conditional fields for Student/Farmer still showed Occupation; Telugu TTS needed sentence chunking & voice selector. | Conditionalize Eligibility fields by beneficiary, add dynamic filter options, and add Telugu voice/chunked TTS controls. | Low. |
