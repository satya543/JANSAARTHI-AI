# System Architecture — JANSAARTHI-AI

## 1. High-Level Architecture

```
+-------------------------------------------------------------------+
|                     Citizen Browser (React + Vite)                |
|  - 15 Citizen Portal Pages (EN / HI / TE)                         |
|  - Axios API Client + Isolated Mock Service Fallback              |
+-----------------------+-----------------------+-------------------+
                        | REST (HTTPS/JSON)     | Multipart / SSE
                        v                       v
+-------------------------------+   +-------------------------------+
|      Backend API (Node/Py)    |   |    AI Engine (Python/RAG)     |
|  - Auth & JWT                 |   |  - OCR & Document Extraction  |
|  - User Profile & Settings    |<->|  - Multilingual Q&A (EN/HI/TE)|
|  - Document Storage & History |   |  - Citation & Source Grounding|
|  - Schemes, Eligibility, Apps |   +-------------------------------+
+---------------+---------------+
                |
                v
+-------------------------------+
|   Database & Object Storage   |
|  - PostgreSQL (Relational)    |
|  - S3 / Local Encrypted Store |
+-------------------------------+
```

## 2. Frontend Architecture (`frontend/src/`)
- `context/`: `AuthContext.jsx` (JWT session, user state), `LanguageContext.jsx` (EN/HI/TE UI strings).
- `services/`:
  - `api.js`: Configured Axios instance with auth token interceptor and standardized error normalization.
  - `mockData.js` & `mockService.js`: Complete, realistic Indian government scheme, document, eligibility, and application mocks. Controlled via `VITE_USE_MOCK_API` so real APIs swap in without changing UI components.
  - Domain service modules: `authService.js`, `schemeService.js`, `documentService.js`, `aiService.js`, `eligibilityService.js`, `applicationService.js`.
- `components/`: Reusable UI building blocks (Navbar, Sidebar, FileUploader, PdfPreview, Chatbot, Citations, Checklists, ProgressTracker, ComparisonTable, Skeletons, ErrorBoundary, EmptyState).
- `pages/`: 15 dedicated citizen-service views with responsive layouts.

## 3. Design System
- **Primary Navy:** `#0F2942` (Trust, governance, authority)
- **Secondary Teal:** `#0D9488` (Digital service, clarity, action)
- **Accent Saffron:** `#EA580C` (Indian civic accent, highlights)
- **Surface:** `#F8FAFC` / `#FFFFFF` with subtle slate borders `#E2E8F0`.
