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
from app.utils.validators import parse_uuid


def _compute_completion(items: list[dict[str, Any]]) -> float:
    required_items = [item for item in items if item.get("required")]
    provided_required = [
        item for item in required_items if item.get("status") in {"provided", "verified"}
    ]
    if not required_items:
        return 100.0
    return round((len(provided_required) / len(required_items)) * 100, 2)


def _normalize_checklist(doc: dict[str, Any], *, application_id: str | None = None) -> dict[str, Any]:
    out = dict(doc)
    items = out.get("items") or []
    out.setdefault("completion_percentage", _compute_completion(items))
    out.setdefault("created_at", out.get("updated_at") or utcnow())
    if application_id is not None:
        out.setdefault("application_id", application_id)
    return out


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
            application_id = parse_uuid(payload.application_id, "application_id")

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

        now = utcnow()
        checklist_doc = {
            "user_id": parse_uuid(user_id, "user_id"),
            "scheme_id": parse_uuid(scheme["id"], "scheme_id"),
            "scheme_name": scheme.get("name", ""),
            "items": items,
            "updated_at": now,
        }
        created = await self.checklists.create(checklist_doc)
        return _normalize_checklist(created, application_id=str(application_id) if application_id else None)

    async def get_checklist(self, user_id: str, checklist_id: str) -> dict[str, Any]:
        checklist = await self.checklists.find_by_id(checklist_id)
        if checklist is None or str(checklist.get("user_id")) != str(user_id):
            raise NotFoundError("Checklist not found", "checklist_not_found")
        return _normalize_checklist(checklist)

    async def update_item_status(
        self,
        user_id: str,
        checklist_id: str,
        document_type: str,
        item_status: str,
        document_id: str | None = None,
    ) -> dict[str, Any]:
        allowed_statuses = {"provided", "missing", "optional", "verified", "pending"}
        if item_status not in allowed_statuses:
            raise BadRequestError(
                f"Invalid status '{item_status}'. Allowed: {', '.join(sorted(allowed_statuses))}",
                "invalid_checklist_status",
            )
        checklist = await self.get_checklist(user_id, checklist_id)
        if document_id is not None:
            doc = await self.documents.find_by_id(document_id)
            if doc is None or str(doc.get("user_id")) != str(user_id):
                raise NotFoundError("Document not found", "document_not_found")

        items = [dict(item) for item in checklist.get("items", [])]
        matched = False
        for item in items:
            if item.get("document_type") == document_type:
                item["status"] = item_status
                if document_id is not None:
                    item["document_id"] = document_id
                matched = True
                break
        if not matched:
            raise NotFoundError(
                f"Checklist item '{document_type}' not found", "checklist_item_not_found"
            )

        updated = await self.checklists.update(
            checklist_id,
            {"items": items},
        )
        return _normalize_checklist(updated or checklist)

    async def export_checklist(self, user_id: str, checklist_id: str) -> dict[str, Any]:
        checklist = await self.get_checklist(user_id, checklist_id)
        items = checklist.get("items", [])
        return {
            "checklist_id": checklist["id"],
            "scheme_id": checklist["scheme_id"],
            "scheme_name": checklist["scheme_name"],
            "completion_percentage": checklist.get("completion_percentage", 0.0),
            "required_count": sum(1 for i in items if i.get("required")),
            "completed_count": sum(
                1 for i in items if i.get("required") and i.get("status") in {"provided", "verified"}
            ),
            "missing_documents": [
                i.get("name") for i in items if i.get("required") and i.get("status") not in {"provided", "verified"}
            ],
            "items": items,
            "exported_at": utcnow().isoformat(),
        }
