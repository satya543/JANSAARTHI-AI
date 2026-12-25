"""FastAPI-compatible router for eligibility intelligence endpoints.

Integration contract for 24501A05B6 (Backend API & Auth):
- Mount `create_eligibility_router(...)` under your FastAPI app (default prefix `/api/v1`).
- Inject your JWT/session verification dependency via `auth_dependency` so that
  `AuthenticatedUser(user_id, role)` is supplied on every protected endpoint.
- Inject your MongoDB-backed scheme catalog provider via `scheme_provider`.
"""

from collections.abc import Callable
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field

from backend.eligibility.checklist import DocumentChecklistEngine
from backend.eligibility.comparison import SchemeComparisonEngine
from backend.eligibility.form_validation import ApplicationFormValidator
from backend.eligibility.models import (
    ApplicationReadinessResult,
    DocumentChecklistResult,
    EligibilityAssessmentResult,
    FormValidationResult,
    SchemeComparisonResult,
    SchemeDefinition,
    SupportingDocument,
    UserProfile,
)
from backend.eligibility.readiness import ApplicationReadinessEngine
from backend.eligibility.rule_engine import EligibilityEngine
from backend.eligibility.schemes_catalog import REFERENCE_SCHEMES
from backend.monitoring.metrics import DEFAULT_METRICS, JanSaarthiMetrics


class AuthenticatedUser(BaseModel):
    """Minimal identity context expected from the shared auth layer (24501A05B6)."""

    model_config = ConfigDict(extra="ignore")

    user_id: str
    role: str = "citizen"


class EligibilityAssessRequest(BaseModel):
    scheme_id: str
    profile: UserProfile


class BatchEligibilityRequest(BaseModel):
    profile: UserProfile
    scheme_ids: list[str] = Field(default_factory=list)


class SchemeCompareRequest(BaseModel):
    scheme_ids: list[str] = Field(min_length=2)
    profile: UserProfile | None = None


class ChecklistRequest(BaseModel):
    scheme_id: str
    profile: UserProfile
    documents: list[SupportingDocument] = Field(default_factory=list)


class ReadinessRequest(BaseModel):
    scheme_id: str
    profile: UserProfile
    documents: list[SupportingDocument] = Field(default_factory=list)


class FormValidationRequest(BaseModel):
    scheme_id: str
    profile: UserProfile
    documents: list[SupportingDocument] = Field(default_factory=list)
    draft_overrides: dict[str, Any] = Field(default_factory=dict)


def default_auth_dependency(
    authorization: str | None = Header(default=None),
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
    x_user_role: str | None = Header(default="citizen", alias="X-User-Role"),
) -> AuthenticatedUser:
    """Placeholder header-based auth guard for standalone testing & contract clarity.

    In production integration, 24501A05B6 MUST replace this with verified JWT auth.
    """
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization Bearer header.",
        )
    token = authorization.split(" ", 1)[1].strip()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Empty Bearer token.",
        )
    resolved_user_id = (x_user_id or "").strip()
    if not resolved_user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authenticated user identity.",
        )
    role = (x_user_role or "citizen").strip().lower()
    return AuthenticatedUser(user_id=resolved_user_id, role=role)


def _enforce_user_access(auth_user: AuthenticatedUser, target_user_id: str) -> None:
    """Prevent horizontal privilege escalation across citizen profiles."""
    if auth_user.role in {"admin", "reviewer"}:
        return
    if auth_user.user_id != target_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to access or evaluate another user's profile.",
        )


def _get_scheme_or_404(
    scheme_id: str,
    scheme_provider: Callable[[], dict[str, SchemeDefinition]],
) -> SchemeDefinition:
    catalog = scheme_provider()
    scheme = catalog.get(scheme_id)
    if scheme is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scheme '{scheme_id}' not found.",
        )
    return scheme


def create_eligibility_router(
    auth_dependency: Callable[..., AuthenticatedUser] = default_auth_dependency,
    scheme_provider: Callable[[], dict[str, SchemeDefinition]] | None = None,
    metrics: JanSaarthiMetrics | None = None,
    prefix: str = "/api/v1",
) -> APIRouter:
    """Create a FastAPI `APIRouter` wired to eligibility, checklist, readiness, and validation engines."""
    active_provider = scheme_provider or (lambda: REFERENCE_SCHEMES)
    active_metrics = metrics or DEFAULT_METRICS

    eligibility_engine = EligibilityEngine()
    comparison_engine = SchemeComparisonEngine(eligibility_engine=eligibility_engine)
    checklist_engine = DocumentChecklistEngine()
    readiness_engine = ApplicationReadinessEngine(checklist_engine=checklist_engine)
    form_validator = ApplicationFormValidator(
        checklist_engine=checklist_engine,
        readiness_engine=readiness_engine,
    )

    router = APIRouter(prefix=prefix, tags=["eligibility"])

    @router.get("/schemes", response_model=list[SchemeDefinition])
    async def list_schemes() -> list[SchemeDefinition]:
        return list(active_provider().values())

    @router.get("/schemes/{scheme_id}", response_model=SchemeDefinition)
    async def get_scheme(scheme_id: str) -> SchemeDefinition:
        return _get_scheme_or_404(scheme_id, active_provider)

    @router.post("/eligibility/assess", response_model=EligibilityAssessmentResult)
    async def assess_eligibility(
        payload: EligibilityAssessRequest,
        auth_user: Annotated[AuthenticatedUser, Depends(auth_dependency)],
    ) -> EligibilityAssessmentResult:
        _enforce_user_access(auth_user, payload.profile.user_id)
        scheme = _get_scheme_or_404(payload.scheme_id, active_provider)
        result = eligibility_engine.assess(profile=payload.profile, scheme=scheme)
        active_metrics.record_eligibility_assessment(
            scheme_id=scheme.scheme_id,
            status=result.status.value,
        )
        return result

    @router.post("/eligibility/assess-batch", response_model=list[EligibilityAssessmentResult])
    async def assess_eligibility_batch(
        payload: BatchEligibilityRequest,
        auth_user: Annotated[AuthenticatedUser, Depends(auth_dependency)],
    ) -> list[EligibilityAssessmentResult]:
        _enforce_user_access(auth_user, payload.profile.user_id)
        catalog = active_provider()
        ids = payload.scheme_ids or list(catalog.keys())
        results: list[EligibilityAssessmentResult] = []
        for sid in ids:
            scheme = _get_scheme_or_404(sid, active_provider)
            result = eligibility_engine.assess(profile=payload.profile, scheme=scheme)
            active_metrics.record_eligibility_assessment(
                scheme_id=scheme.scheme_id,
                status=result.status.value,
            )
            results.append(result)
        return results

    @router.post("/schemes/compare", response_model=SchemeComparisonResult)
    async def compare_schemes(
        payload: SchemeCompareRequest,
        auth_user: Annotated[AuthenticatedUser, Depends(auth_dependency)],
    ) -> SchemeComparisonResult:
        if payload.profile is not None:
            _enforce_user_access(auth_user, payload.profile.user_id)
        schemes = [_get_scheme_or_404(sid, active_provider) for sid in payload.scheme_ids]
        try:
            return comparison_engine.compare(schemes=schemes, user_profile=payload.profile)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

    @router.post("/checklists/generate", response_model=DocumentChecklistResult)
    async def generate_checklist(
        payload: ChecklistRequest,
        auth_user: Annotated[AuthenticatedUser, Depends(auth_dependency)],
    ) -> DocumentChecklistResult:
        _enforce_user_access(auth_user, payload.profile.user_id)
        scheme = _get_scheme_or_404(payload.scheme_id, active_provider)
        for doc in payload.documents:
            if doc.extraction_failed:
                active_metrics.record_document_failure(
                    document_type=doc.document_type,
                    reason=doc.failure_reason or "extraction_failed",
                )
        return checklist_engine.generate(
            scheme=scheme,
            profile=payload.profile,
            documents=payload.documents,
        )

    @router.post("/applications/readiness", response_model=ApplicationReadinessResult)
    async def calculate_readiness(
        payload: ReadinessRequest,
        auth_user: Annotated[AuthenticatedUser, Depends(auth_dependency)],
    ) -> ApplicationReadinessResult:
        _enforce_user_access(auth_user, payload.profile.user_id)
        scheme = _get_scheme_or_404(payload.scheme_id, active_provider)
        return readiness_engine.calculate(
            scheme=scheme,
            profile=payload.profile,
            documents=payload.documents,
        )

    @router.post("/applications/validate", response_model=FormValidationResult)
    async def validate_application(
        payload: FormValidationRequest,
        auth_user: Annotated[AuthenticatedUser, Depends(auth_dependency)],
    ) -> FormValidationResult:
        _enforce_user_access(auth_user, payload.profile.user_id)
        scheme = _get_scheme_or_404(payload.scheme_id, active_provider)
        return form_validator.validate(
            scheme=scheme,
            profile=payload.profile,
            documents=payload.documents,
            draft_overrides=payload.draft_overrides,
        )

    return router
