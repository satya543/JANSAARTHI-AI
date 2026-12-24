"""Document checklist endpoints."""

from __future__ import annotations

from fastapi import APIRouter, status

from app.core.deps import CurrentUser, DbDep
from app.schemas.checklist import (
    ChecklistGenerateRequest,
    ChecklistItemUpdateRequest,
    ChecklistOut,
)
from app.services.checklist_service import ChecklistService

router = APIRouter(prefix="/checklists", tags=["Checklists"])


@router.post(
    "/generate",
    response_model=ChecklistOut,
    status_code=status.HTTP_201_CREATED,
    summary="Generate a document checklist for a scheme",
)
async def generate_checklist(
    payload: ChecklistGenerateRequest, current_user: CurrentUser, db: DbDep
) -> dict:
    return await ChecklistService(db).generate(current_user["id"], payload)


@router.get("/{checklist_id}", response_model=ChecklistOut, summary="Get a generated checklist")
async def get_checklist(
    checklist_id: str, current_user: CurrentUser, db: DbDep
) -> dict:
    return await ChecklistService(db).get_checklist(current_user["id"], checklist_id)


@router.patch(
    "/{checklist_id}/items",
    response_model=ChecklistOut,
    summary="Update a checklist item's document status",
)
async def update_checklist_item(
    checklist_id: str,
    payload: ChecklistItemUpdateRequest,
    current_user: CurrentUser,
    db: DbDep,
) -> dict:
    return await ChecklistService(db).update_item_status(
        current_user["id"],
        checklist_id,
        payload.document_type,
        payload.status,
        document_id=payload.document_id,
    )


@router.get(
    "/{checklist_id}/export",
    summary="Export a checklist summary for printing or downloading",
)
async def export_checklist(
    checklist_id: str, current_user: CurrentUser, db: DbDep
) -> dict:
    return await ChecklistService(db).export_checklist(current_user["id"], checklist_id)
