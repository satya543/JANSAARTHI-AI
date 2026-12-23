"""MongoDB connection management and index definitions.

Uses PyMongo's supported asynchronous API (``AsyncMongoClient``).
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import Request
from pymongo import ASCENDING, DESCENDING, AsyncMongoClient

from app.core.config import Settings
from app.core.exceptions import DatabaseUnavailableError

logger = logging.getLogger(__name__)


# Index specification per collection.  Keep this in one place so it is easy to
# review alongside docs/coordination/24501A05B6.md.
INDEX_SPECS: dict[str, list[tuple[list[tuple[str, int]], dict[str, Any]]]] = {
    "users": [
        ([("email", ASCENDING)], {"unique": True, "name": "uniq_users_email"}),
        ([("created_at", DESCENDING)], {"name": "users_created_at"}),
    ],
    "documents": [
        ([("user_id", ASCENDING), ("created_at", DESCENDING)], {"name": "documents_user_created"}),
        ([("user_id", ASCENDING), ("document_type", ASCENDING)], {"name": "documents_user_type"}),
        ([("user_id", ASCENDING), ("status", ASCENDING)], {"name": "documents_user_status"}),
    ],
    "schemes": [
        ([("slug", ASCENDING)], {"unique": True, "name": "uniq_schemes_slug"}),
        ([("is_active", ASCENDING), ("category", ASCENDING)], {"name": "schemes_active_category"}),
        ([("state", ASCENDING)], {"name": "schemes_state"}),
        (
            [("name", "text"), ("description", "text"), ("tags", "text")],
            {"name": "schemes_text_search", "default_language": "english"},
        ),
    ],
    "applications": [
        ([("user_id", ASCENDING), ("created_at", DESCENDING)], {"name": "applications_user_created"}),
        ([("user_id", ASCENDING), ("status", ASCENDING)], {"name": "applications_user_status"}),
        ([("application_number", ASCENDING)], {"unique": True, "name": "uniq_applications_number"}),
        ([("scheme_id", ASCENDING)], {"name": "applications_scheme"}),
    ],
    "eligibility_assessments": [
        (
            [("user_id", ASCENDING), ("created_at", DESCENDING)],
            {"name": "eligibility_user_created"},
        ),
        ([("user_id", ASCENDING), ("scheme_id", ASCENDING)], {"name": "eligibility_user_scheme"}),
    ],
    "chat_sessions": [
        ([("user_id", ASCENDING), ("updated_at", DESCENDING)], {"name": "chat_sessions_user_updated"}),
    ],
    "chat_messages": [
        (
            [("session_id", ASCENDING), ("created_at", ASCENDING)],
            {"name": "chat_messages_session_created"},
        ),
        ([("user_id", ASCENDING), ("created_at", DESCENDING)], {"name": "chat_messages_user_created"}),
    ],
    "document_checklists": [
        (
            [("user_id", ASCENDING), ("created_at", DESCENDING)],
            {"name": "checklists_user_created"},
        ),
        ([("user_id", ASCENDING), ("scheme_id", ASCENDING)], {"name": "checklists_user_scheme"}),
    ],
    "notifications": [
        (
            [("user_id", ASCENDING), ("read", ASCENDING), ("created_at", DESCENDING)],
            {"name": "notifications_user_read_created"},
        ),
        ([("user_id", ASCENDING), ("created_at", DESCENDING)], {"name": "notifications_user_created"}),
    ],
    "application_history": [
        (
            [("application_id", ASCENDING), ("created_at", ASCENDING)],
            {"name": "app_history_application_created"},
        ),
        (
            [("user_id", ASCENDING), ("created_at", DESCENDING)],
            {"name": "app_history_user_created"},
        ),
    ],
}


async def ensure_indexes(database: Any) -> None:
    """Create all documented indexes idempotently."""
    for collection_name, specs in INDEX_SPECS.items():
        collection = database[collection_name]
        for keys, options in specs:
            await collection.create_index(keys, **options)


class DatabaseManager:
    """Owns the process-wide ``AsyncMongoClient`` instance."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client: AsyncMongoClient | None = None
        self.database: Any | None = None
        self.connected: bool = False
        self.last_error: str | None = None

    async def connect(self) -> bool:
        """Create the client, ping the server and ensure indexes.

        Startup must not crash when MongoDB is temporarily unavailable so that
        Swagger/health endpoints remain reachable; protected endpoints will
        return 503 until the database is reachable.
        """
        try:
            if self.client is None:
                self.client = AsyncMongoClient(
                    self.settings.mongodb_uri,
                    serverSelectionTimeoutMS=self.settings.mongodb_server_selection_timeout_ms,
                    connectTimeoutMS=self.settings.mongodb_connect_timeout_ms,
                    tz_aware=True,
                )
                self.database = self.client[self.settings.mongodb_db_name]

            await self.client.admin.command("ping")
            await ensure_indexes(self.database)
            self.connected = True
            self.last_error = None
            logger.info("Connected to MongoDB database '%s'", self.settings.mongodb_db_name)
        except Exception as exc:  # noqa: BLE001 - never log credentials/URI
            self.connected = False
            self.last_error = type(exc).__name__
            logger.warning(
                "MongoDB is unavailable at startup (%s). Protected endpoints will return 503 until it is reachable.",
                type(exc).__name__,
            )
        return self.connected

    async def ping(self) -> bool:
        """Return True when MongoDB answers a ping."""
        if self.client is None:
            self.connected = False
            return False
        try:
            await self.client.admin.command("ping")
            self.connected = True
            return True
        except Exception as exc:  # noqa: BLE001
            self.connected = False
            self.last_error = type(exc).__name__
            return False

    async def close(self) -> None:
        if self.client is not None:
            try:
                await self.client.close()
            except Exception as exc:  # noqa: BLE001
                logger.warning("Error while closing MongoDB client (%s)", type(exc).__name__)
        self.client = None
        self.database = None
        self.connected = False


async def get_db(request: Request) -> Any:
    """FastAPI dependency returning a live MongoDB database handle.

    Raises 503 when the database cannot be reached.  Tests override this
    dependency with an in-memory database.
    """
    manager: DatabaseManager | None = getattr(request.app.state, "db_manager", None)
    if manager is None or manager.database is None:
        raise DatabaseUnavailableError()
    if not await manager.ping():
        raise DatabaseUnavailableError()
    return manager.database
