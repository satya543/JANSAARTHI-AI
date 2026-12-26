"""Intelligent Government Form-Filling Assistant endpoints."""

from __future__ import annotations

import json
import re
from typing import Annotated, Any

from app.core.deps import CurrentUser, DbDep
from app.core.exceptions import NotFoundError
from app.repositories.base import BaseRepository
from app.schemas.common import RequestModel
from app.utils.time import utcnow
from fastapi import APIRouter, File, Form, Response, UploadFile, status
from pydantic import Field

router = APIRouter(prefix="/forms", tags=["Form Assistant"])

_COMMON_FORM_FIELDS = [
    ("full_name", "Applicant Full Name", ["name", "applicant", "full_name"]),
    ("father_or_spouse_name", "Father / Spouse Name", ["father", "spouse", "guardian"]),
    ("date_of_birth", "Date of Birth / Age", ["dob", "birth", "age"]),
    ("annual_income", "Annual Family Income (INR)", ["income", "annual_income", "rupees"]),
    ("aadhaar_last4", "Aadhaar Reference (Masked)", ["aadhaar", "uid"]),
    ("address", "Residential Address", ["address", "village", "district", "pin"]),
    ("state", "State / UT", ["state"]),
    ("category", "Social Category", ["category", "caste"]),
    ("education_level", "Education Qualification", ["education", "course", "school", "college"]),
    ("bank_account", "Bank Account / IFSC", ["bank", "ifsc", "account"]),
]


class FormDraftUpdate(RequestModel):
    draft_payload: dict[str, Any] = Field(default_factory=dict)
    user_approved: bool = False
    status: str = Field(default="reviewed", pattern="^(draft|reviewed|approved|downloaded)$")


@router.post("/extract", status_code=status.HTTP_201_CREATED, summary="Analyze form and map fields from Document Vault")
async def extract_and_map_form(
    current_user: CurrentUser,
    db: DbDep,
    form_name: Annotated[str, Form()] = "Government Application Form",
    form_text: Annotated[str, Form()] = "",
    file: Annotated[UploadFile | None, File()] = None,
) -> dict:
    raw_text = form_text
    if file is not None and not raw_text:
        content = await file.read()
        raw_text = content.decode("utf-8", errors="ignore")[:15000]
        if not form_name or form_name == "Government Application Form":
            form_name = file.filename or form_name

    lowered = raw_text.lower()
    identified: list[dict[str, Any]] = []
    for key, label, hints in _COMMON_FORM_FIELDS:
        if not lowered or any(h in lowered for h in hints):
            identified.append({"field_key": key, "label": label, "required": True})

    if not identified:
        identified = [{"field_key": k, "label": lbl, "required": True} for k, lbl, _ in _COMMON_FORM_FIELDS[:6]]

    # Fetch only this citizen's owned documents
    docs = await BaseRepository(db).db["documents"].find({"user_id": current_user["id"]}).to_list(length=50)

    mapped_fields: list[dict[str, Any]] = []
    missing_fields: list[dict[str, Any]] = []
    draft_payload: dict[str, Any] = {}

    for field in identified:
        fkey = field["field_key"]
        matched_val = None
        source_doc_id = None
        source_doc_name = None
        page_num = 1

        for doc in docs:
            ext = doc.get("extracted_data") or {}
            if isinstance(ext, dict) and ext.get(fkey):
                matched_val = ext[fkey]
                source_doc_id = doc.get("id")
                source_doc_name = doc.get("file_name")
                page_num = int(ext.get("page_number") or 1)
                break
            # Fallback to citizen profile fields only when explicitly present
        if matched_val is None and current_user.get(fkey):
            matched_val = current_user.get(fkey)
            source_doc_name = "Citizen Profile"

        if matched_val is not None:
            draft_payload[fkey] = matched_val
            mapped_fields.append(
                {
                    "field_key": fkey,
                    "label": field["label"],
                    "value": matched_val,
                    "source_document_id": source_doc_id,
                    "source_document_name": source_doc_name,
                    "page_number": page_num,
                    "confidence": 0.9 if source_doc_id else 0.75,
                    "requires_manual_verification": True,
                }
            )
        else:
            missing_fields.append(
                {
                    "field_key": fkey,
                    "label": field["label"],
                    "reason": "Not found in verified Citizen Document Vault",
                }
            )

    class _FormRepo(BaseRepository):
        table_name = "form_extractions"

    saved = await _FormRepo(db)._insert(
        {
            "user_id": current_user["id"],
            "form_name": re.sub(r"\s+", " ", form_name).strip()[:200],
            "identified_fields": identified,
            "mapped_fields": mapped_fields,
            "missing_fields": missing_fields,
            "draft_payload": draft_payload,
            "user_approved": False,
            "status": "draft",
            "created_at": utcnow().isoformat(),
            "updated_at": utcnow().isoformat(),
        }
    )
    return saved


@router.get("/", summary="List citizen form drafts")
async def list_forms(current_user: CurrentUser, db: DbDep) -> dict:
    rows = await BaseRepository(db).db["form_extractions"].find({"user_id": current_user["id"]}).to_list(length=50)
    return {"items": rows, "total": len(rows)}


@router.get("/{form_id}", summary="Get a form draft")
async def get_form(form_id: str, current_user: CurrentUser, db: DbDep) -> dict:
    doc = await BaseRepository(db).db["form_extractions"].find_one({"id": form_id, "user_id": current_user["id"]})
    if not doc:
        raise NotFoundError("Form draft not found", "form_not_found")
    return doc


@router.patch("/{form_id}", summary="Review, edit, and approve mapped form fields")
async def update_form(form_id: str, payload: FormDraftUpdate, current_user: CurrentUser, db: DbDep) -> dict:
    col = BaseRepository(db).db["form_extractions"]
    existing = await col.find_one({"id": form_id, "user_id": current_user["id"]})
    if not existing:
        raise NotFoundError("Form draft not found", "form_not_found")
    merged = {**(existing.get("draft_payload") or {}), **payload.draft_payload}
    await col.update_one(
        {"id": form_id},
        {
            "$set": {
                "draft_payload": merged,
                "user_approved": payload.user_approved,
                "status": "approved" if payload.user_approved else payload.status,
                "updated_at": utcnow().isoformat(),
            }
        },
    )
    return await col.find_one({"id": form_id})


@router.get("/{form_id}/download", summary="Download reviewed form draft")
async def download_form(form_id: str, current_user: CurrentUser, db: DbDep) -> Response:
    col = BaseRepository(db).db["form_extractions"]
    doc = await col.find_one({"id": form_id, "user_id": current_user["id"]})
    if not doc:
        raise NotFoundError("Form draft not found", "form_not_found")
    await col.update_one({"id": form_id}, {"$set": {"status": "downloaded", "updated_at": utcnow().isoformat()}})
    export_payload = {
        "notice": "JANSAARTHI-AI Draft Application Summary — Review before official portal submission.",
        "form_name": doc.get("form_name"),
        "user_approved": doc.get("user_approved"),
        "draft_payload": doc.get("draft_payload"),
        "mapped_fields": doc.get("mapped_fields"),
        "missing_fields": doc.get("missing_fields"),
    }
    return Response(
        content=json.dumps(export_payload, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="jansaarthi-form-{form_id[:8]}.json"'},
    )
