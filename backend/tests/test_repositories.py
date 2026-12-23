"""Direct MongoDB repository operation tests (against in-memory mongomock)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from bson import ObjectId

from app.core.exceptions import BadRequestError
from app.models.enums import ApplicationStatus, DocumentStatus, DocumentType
from app.repositories.applications import ApplicationRepository
from app.repositories.chat import ChatMessageRepository, ChatSessionRepository
from app.repositories.checklists import ChecklistRepository
from app.repositories.documents import DocumentRepository
from app.repositories.eligibility import EligibilityRepository
from app.repositories.history import ApplicationHistoryRepository
from app.repositories.notifications import NotificationRepository
from app.repositories.schemes import SchemeRepository
from app.repositories.users import UserRepository
from app.services.seed import SCHEME_SEED, seed_schemes
from app.utils.serialization import serialize_mongo
from app.utils.time import utcnow


async def test_user_repository_crud(db):
    repo = UserRepository(db)
    user_id = str(ObjectId())
    now = utcnow()
    created = await repo.create(
        {
            "_id": ObjectId(user_id),
            "email": "repo@example.com",
            "full_name": "Repo User",
            "password_hash": "hash",
            "role": "citizen",
            "is_active": True,
            "created_at": now,
            "updated_at": now,
        }
    )
    assert created["id"] == user_id
    assert "password_hash" in created

    assert (await repo.find_by_email("REPO@Example.com"))["id"] == user_id
    assert (await repo.find_by_id(user_id))["email"] == "repo@example.com"
    assert await repo.exists_by_email("repo@example.com") is True
    assert await repo.exists_by_email("missing@example.com") is False
    assert await repo.count() == 1

    updated = await repo.update(user_id, {"full_name": "Renamed"})
    assert updated["full_name"] == "Renamed"
    assert updated["updated_at"] >= now

    assert await repo.update(str(ObjectId()), {"full_name": "Nobody"}) is None
    with pytest.raises(BadRequestError):
        await repo.find_by_id("bad-id")


async def test_document_repository_pagination_filter_delete(db):
    repo = DocumentRepository(db)
    user_id = str(ObjectId())
    other_user = str(ObjectId())
    base = utcnow()
    created_ids = []
    for index in range(3):
        doc = await repo.create(
            {
                "user_id": ObjectId(user_id),
                "original_filename": f"doc{index}.pdf",
                "stored_filename": f"{index}.pdf",
                "storage_path": f"{user_id}/{index}.pdf",
                "content_type": "application/pdf",
                "size_bytes": 100,
                "sha256": "a" * 64,
                "document_type": "aadhaar" if index < 2 else "pan",
                "status": "uploaded",
                "ai_metadata": None,
                "created_at": base + timedelta(seconds=index),
                "updated_at": base + timedelta(seconds=index),
            }
        )
        created_ids.append(doc["id"])
    await repo.create(
        {
            "user_id": ObjectId(other_user),
            "original_filename": "other.pdf",
            "stored_filename": "o.pdf",
            "storage_path": f"{other_user}/o.pdf",
            "content_type": "application/pdf",
            "size_bytes": 1,
            "sha256": "b" * 64,
            "document_type": "other",
            "status": "uploaded",
            "ai_metadata": None,
            "created_at": base,
            "updated_at": base,
        }
    )

    docs, total = await repo.list_by_user(user_id, skip=0, limit=2)
    assert total == 3
    assert len(docs) == 2
    # Sorted newest first.
    assert docs[0]["id"] == created_ids[2]
    assert docs[1]["id"] == created_ids[1]
    page2, _ = await repo.list_by_user(user_id, skip=2, limit=2)
    assert [d["id"] for d in page2] == [created_ids[0]]

    aadhaar_docs, aadhaar_total = await repo.list_by_user(
        user_id, document_type="aadhaar"
    )
    assert aadhaar_total == 2
    assert all(d["document_type"] == "aadhaar" for d in aadhaar_docs)

    status_filtered, status_total = await repo.list_by_user(
        user_id, status="processed"
    )
    assert status_total == 0 and status_filtered == []

    updated = await repo.update(created_ids[0], {"status": "processed", "ai_metadata": {"ok": True}})
    assert updated["status"] == "processed"
    assert updated["ai_metadata"] == {"ok": True}
    assert await repo.count_by_user(user_id) == 3
    assert await repo.delete(created_ids[0]) is True
    assert await repo.delete(created_ids[0]) is False
    assert await repo.find_by_id(created_ids[0]) is None

    with pytest.raises(BadRequestError):
        await repo.find_by_id("invalid")


async def test_scheme_repository_filters_and_seed(db):
    repo = SchemeRepository(db)
    now = utcnow()
    await repo.insert_many(
        [
            {
                "slug": "central-farmer",
                "name": "Central Farmer Support",
                "description": "Support for farmers",
                "category": "Agriculture",
                "state": "central",
                "tags": ["farmer", "support"],
                "is_active": True,
                "created_at": now,
                "updated_at": now,
            },
            {
                "slug": "state-health",
                "name": "Telangana Health Cover",
                "description": "Health cover for residents",
                "category": "Health",
                "state": "Telangana",
                "tags": ["health"],
                "is_active": True,
                "created_at": now,
                "updated_at": now,
            },
            {
                "slug": "inactive-one",
                "name": "Inactive Scheme",
                "description": "Old scheme",
                "category": "Health",
                "state": "all",
                "tags": [],
                "is_active": False,
                "created_at": now,
                "updated_at": now,
            },
        ]
    )
    docs, total = await repo.list(skip=0, limit=10)
    assert total == 2
    assert {d["slug"] for d in docs} == {"central-farmer", "state-health"}

    all_docs, all_total = await repo.list(active_only=False, limit=10)
    assert all_total == 3

    searched, search_total = await repo.list(search="farmer", limit=10)
    assert search_total == 1
    assert searched[0]["slug"] == "central-farmer"

    escaped, escaped_total = await repo.list(search=".*", limit=10)
    assert escaped_total == 0

    category, _ = await repo.list(category="health", limit=10)
    assert [d["slug"] for d in category] == ["state-health"]

    state, state_total = await repo.list(state="Telangana", limit=10)
    assert state_total == 2  # state-specific + central
    assert {d["slug"] for d in state} == {"central-farmer", "state-health"}

    assert (await repo.find_by_identifier("state-health"))["slug"] == "state-health"
    found_by_id = await repo.find_by_identifier(searched[0]["id"])
    assert found_by_id["slug"] == "central-farmer"
    assert await repo.find_by_identifier("missing") is None
    assert await repo.find_by_identifier(str(ObjectId())) is None

    # Seed is idempotent on a fresh database.
    fresh = type(db)("seed_test")
    inserted = await seed_schemes(fresh)
    assert inserted == len(SCHEME_SEED)
    assert await seed_schemes(fresh) == 0
    assert await SchemeRepository(fresh).count() == len(SCHEME_SEED)

    with pytest.raises(BadRequestError):
        await repo.find_by_id("bad")


async def test_application_eligibility_history_repositories(db):
    apps = ApplicationRepository(db)
    user_id = str(ObjectId())
    scheme_id = str(ObjectId())
    now = utcnow()
    created = await apps.create(
        {
            "application_number": "APP-TEST-1",
            "user_id": ObjectId(user_id),
            "scheme_id": ObjectId(scheme_id),
            "scheme_name": "Scheme",
            "status": "draft",
            "documents": [],
            "form_data": {},
            "notes": None,
            "submitted_at": None,
            "created_at": now,
            "updated_at": now,
        }
    )
    assert created["id"]
    assert (await apps.find_by_number("APP-TEST-1"))["id"] == created["id"]
    assert (await apps.find_by_id(created["id"]))["status"] == "draft"

    updated = await apps.update(created["id"], {"status": ApplicationStatus.submitted.value})
    assert updated["status"] == "submitted"
    assert await apps.update(str(ObjectId()), {"status": "draft"}) is None

    listed, total = await apps.list_by_user(user_id, status="submitted")
    assert total == 1 and listed[0]["id"] == created["id"]
    listed_draft, total_draft = await apps.list_by_user(user_id, status="draft")
    assert total_draft == 0 and listed_draft == []

    history = ApplicationHistoryRepository(db)
    entry = await history.add(
        {
            "application_id": ObjectId(created["id"]),
            "user_id": ObjectId(user_id),
            "action": "created",
            "from_status": None,
            "to_status": "draft",
            "note": None,
            "changed_by": user_id,
            "created_at": now,
        }
    )
    assert entry["application_id"] == created["id"]
    entries = await history.list_by_application(created["id"])
    assert len(entries) == 1 and entries[0]["action"] == "created"

    eligibility = EligibilityRepository(db)
    first = await eligibility.create(
        {
            "user_id": ObjectId(user_id),
            "scheme_id": ObjectId(scheme_id),
            "scheme_name": "Scheme",
            "status": "eligible",
            "eligible": True,
            "score": 100.0,
            "matched_criteria": [],
            "unmet_criteria": [],
            "missing_information": [],
            "created_at": now,
        }
    )
    await eligibility.create_many(
        [
            {
                "user_id": ObjectId(user_id),
                "scheme_id": ObjectId(str(ObjectId())),
                "scheme_name": "Other",
                "status": "not_eligible",
                "eligible": False,
                "score": 0.0,
                "matched_criteria": [],
                "unmet_criteria": ["x"],
                "missing_information": [],
                "created_at": now + timedelta(seconds=1),
            }
        ]
    )
    assessment_items, assessment_total = await eligibility.list_by_user(user_id)
    assert assessment_total == 2
    assert assessment_items[0]["scheme_name"] == "Other"  # newest first
    filtered, filtered_total = await eligibility.list_by_user(
        user_id, scheme_id=scheme_id
    )
    assert filtered_total == 1
    assert filtered[0]["id"] == first["id"]


async def test_chat_notification_checklist_repositories(db):
    sessions = ChatSessionRepository(db)
    messages = ChatMessageRepository(db)
    user_id = str(ObjectId())
    now = utcnow()
    session = await sessions.create(
        {
            "user_id": ObjectId(user_id),
            "title": "Hello",
            "last_message": None,
            "message_count": 0,
            "created_at": now,
            "updated_at": now,
        }
    )
    updated_session = await sessions.update(
        session["id"], {"message_count": 2, "last_message": "Hi"}
    )
    assert updated_session["message_count"] == 2
    assert updated_session["last_message"] == "Hi"

    listed_sessions, total_sessions = await sessions.list_by_user(user_id)
    assert total_sessions == 1 and listed_sessions[0]["id"] == session["id"]

    for index, role in enumerate(["user", "assistant", "user"]):
        await messages.create(
            {
                "session_id": ObjectId(session["id"]),
                "user_id": ObjectId(user_id),
                "role": role,
                "content": f"msg{index}",
                "language": "en",
                "provider": "ai" if role == "assistant" else None,
                "created_at": now + timedelta(seconds=index),
            }
        )
    ordered, total_messages = await messages.list_by_session(session["id"])
    assert total_messages == 3
    assert [m["content"] for m in ordered] == ["msg0", "msg1", "msg2"]
    recent = await messages.recent_by_session(session["id"], limit=2)
    assert [m["content"] for m in recent] == ["msg1", "msg2"]
    assert await messages.count_by_session(session["id"]) == 3

    notifications = NotificationRepository(db)
    note = await notifications.create(
        {
            "user_id": ObjectId(user_id),
            "title": "Title",
            "message": "Body",
            "type": "info",
            "category": "general",
            "read": False,
            "related_entity_type": None,
            "related_entity_id": None,
            "created_at": now,
            "read_at": None,
        }
    )
    assert await notifications.count_unread(user_id) == 1
    listed_notes, total_notes = await notifications.list_by_user(user_id, unread_only=True)
    assert total_notes == 1 and listed_notes[0]["id"] == note["id"]
    read_note = await notifications.update(note["id"], {"read": True, "read_at": now})
    assert read_note["read"] is True
    assert await notifications.count_unread(user_id) == 0
    await notifications.create(
        {
            "user_id": ObjectId(user_id),
            "title": "Second",
            "message": "Body",
            "type": "info",
            "category": "general",
            "read": False,
            "created_at": now,
            "read_at": None,
        }
    )
    modified = await notifications.mark_all_read(user_id, now)
    assert modified == 1
    assert await notifications.count_unread(user_id) == 0

    checklists = ChecklistRepository(db)
    checklist = await checklists.create(
        {
            "user_id": ObjectId(user_id),
            "scheme_id": ObjectId(str(ObjectId())),
            "scheme_name": "Scheme",
            "application_id": None,
            "items": [],
            "completion_percentage": 100.0,
            "created_at": now,
            "updated_at": now,
        }
    )
    assert (await checklists.find_by_id(checklist["id"]))["id"] == checklist["id"]
    listed_checklists, total_checklists = await checklists.list_by_user(user_id)
    assert total_checklists == 1 and listed_checklists[0]["id"] == checklist["id"]


def test_serialize_mongo_converts_ids_and_datetimes():
    oid = ObjectId()
    nested_oid = ObjectId()
    naive = datetime(2024, 1, 2, 3, 4, 5)
    aware = datetime(2024, 1, 2, 3, 4, 5, tzinfo=timezone.utc)
    result = serialize_mongo(
        {
            "_id": oid,
            "user_id": nested_oid,
            "created_at": naive,
            "updated_at": aware,
            "items": [{"_id": nested_oid, "value": 1}],
            "status": DocumentStatus.uploaded,
            "doc_type": DocumentType.aadhaar,
        }
    )
    assert result["id"] == str(oid)
    assert result["user_id"] == str(nested_oid)
    assert result["created_at"].tzinfo is not None
    assert result["updated_at"] == aware
    assert result["items"] == [{"id": str(nested_oid), "value": 1}]
    assert result["status"] == DocumentStatus.uploaded
