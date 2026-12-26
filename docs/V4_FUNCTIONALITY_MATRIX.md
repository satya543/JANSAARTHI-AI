# JANSAARTHI-AI V4 — Functionality Matrix

| Route / Feature | UI Component | API Endpoint | DB Table(s) | Auth | V4 Status |
|---|---|---|---|---|---|
| `/` Landing Page | `LandingPage.jsx` | Public | — | Public | **WORKING** |
| `/register` | `RegisterPage.jsx` | `POST /api/v1/auth/register` / `/register/initiate` | `auth.users`, `profiles`, `auth_otps` | Public | **WORKING** (live SMTP OK; `004` SQL pending) |
| `/verify-otp` | `VerifyOtpPage.jsx` | `POST /api/v1/auth/otp/verify` | `auth_otps`, `auth.users`, `profiles` | Public | **WORKING** (`004` SQL pending for DB persist) |
| `/login` | `LoginPage.jsx` | `POST /api/v1/auth/login` | `auth.users`, `profiles` | Public | **WORKING** |
| `/forgot-password` | `ForgotPasswordPage.jsx` | `POST /api/v1/auth/forgot-password` | `auth_otps` | Public | **WORKING** (`004` SQL pending) |
| `/dashboard` | `DashboardPage.jsx` | `GET /api/v1/auth/me`, `/schemes`, `/documents` | `profiles`, `schemes`, `documents` | Citizen JWT | **WORKING** |
| `/schemes` | `SchemesPage.jsx` | `GET /api/v1/schemes` | `schemes` (10,494 live) | Citizen JWT | **WORKING** |
| `/scholarships` | `ScholarshipsPage.jsx` | `GET /api/v1/schemes?scholarship_only=true` | `schemes` | Citizen JWT | **WORKING** |
| `/schemes/:id` | `SchemeDetailsPage.jsx` | `GET /api/v1/schemes/{id}` | `schemes` | Citizen JWT | **WORKING** |
| `/compare` | `ComparePage.jsx` | `GET /api/v1/schemes/compare?ids=...` | `schemes` | Citizen JWT | **FIXED IN V4** |
| `/eligibility` | `EligibilityWizardPage.jsx` | `POST /api/v1/eligibility/assess` | `schemes`, `eligibility_assessments` | Citizen JWT | **FIXED IN V4** |
| `/assistant` | `AssistantPage.jsx` | `POST /api/v1/chat/query` | `chat_sessions`, `chat_messages`, `scheme_embeddings` | Citizen JWT | **WORKING** |
| `/voice` | `VoiceAssistantPage.jsx` | `POST /api/v1/chat/query` + Web Speech API | `chat_sessions`, `chat_messages` | Citizen JWT | **WORKING** |
| `/documents/upload` | `DocumentUploadPage.jsx` | `POST /api/v1/documents/upload` | `documents`, Storage | Citizen JWT | **WORKING** (Docker OCR stopped) |
| `/forms` | `FormAssistantPage.jsx` | `POST /api/v1/forms/extract` | `form_extractions`, `documents` | Citizen JWT | **WORKING** (`004` SQL pending) |
| `/checklist` | `ChecklistPage.jsx` | `GET /api/v1/checklists/{schemeId}` | `checklists` | Citizen JWT | **WORKING** |
| `/admin/login` | `AdminLoginPage.jsx` | `POST /api/v1/admin/auth/login` | `auth.users`, `profiles`, `admin_audit_logs` | Admin RBAC | **WORKING** |
| `/admin/monitoring` | `AdminMonitoringPage.jsx` | `GET /api/v1/admin/monitoring/*` | `ai_usage_logs`, `monitoring_alerts` | Admin RBAC | **WORKING** (`004` SQL pending) |
