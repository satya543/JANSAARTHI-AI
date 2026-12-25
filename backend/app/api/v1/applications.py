"""Application tracking endpoints."""

from __future__ import annotations

from typing import Annotated

from app.core.deps import CurrentUser, DbDep
from app.models.enums import ApplicationStatus
from app.schemas.application import (
    ApplicationCreateRequest,
    ApplicationHistoryOut,
    ApplicationOut,
    ApplicationUpdateRequest,
)
from app.schemas.common import Page
from app.services.application_service import ApplicationService
from fastapi import APIRouter, Query, status

router = APIRouter(prefix="/applications", tags=["Applications"])


@router.post(
    "/",
    response_model=ApplicationOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create an application draft",
)
async def create_application(
    payload: ApplicationCreateRequest, current_user: CurrentUser, db: DbDep
) -> dict:
    return await ApplicationService(db).create(current_user, payload)


@router.get("/", response_model=Page[ApplicationOut], summary="List my applications")
async def list_applications(
    current_user: CurrentUser,
    db: DbDep,
    status_filter: Annotated[ApplicationStatus | None, Query(alias="status")] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> dict:
    return await ApplicationService(db).list_applications(
        current_user["id"],
        status=status_filter.value if status_filter else None,
        page=page,
        page_size=page_size,
    )


@router.get("/{application_id}", response_model=ApplicationOut, summary="Get an application")
async def get_application(
    application_id: str, current_user: CurrentUser, db: DbDep
) -> dict:
    return await ApplicationService(db).get_application(
        current_user["id"], application_id
    )


@router.patch(
    "/{application_id}",
    response_model=ApplicationOut,
    summary="Update an application (notes, form data, documents, status)",
)
async def update_application(
    application_id: str,
    payload: ApplicationUpdateRequest,
    current_user: CurrentUser,
    db: DbDep,
) -> dict:
    return await ApplicationService(db).update_application(
        current_user, application_id, payload
    )


@router.get(
    "/{application_id}/history",
    response_model=list[ApplicationHistoryOut],
    summary="Get an application's status history",
)
async def get_application_history(
    application_id: str, current_user: CurrentUser, db: DbDep
) -> list[dict]:
    return await ApplicationService(db).get_history(
        current_user["id"], application_id
    )
