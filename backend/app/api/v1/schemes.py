"""Scheme catalogue endpoints."""

from __future__ import annotations

from typing import Annotated

from app.core.deps import CurrentUser, DbDep
from app.schemas.common import Page
from app.schemas.scheme import SchemeCompareResponse, SchemeOut
from app.services.scheme_service import SchemeService
from fastapi import APIRouter, Query

router = APIRouter(prefix="/schemes", tags=["Schemes"])


@router.get("/", response_model=Page[SchemeOut], summary="List and search schemes")
async def list_schemes(
    current_user: CurrentUser,
    db: DbDep,
    search: str | None = Query(default=None, max_length=100),
    category: str | None = Query(default=None, max_length=100),
    state: str | None = Query(default=None, max_length=100),
    level: str | None = Query(default=None, max_length=30),
    ministry: str | None = Query(default=None, max_length=120),
    beneficiary: str | None = Query(default=None, max_length=60),
    scholarship_only: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> dict:
    return await SchemeService(db).list_schemes(
        search=search,
        category=category,
        state=state,
        level=level,
        ministry=ministry,
        beneficiary=beneficiary,
        scholarship_only=scholarship_only,
        page=page,
        page_size=page_size,
    )


@router.get("/stats", summary="Get live scheme catalogue statistics")
async def scheme_stats(current_user: CurrentUser, db: DbDep) -> dict:
    return await SchemeService(db).get_stats()


@router.get(
    "/compare",
    response_model=SchemeCompareResponse,
    summary="Compare two to five schemes",
)
async def compare_schemes(
    current_user: CurrentUser,
    db: DbDep,
    ids: Annotated[
        list[str],
        Query(
            description="Scheme UUIDs or slugs. Repeat the parameter or use a comma-separated value.",
        ),
    ],
) -> dict:
    return await SchemeService(db).compare_schemes(ids)


@router.get("/{scheme_id}/sources", summary="Get official source information for a scheme")
async def get_scheme_sources(scheme_id: str, current_user: CurrentUser, db: DbDep) -> dict:
    return await SchemeService(db).get_sources(scheme_id)


@router.get("/{scheme_id}", response_model=SchemeOut, summary="Get a scheme by UUID or slug")
async def get_scheme(scheme_id: str, current_user: CurrentUser, db: DbDep) -> dict:
    return await SchemeService(db).get_scheme(scheme_id)
