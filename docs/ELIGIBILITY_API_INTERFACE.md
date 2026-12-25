# Eligibility, Checklist, Readiness & Validation Interface Specification

Owner: `24501A0581` (branch `feature/eligibility-devops`)

This specification defines the integration surface for:
- **24501A0580** (Frontend React/Vite readiness, comparison, and checklist views)
- **24501A05B6** (Backend FastAPI mounting, MongoDB collections, and JWT authentication)
- **24501A0575** (AI document extraction payload output)

## 1. REST Endpoints (`prefix=/api/v1`)

| Method | Path | Auth Required | Description |
| --- | --- | --- | --- |
| `GET` | `/health` | No | Liveness probe (`{"status": "ok", "service": "jansaarthi-eligibility"}`). |
| `GET` | `/metrics` | Internal | Prometheus exposition format metrics. |
| `GET` | `/api/v1/schemes` | No | List normalized scheme definitions. |
| `GET` | `/api/v1/schemes/{scheme_id}` | No | Fetch single scheme definition (`404` if missing). |
| `POST` | `/api/v1/eligibility/assess` | Yes | Deterministic rule assessment for one scheme (`403` on cross-user access). |
| `POST` | `/api/v1/eligibility/assess-batch` | Yes | Deterministic assessment across multiple/all schemes. |
| `POST` | `/api/v1/schemes/compare` | Yes | Side-by-side comparison matrix across >= 2 schemes with conflict/unavailable flags. |
| `POST` | `/api/v1/checklists/generate` | Yes | Personalized checklist + exportable Markdown, CSV, and JSON payloads. |
| `POST` | `/api/v1/applications/readiness` | Yes | Preparation completeness % with exact weighted math breakdown. |
| `POST` | `/api/v1/applications/validate` | Yes | Form validation, cross-document consistency checks, readiness report, and safe draft payload. |

## 2. Backend Integration (`24501A05B6`)

Mount the router inside the main FastAPI application:

```python
from backend.eligibility.router import AuthenticatedUser, create_eligibility_router
from backend.monitoring import DEFAULT_METRICS, PrometheusMiddleware, create_metrics_endpoint

async def get_current_user(...) -> AuthenticatedUser:
    # Verify JWT via 24501A05B6 auth service and return AuthenticatedUser(user_id=..., role=...)
    ...

app.add_middleware(PrometheusMiddleware, metrics=DEFAULT_METRICS)
app.include_router(create_metrics_endpoint(metrics=DEFAULT_METRICS))
app.include_router(
    create_eligibility_router(
        auth_dependency=get_current_user,
        scheme_provider=load_schemes_from_mongodb,  # Callable[[], dict[str, SchemeDefinition]]
        metrics=DEFAULT_METRICS,
        prefix="/api/v1",
    )
)
```

### Supabase PostgreSQL-Compatible Records (Primary Database)
The team finalized **Supabase PostgreSQL** as the primary database (see `24501A05B6` on `feature/backend`). Do **not** introduce MongoDB as a competing primary database.

Every Pydantic model provides:
- `model.to_record(id_field="...")` -> JSON-compatible dict mapping the domain ID to `id` (for Supabase rows / JSONB columns)
- `Model.from_record(record, id_field="...")` -> validates and restores `id` back to the domain ID
- Legacy `to_mongo_doc` / `from_mongo_doc` aliases are preserved solely for backward compatibility.

Suggested table mapping (aligned with `docs/DATABASE_SCHEMA.md` and Supabase migrations owned by `24501A0580`):
- `schemes` -> `SchemeDefinition` (`id = scheme_id`)
- `eligibility_assessments` -> `EligibilityAssessmentResult` (`id = assessment_id`)
- `scheme_comparisons` -> `SchemeComparisonResult` (`id = comparison_id`)
- `document_checklists` -> `DocumentChecklistResult` (`id = checklist_id`)
- `application_readiness` -> `ApplicationReadinessResult` (`id = readiness_id`)
- `application_validations` -> `FormValidationResult` (`id = validation_id`)

## 3. AI Extraction Service Integration (`24501A0575`)

Submit extracted supporting documents using the `SupportingDocument` schema:

```json
{
  "document_id": "doc-inc-001",
  "document_type": "income_certificate",
  "issue_date": "2026-06-01",
  "expiry_date": "2027-05-31",
  "verified_by_user": false,
  "extraction_confidence": 0.91,
  "extraction_failed": false,
  "extracted_fields": {
    "full_name": "Ananya Rao",
    "date_of_birth": "2005-08-20",
    "state": "Telangana",
    "annual_family_income_inr": 250000
  },
  "field_details": [
    {
      "field_name": "annual_family_income_inr",
      "value": 250000,
      "confidence": 0.91,
      "source_page": 1,
      "needs_manual_verification": false
    }
  ]
}
```

**Important safety rule**: AI extraction populates `SupportingDocument.extracted_fields` only. Final eligibility status is **always** computed deterministically by `EligibilityEngine` (`evaluation_mode: "deterministic_rule"`).

## 4. Frontend Integration (`24501A0580`)

Key UI guarantees:
1. Always display `disclaimer` on eligibility assessments, comparisons, checklists, and readiness views.
2. Readiness responses always include `"is_approval_probability": false` — label the UI strictly as **Application Preparation Progress**, never "approval chance".
3. Downloadable checklist exports are returned inline in `checklist.export`:
   - `export.markdown` -> `.md` download
   - `export.csv_content` -> `.csv` download
   - `export.json_payload` -> `.json` download
   - `export.filename_base` -> suggested file basename
4. Draft application payloads always include `"auto_submitted": false` and `"submission_allowed": false`.
5. Disability status fields are optional and voluntarily supplied; show an explicit "Skip / Prefer not to disclose" control.
