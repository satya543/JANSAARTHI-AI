"""Notification endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Query

from app.core.deps import CurrentUser, DbDep
from app.schemas.common import Page
from app.schemas.notification import NotificationOut, ReadAllResponse
from app.services.notification_service import NotificationService

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("/", response_model=Page[NotificationOut], summary="List my notifications")
async def list_notifications(
    current_user: CurrentUser,
    db: DbDep,
    unread_only: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> dict:
    return await NotificationService(db).list_notifications(
        current_user["id"],
        unread_only=unread_only,
        page=page,
        page_size=page_size,
    )


@router.get("/unread-count", summary="Count my unread notifications")
async def unread_count(current_user: CurrentUser, db: DbDep) -> dict:
    count = await NotificationService(db).unread_count(current_user["id"])
    return {"unread": count}


@router.patch(
    "/{notification_id}/read",
    response_model=NotificationOut,
    summary="Mark a notification as read",
)
async def mark_notification_read(
    notification_id: str, current_user: CurrentUser, db: DbDep
) -> dict:
    return await NotificationService(db).mark_read(
        current_user["id"], notification_id
    )


@router.post("/read-all", response_model=ReadAllResponse, summary="Mark all notifications as read")
async def mark_all_notifications_read(current_user: CurrentUser, db: DbDep) -> dict:
    updated = await NotificationService(db).mark_all_read(current_user["id"])
    return {"message": "All notifications marked as read", "updated": updated}
