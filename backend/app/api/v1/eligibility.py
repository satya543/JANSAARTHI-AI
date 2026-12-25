"""Eligibility assessment endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Query

from app.core.deps import CurrentUser, DbDep
from app.schemas.common import Page
from app.schemas.eligibility import (
    AssessmentOut,
    EligibilityAssessRequest,
    EligibilityAssessResponse,
)
from app.services.eligibility_service import EligibilityService

router = APIRouter(prefix="/eligibility", tags=["Eligibility"])


@router.post(
    "/assess",
    response_model=EligibilityAssessResponse,
    summary="Assess eligibility for one scheme or all active schemes",
)
async def assess_eligibility(
    payload: EligibilityAssessRequest, current_user: CurrentUser, db: DbDep
) -> dict:
    return await EligibilityService(db).assess(current_user, payload)


@router.get("/history", response_model=Page[AssessmentOut], summary="Get past eligibility assessments")
async def eligibility_history(
    current_user: CurrentUser,
    db: DbDep,
    scheme_id: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> dict:
    return await EligibilityService(db).history(
        current_user["id"], scheme_id=scheme_id, page=page, page_size=page_size
    )


@router.get(
    "/{assessment_id}",
    response_model=AssessmentOut,
    summary="Retrieve a specific eligibility assessment",
)
async def get_eligibility_assessment(
    assessment_id: str,
    current_user: CurrentUser,
    db: DbDep,
) -> dict:
    return await EligibilityService(db).get_assessment(current_user["id"], assessment_id)
