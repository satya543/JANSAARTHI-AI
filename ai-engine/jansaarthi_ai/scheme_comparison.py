"""Scheme Comparison Intelligence (Phase 10) backed by Supabase vector store adapter."""

from __future__ import annotations

import logging
from datetime import date

from backend.eligibility.comparison import SchemeComparisonEngine
from backend.eligibility.models import (
    SchemeComparisonResult,
    SchemeDefinition,
    UserProfile,
)
from backend.eligibility.schemes_catalog import (
    REFERENCE_SCHEMES,
    load_scheme_from_mongo,
)
from jansaarthi_ai.vector_store import VectorStoreProtocol

logger = logging.getLogger(__name__)


class SchemeComparisonIntelligence:
    """Retrieve normalized schemes from Supabase (with reference fallback) and compare cleanly."""

    def __init__(
        self,
        vector_store: VectorStoreProtocol | None = None,
        comparison_engine: SchemeComparisonEngine | None = None,
    ) -> None:
        self._vector_store = vector_store
        self._comparison_engine = comparison_engine or SchemeComparisonEngine()

    def load_available_schemes(self) -> dict[str, SchemeDefinition]:
        """Load schemes from Supabase via vector store protocol; do not fabricate missing data."""
        catalog: dict[str, SchemeDefinition] = {}
        if self._vector_store is not None:
            for row in self._vector_store.fetch_schemes():
                try:
                    scheme = load_scheme_from_mongo(row)
                    catalog[scheme.scheme_id] = scheme
                except Exception as exc:  # noqa: BLE001
                    logger.warning("Skipping invalid scheme row from vector store: %s", exc)
                    continue
        if not catalog:
            catalog.update(REFERENCE_SCHEMES)
        return catalog

    def compare(
        self,
        scheme_ids: list[str],
        user_profile: UserProfile | None = None,
        reference_date: date | None = None,
    ) -> SchemeComparisonResult:
        catalog = self.load_available_schemes()
        selected: list[SchemeDefinition] = []
        missing: list[str] = []
        for sid in scheme_ids:
            scheme = catalog.get(sid)
            if scheme is None:
                missing.append(sid)
            else:
                selected.append(scheme)
        if missing:
            raise KeyError(f"Scheme(s) not found in catalog/Supabase: {', '.join(missing)}.")
        return self._comparison_engine.compare(
            schemes=selected,
            user_profile=user_profile,
            reference_date=reference_date,
        )
