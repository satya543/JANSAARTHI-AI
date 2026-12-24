"""Supabase database connection management and FastAPI dependency.

Supabase/PostgreSQL is the single primary database. ``DatabaseManager`` owns
the process-wide Supabase client manager and exposes a ``SupabaseGateway`` to
repositories through ``get_db``.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import Request

from app.core.config import Settings
from app.core.exceptions import DatabaseUnavailableError
from app.integrations.supabase.client import SupabaseManager
from app.integrations.supabase.gateway import SupabaseGateway

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Owns the Supabase client lifecycle."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client_manager = SupabaseManager(settings)
        self.gateway = SupabaseGateway(self.client_manager)
        self.connected = False

    @property
    def last_error(self) -> str | None:
        return self.client_manager.last_error

    async def connect(self) -> bool:
        self.connected = await self.client_manager.connect()
        return self.connected

    async def ping(self) -> bool:
        self.connected = await self.client_manager.ping()
        return self.connected

    async def close(self) -> None:
        await self.client_manager.close()
        self.connected = False


async def get_db(request: Request) -> Any:
    """Return a live Supabase gateway (503 when unavailable).

    Tests override this dependency with an in-memory Supabase-compatible
    database double.
    """
    manager: DatabaseManager | None = getattr(request.app.state, "db_manager", None)
    if manager is None:
        raise DatabaseUnavailableError()
    if not await manager.ping():
        raise DatabaseUnavailableError()
    return manager.gateway
