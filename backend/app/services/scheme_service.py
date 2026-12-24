"""Scheme catalogue service."""

from __future__ import annotations

from typing import Any

from app.core.exceptions import BadRequestError, NotFoundError
from app.repositories.schemes import SchemeRepository
from app.utils.pagination import build_page


class SchemeService:
    def __init__(self, db: Any) -> None:
        self.schemes = SchemeRepository(db)

    async def list_schemes(
        self,
        *,
        search: str | None = None,
        category: str | None = None,
        state: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        skip = (page - 1) * page_size
        docs, total = await self.schemes.list(
            search=search,
            category=category,
            state=state,
            active_only=True,
            skip=skip,
            limit=page_size,
        )
        return build_page(docs, total, page, page_size)

    async def get_scheme(self, identifier: str) -> dict[str, Any]:
        scheme = await self.schemes.find_by_identifier(identifier)
        if scheme is None:
            raise NotFoundError("Scheme not found", "scheme_not_found")
        return scheme

    async def get_sources(self, identifier: str) -> dict[str, Any]:
        scheme = await self.get_scheme(identifier)
        return {
            "scheme_id": scheme["id"],
            "slug": scheme.get("slug"),
            "name": scheme.get("name"),
            "ministry": scheme.get("ministry"),
            "state": scheme.get("state"),
            "official_url": scheme.get("official_url") or scheme.get("application_url"),
            "apply_mode": scheme.get("apply_mode"),
            "deadline": scheme.get("deadline"),
            "updated_at": scheme.get("updated_at"),
        }

    async def compare_schemes(self, raw_ids: list[str]) -> dict[str, Any]:
        identifiers: list[str] = []
        for raw in raw_ids:
            for part in str(raw).split(","):
                cleaned = part.strip()
                if cleaned and cleaned not in identifiers:
                    identifiers.append(cleaned)

        if len(identifiers) < 2:
            raise BadRequestError(
                "Provide at least two distinct scheme IDs to compare",
                "invalid_compare_request",
            )
        if len(identifiers) > 5:
            raise BadRequestError(
                "At most five schemes can be compared at once",
                "invalid_compare_request",
            )

        schemes: list[dict[str, Any]] = []
        missing: list[str] = []
        for identifier in identifiers:
            scheme = await self.schemes.find_by_identifier(identifier)
            if scheme is None:
                missing.append(identifier)
            else:
                schemes.append(scheme)

        if missing:
            raise NotFoundError(
                f"Scheme(s) not found: {', '.join(missing)}", "scheme_not_found"
            )
        return {"schemes": schemes, "count": len(schemes)}
