# JANSAARTHI-AI V5.2 — API Contract Audit

| Feature | Frontend Call | Backend Endpoint | Status / Fix Applied |
| :--- | :--- | :--- | :--- |
| Auth Login | `authService.login` | `POST /api/v1/auth/login` | Verified `200 OK`; `UserOut` normalizes uppercase `category`/`gender`. |
| Schemes List & Stats | `schemeService.getSchemes` | `GET /api/v1/schemes/`, `/stats` | Verified `200 OK` (`10,494` schemes); `SchemeOut` handles `null` fields. |
| Scheme Compare | `schemeService.compareSchemes` | `GET /api/v1/schemes/compare` | Verified `200 OK` (`2` schemes compared). |
| Eligibility Assess | `eligibilityService.evaluate` | `POST /api/v1/eligibility/assess` | Verified `200 OK` (`total=30, eligible=30`); single-row persistence + enum normalization. |
| AI Chat Query & History | `aiService.sendMessage`, `getHistory` | `POST /api/v1/chat/query`, `GET /api/v1/chat/history` | Verified `200 OK`; `HybridAIService` + `sessions`/`messages` normalization. |
| Checklist | `eligibilityService.getChecklist` | `POST /api/v1/checklists/generate` | Fixed frontend to call `POST /checklists/generate` with live scheme IDs (`201 Created`). |
| Applications & Tracker | `applicationService.submitApplication`, `getApplications` | `POST /api/v1/applications/`, `GET /api/v1/applications/` | Verified `201 Created` & `200 OK`; fixed `TrackerPage` to read `res.items` & `timeline`. |
| Notifications | `GET /api/v1/notifications/` | `GET /api/v1/notifications/` | Verified `200 OK`; gateway maps `read` -> `is_read`. |
| Profile Settings | `authService.updateProfile` | `PATCH /api/v1/users/me` | Fixed `ProfileSettingsPage` to send snake_case fields without extra `preferred_language`. |
