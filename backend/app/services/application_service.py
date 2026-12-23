"""Application tracking service with status transition rules and history."""

from __future__ import annotations

import secrets
from typing import Any

from app.core.exceptions import (
    BadRequestError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.models.enums import ApplicationStatus, NotificationType, UserRole
from app.repositories.applications import ApplicationRepository
from app.repositories.documents import DocumentRepository
from app.repositories.history import ApplicationHistoryRepository
from app.repositories.schemes import SchemeRepository
from app.schemas.application import ApplicationCreateRequest, ApplicationUpdateRequest
from app.services.notification_service import NotificationService
from app.utils.pagination import build_page
from app.utils.time import utcnow
from app.utils.validators import parse_object_id

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    ApplicationStatus.draft.value: {ApplicationStatus.submitted.value, ApplicationStatus.withdrawn.value},
    ApplicationStatus.submitted.value: {
        ApplicationStatus.under_review.value,
        ApplicationStatus.withdrawn.value,
    },
    ApplicationStatus.documents_required.value: {
        ApplicationStatus.submitted.value,
        ApplicationStatus.under_review.value,
        ApplicationStatus.withdrawn.value,
    },
    ApplicationStatus.under_review.value: {
        ApplicationStatus.documents_required.value,
        ApplicationStatus.approved.value,
        ApplicationStatus.rejected.value,
        ApplicationStatus.withdrawn.value,
    },
    ApplicationStatus.approved.value: set(),
    ApplicationStatus.rejected.value: set(),
    ApplicationStatus.withdrawn.value: set(),
}

CITIZEN_TRANSITIONS: dict[str, set[str]] = {
    ApplicationStatus.draft.value: {ApplicationStatus.submitted.value, ApplicationStatus.withdrawn.value},
    ApplicationStatus.submitted.value: {ApplicationStatus.withdrawn.value},
    ApplicationStatus.documents_required.value: {
        ApplicationStatus.submitted.value,
        ApplicationStatus.withdrawn.value,
    },
    ApplicationStatus.under_review.value: {ApplicationStatus.withdrawn.value},
    ApplicationStatus.approved.value: set(),
    ApplicationStatus.rejected.value: set(),
    ApplicationStatus.withdrawn.value: set(),
}

TERMINAL_STATUSES = {
    ApplicationStatus.approved.value,
    ApplicationStatus.rejected.value,
    ApplicationStatus.withdrawn.value,
}

EDITABLE_STATUSES = {
    ApplicationStatus.draft.value,
    ApplicationStatus.documents_required.value,
}


class ApplicationService:
    def __init__(self, db: Any) -> None:
        self.applications = ApplicationRepository(db)
        self.schemes = SchemeRepository(db)
        self.documents = DocumentRepository(db)
        self.history = ApplicationHistoryRepository(db)
        self.notifications = NotificationService(db)

    async def _generate_application_number(self) -> str:
        date_part = utcnow().strftime("%Y%m%d")
        for _ in range(5):
            candidate = f"APP-{date_part}-{secrets.token_hex(3).upper()}"
            if await self.applications.find_by_number(candidate) is None:
                return candidate
        raise RuntimeError("Could not generate a unique application number")

    async def _validate_document_ids(self, user_id: str, document_ids: list[str]) -> list[Any]:
        validated: list[Any] = []
        for document_id in document_ids:
            oid = parse_object_id(document_id, "document_id")
            document = await self.documents.find_by_id(document_id)
            if document is None or document.get("user_id") != str(user_id):
                raise BadRequestError(
                    f"Document '{document_id}' was not found or does not belong to you",
                    "invalid_document_reference",
                )
            validated.append(oid)
        return validated

    async def _get_owned(self, user_id: str, application_id: str) -> dict[str, Any]:
        application = await self.applications.find_by_id(application_id)
        if application is None or application.get("user_id") != str(user_id):
            raise NotFoundError("Application not found", "application_not_found")
        return application

    async def create(
        self, user: dict[str, Any], payload: ApplicationCreateRequest
    ) -> dict[str, Any]:
        scheme = await self.schemes.find_by_identifier(payload.scheme_id)
        if scheme is None:
            raise NotFoundError("Scheme not found", "scheme_not_found")
        if not scheme.get("is_active", True):
            raise BadRequestError("Scheme is not accepting new applications", "scheme_inactive")

        document_oids = await self._validate_document_ids(user["id"], payload.documents)
        now = utcnow()
        application_doc = {
            "application_number": await self._generate_application_number(),
            "user_id": parse_object_id(user["id"], "user_id"),
            "scheme_id": parse_object_id(scheme["id"], "scheme_id"),
            "scheme_name": scheme.get("name", ""),
            "status": ApplicationStatus.draft.value,
            "documents": document_oids,
            "form_data": payload.form_data,
            "notes": payload.notes,
            "submitted_at": None,
            "created_at": now,
            "updated_at": now,
        }
        created = await self.applications.create(application_doc)

        await self.history.add(
            {
                "application_id": parse_object_id(created["id"], "application_id"),
                "user_id": parse_object_id(user["id"], "user_id"),
                "action": "created",
                "from_status": None,
                "to_status": ApplicationStatus.draft.value,
                "note": None,
                "changed_by": user["id"],
                "created_at": now,
            }
        )
        await self.notifications.create(
            user["id"],
            title="Application draft created",
            message=(
                f"Your application {created['application_number']} for "
                f"{created['scheme_name']} has been created."
            ),
            notification_type=NotificationType.info,
            category="application",
            related_entity_type="application",
            related_entity_id=created["id"],
        )
        return created

    async def list_applications(
        self,
        user_id: str,
        *,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        skip = (page - 1) * page_size
        docs, total = await self.applications.list_by_user(
            user_id, status=status, skip=skip, limit=page_size
        )
        return build_page(docs, total, page, page_size)

    async def get_application(self, user_id: str, application_id: str) -> dict[str, Any]:
        return await self._get_owned(user_id, application_id)

    async def update_application(
        self,
        user: dict[str, Any],
        application_id: str,
        payload: ApplicationUpdateRequest,
    ) -> dict[str, Any]:
        application = await self._get_owned(user["id"], application_id)
        fields_set = payload.model_fields_set
        if not fields_set:
            raise BadRequestError("No fields provided to update", "empty_update")

        current_status = application["status"]
        target_status = payload.status.value if payload.status is not None else None
        status_changes = target_status is not None and target_status != current_status
        role = user.get("role", UserRole.citizen.value)

        if status_changes:
            allowed_next = ALLOWED_TRANSITIONS.get(current_status, set())
            if target_status not in allowed_next:
                raise ConflictError(
                    f"Cannot transition application from '{current_status}' to '{target_status}'",
                    "invalid_status_transition",
                )
            allowed_for_role = CITIZEN_TRANSITIONS if role != UserRole.admin.value else ALLOWED_TRANSITIONS
            if target_status not in allowed_for_role.get(current_status, set()):
                raise ForbiddenError(
                    f"Your role is not permitted to set status to '{target_status}'",
                    "status_transition_forbidden",
                )

        mutable_present = any(name in fields_set for name in ("notes", "form_data", "documents"))
        if mutable_present:
            if current_status in TERMINAL_STATUSES:
                raise ConflictError(
                    "Cannot modify a closed application", "application_closed"
                )
            if role != UserRole.admin.value and current_status not in EDITABLE_STATUSES:
                raise ConflictError(
                    "Application can only be edited in draft or documents_required status",
                    "application_not_editable",
                )

        updates: dict[str, Any] = {}
        changed_fields: list[str] = []

        if status_changes:
            updates["status"] = target_status
            changed_fields.append("status")
            if (
                target_status == ApplicationStatus.submitted.value
                and not application.get("submitted_at")
            ):
                updates["submitted_at"] = utcnow()

        if "notes" in fields_set:
            updates["notes"] = payload.notes
            changed_fields.append("notes")

        if "form_data" in fields_set:
            updates["form_data"] = payload.form_data or {}
            changed_fields.append("form_data")

        if "documents" in fields_set and payload.documents is not None:
            document_oids = await self._validate_document_ids(user["id"], payload.documents)
            updates["documents"] = document_oids
            changed_fields.append("documents")

        if not updates:
            return application

        now = utcnow()
        updates["updated_at"] = now
        updated = await self.applications.update(application_id, updates)
        if updated is None:  # pragma: no cover
            raise NotFoundError("Application not found", "application_not_found")

        await self.history.add(
            {
                "application_id": parse_object_id(application["id"], "application_id"),
                "user_id": parse_object_id(application["user_id"], "user_id"),
                "action": "status_changed" if status_changes else "updated",
                "from_status": current_status if status_changes else None,
                "to_status": target_status if status_changes else None,
                "note": payload.notes if "notes" in fields_set else None,
                "changed_by": user["id"],
                "changed_fields": changed_fields,
                "created_at": now,
            }
        )

        if status_changes:
            await self.notifications.create(
                application["user_id"],
                title="Application status updated",
                message=(
                    f"Your application {application['application_number']} status changed "
                    f"from '{current_status}' to '{target_status}'."
                ),
                notification_type=NotificationType.info,
                category="application",
                related_entity_type="application",
                related_entity_id=application["id"],
            )
        return updated

    async def get_history(
        self, user_id: str, application_id: str
    ) -> list[dict[str, Any]]:
        await self._get_owned(user_id, application_id)
        return await self.history.list_by_application(application_id)
