# API Contract — JANSAARTHI-AI

Base URL: `${VITE_API_BASE_URL}` (default `http://localhost:5000/api`)
All authenticated endpoints require `Authorization: Bearer <token>`.

## Standard Error Format
```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Human-readable error message"
  }
}
```

---

## 1. Authentication (`24501A05B6`)
- `POST /auth/register` — `{ fullName, email, phone, password, state, preferredLanguage }` -> `{ token, user }`
- `POST /auth/login` — `{ email, password }` -> `{ token, user }`
- `GET /auth/me` -> `{ user }`
- `PUT /profile` — `{ fullName, phone, state, district, annualIncome, category, occupation, preferredLanguage }` -> `{ user }`

## 2. Documents (`24501A05B6` + `24501A0575`)
- `POST /documents/upload` — `multipart/form-data` (`file`, `documentType`, `notes`) -> `{ document: { id, fileName, documentType, status, uploadedAt, fileUrl, extractedData } }`
- `GET /documents` -> `{ documents: [...] }`
- `GET /documents/:id` -> `{ document }`
- `DELETE /documents/:id` -> `{ success: true }`

## 3. Schemes (`24501A05B6`)
- `GET /schemes?search=&category=&state=&level=` -> `{ schemes: [...] }`
- `GET /schemes/:id` -> `{ scheme }`
- `POST /schemes/compare` — `{ schemeIds: [id1, id2, ...] }` -> `{ comparison: [...] }`

## 4. AI Assistant (`24501A0575`)
- `POST /ai/chat` — `{ message, language, documentId?, schemeId?, conversationId? }` -> `{ reply, citations: [{ title, source, url, snippet }], conversationId }`
- `GET /ai/history` -> `{ conversations: [...] }`
- `POST /ai/analyze-document` — `{ documentId }` -> `{ summary, extractedFields, warnings }`

## 5. Eligibility, Checklists & Applications (`24501A0581`)
- `POST /eligibility/evaluate` — `{ age, annualIncome, state, category, occupation, gender, isBpl, hasDisability }` -> `{ eligibleSchemes: [{ scheme, matchScore, reasons, missingCriteria }] }`
- `GET /checklist/:schemeId` -> `{ schemeId, schemeName, items: [{ id, documentName, required, status, description }] }`
- `GET /applications` -> `{ applications: [...] }`
- `POST /applications` — `{ schemeId, formData, attachedDocumentIds }` -> `{ application: { id, referenceNumber, status, steps, submittedAt } }`
- `GET /applications/:id` -> `{ application }`
