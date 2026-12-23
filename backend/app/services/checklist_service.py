"""Document checklist generation service."""

from __future__ import annotations

from typing import Any

from app.core.exceptions import BadRequestError, NotFoundError
from app.repositories.applications import ApplicationRepository
from app.repositories.checklists import ChecklistRepository
from app.repositories.documents import DocumentRepository
from app.repositories.schemes import SchemeRepository
from app.schemas.checklist import ChecklistGenerateRequest
from app.utils.time import utcnow
from app.utils.validators import parse_object_id


class ChecklistService:
    def __init__(self, db: Any) -> None:
        self.checklists = ChecklistRepository(db)
        self.schemes = SchemeRepository(db)
        self.documents = DocumentRepository(db)
        self.applications = ApplicationRepository(db)

    async def generate(
        self, user_id: str, payload: ChecklistGenerateRequest
    ) -> dict[str, Any]:
        scheme = await self.schemes.find_by_identifier(payload.scheme_id)
        if scheme is None:
            raise NotFoundError("Scheme not found", "scheme_not_found")

        application_id: Any = None
        if payload.application_id:
            application = await self.applications.find_by_id(payload.application_id)
            if application is None or application.get("user_id") != str(user_id):
                raise NotFoundError("Application not found", "application_not_found")
            if application.get("scheme_id") != scheme["id"]:
                raise BadRequestError(
                    "Application does not belong to the selected scheme",
                    "application_scheme_mismatch",
                )
            application_id = parse_object_id(payload.application_id, "application_id")

        # Latest documents first; keep the most recent upload per document type
        # that has not failed processing.
        documents, _ = await self.documents.list_by_user(
            user_id, skip=0, limit=500
        )
        docs_by_type: dict[str, dict[str, Any]] = {}
        for document in documents:
            if document.get("status") == "failed":
                continue
            doc_type = document.get("document_type", "other")
            docs_by_type.setdefault(doc_type, document)

        items: list[dict[str, Any]] = []
        for requirement in scheme.get("required_documents", []):
            code = requirement.get("code", "other")
            required = bool(requirement.get("required", True))
            matched_document = docs_by_type.get(code)
            if matched_document is not None:
                item_status = "provided"
            else:
                item_status = "missing" if required else "optional"
            items.append(
                {
                    "document_type": code,
                    "name": requirement.get("name", code),
                    "description": requirement.get("description"),
                    "required": required,
                    "status": item_status,
                    "document_id": matched_document["id"] if matched_document else None,
                }
            )

        required_items = [item for item in items if item["required"]]
        provided_required = [item for item in required_items if item["status"] == "provided"]
        if required_items:
            completion = round((len(provided_required) / len(required_items)) * 100, 2)
        else:
            completion = 100.0

        now = utcnow()
        checklist_doc = {
            "user_id": parse_object_id(user_id, "user_id"),
            "scheme_id": parse_object_id(scheme["id"], "scheme_id"),
            "scheme_name": scheme.get("name", ""),
            "application_id": application_id,
            "items": items,
            "completion_percentage": completion,
            "created_at": now,
            "updated_at": now,
        }
        return await self.checklists.create(checklist_doc)

    async def get_checklist(self, user_id: str, checklist_id: str) -> dict[str, Any]:
        checklist = await self.checklists.find_by_id(checklist_id)
        if checklist is None or checklist.get("user_id") != str(user_id):
            raise NotFoundError("Checklist not found", "checklist_not_found")
        return checklist
