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
        level: str | None = None,
        ministry: str | None = None,
        beneficiary: str | None = None,
        scholarship_only: bool = False,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        effective_search = search
        if scholarship_only and not effective_search:
            effective_search = "scholarship"
        elif beneficiary and not effective_search:
            effective_search = beneficiary

        skip = (page - 1) * page_size
        docs, total = await self.schemes.list(
            search=effective_search,
            category=category,
            state=state,
            level=level,
            ministry=ministry,
            active_only=True,
            skip=skip,
            limit=page_size,
        )
        return build_page(docs, total, page, page_size)

    async def get_stats(self) -> dict[str, Any]:
        _, total = await self.schemes.list(active_only=True, skip=0, limit=1)
        _, scholarships = await self.schemes.list(search="scholarship", active_only=True, skip=0, limit=1)
        return {
            "total_schemes": total,
            "total_scholarships": scholarships,
            "source": "supabase_live",
        }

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
            "level": scheme.get("level"),
            "state": scheme.get("state"),
            "official_url": scheme.get("official_url") or scheme.get("application_url"),
            "source_name": scheme.get("source_name"),
            "source_url": scheme.get("source_url"),
            "license_attribution": scheme.get("license_attribution"),
            "source_updated_at": scheme.get("source_updated_at"),
            "missing_fields": scheme.get("missing_fields") or [],
            "apply_mode": scheme.get("apply_mode"),
            "deadline": scheme.get("deadline"),
            "updated_at": scheme.get("updated_at"),
        }

    @staticmethod
    def _build_compare_analysis(schemes: list[dict[str, Any]]) -> dict[str, Any]:
        levels = {str(s.get("level") or "unspecified").lower() for s in schemes}
        states = {str(s.get("state") or "unspecified").lower() for s in schemes}
        categories = {str(s.get("category") or "unspecified").lower() for s in schemes}
        ministries = {str(s.get("ministry") or "unspecified").lower() for s in schemes}

        similarities: list[str] = []
        differences: list[str] = []
        missing_info: dict[str, list[str]] = {}

        if len(levels) == 1 and "unspecified" not in levels:
            similarities.append(f"All compared schemes are at the {next(iter(levels)).title()} level.")
        elif len(levels) > 1:
            differences.append(f"Different government levels: {', '.join(sorted(l.title() for l in levels))}.")

        if len(states) == 1 and "unspecified" not in states:
            similarities.append(f"Same geographic scope: {next(iter(states)).title()}.")
        elif len(states) > 1:
            differences.append(f"Different geographic applicability: {', '.join(sorted(s.title() for s in states))}.")

        if len(categories) == 1 and "unspecified" not in categories:
            similarities.append(f"Shared category: {next(iter(categories)).title()}.")
        elif len(categories) > 1:
            differences.append(f"Different categories: {', '.join(sorted(c.title() for c in categories))}.")

        if len(ministries) > 1:
            differences.append("Implemented by different ministries/departments.")

        for s in schemes:
            missing: list[str] = list(s.get("missing_fields") or [])
            if not s.get("official_url") and not s.get("application_url"):
                missing.append("official_url")
            if not s.get("required_documents"):
                missing.append("required_documents")
            if not s.get("benefit_summary") and not s.get("benefits"):
                missing.append("benefits")
            if not s.get("deadline"):
                missing.append("application_deadline")
            if not s.get("eligibility_criteria"):
                missing.append("eligibility_criteria")
            if missing:
                missing_info[s.get("name", s["id"])] = sorted(set(missing))

        def _field_cell(field_name: str, val: Any, *, verify_when_present: bool = False) -> dict[str, Any]:
            if val is None or val == "" or val == []:
                return {"field": field_name, "status": "not_available_in_source", "value": None}
            return {
                "field": field_name,
                "status": "requires_official_verification" if verify_when_present else "confirmed",
                "value": val,
            }

        field_matrix = {
            s["id"]: {
                "ministry": _field_cell("ministry", s.get("ministry")),
                "level_state": _field_cell(
                    "level_state",
                    f"{s.get('level') or 'Unspecified'} ({s.get('state') or 'central'})",
                ),
                "category": _field_cell("category", s.get("category")),
                "benefits": _field_cell(
                    "benefits",
                    s.get("benefit_summary") or (", ".join(s.get("benefits") or []) or None),
                ),
                "eligibility": _field_cell(
                    "eligibility_criteria",
                    s.get("eligibility_criteria") or None,
                    verify_when_present=True,
                ),
                "required_documents": _field_cell(
                    "required_documents",
                    s.get("required_documents") or None,
                    verify_when_present=True,
                ),
                "application_deadline": _field_cell(
                    "application_deadline",
                    s.get("deadline"),
                    verify_when_present=True,
                ),
                "official_url": _field_cell(
                    "official_url",
                    s.get("official_url") or s.get("application_url"),
                ),
            }
            for s in schemes
        }

        return {
            "similarities": similarities,
            "differences": differences,
            "missing_information": missing_info,
            "field_matrix": field_matrix,
            "disclaimer": (
                "Comparison is generated strictly from verified database records. "
                "Verify final eligibility and deadlines on each official government portal."
            ),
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
        return {
            "schemes": schemes,
            "count": len(schemes),
            "analysis": self._build_compare_analysis(schemes),
        }
