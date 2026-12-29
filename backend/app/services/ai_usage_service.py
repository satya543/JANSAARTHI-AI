"""Central AI usage, Gemini token accounting, and configurable cost estimation service."""

from __future__ import annotations

import json
import logging
from typing import Any

from app.core.config import Settings
from app.core.monitoring import (
    AI_REQUEST_FAILURES_TOTAL,
    AI_REQUESTS_TOTAL,
    GEMINI_ESTIMATED_COST_USD,
    GEMINI_INPUT_TOKENS,
    GEMINI_OUTPUT_TOKENS,
)
from app.repositories.base import BaseRepository
from app.utils.time import utcnow

logger = logging.getLogger(__name__)


class AIUsageService(BaseRepository):
    """Records AI token consumption & configurable cost estimates without storing PII or prompts."""

    table_name = "ai_usage_logs"

    def __init__(self, db: Any, settings: Settings) -> None:
        super().__init__(db)
        self.settings = settings

    def get_pricing_table(self) -> dict[str, dict[str, float]]:
        try:
            parsed = json.loads(self.settings.gemini_pricing_json)
            if isinstance(parsed, dict):
                return parsed
        except Exception as exc:  # noqa: BLE001
            logger.warning("Invalid GEMINI_PRICING_JSON (%s)", type(exc).__name__)
        return {}

    def estimate_cost_usd(self, model: str, input_tokens: int, output_tokens: int) -> tuple[float | None, str]:
        pricing = self.get_pricing_table()
        entry = pricing.get(model)
        if not isinstance(entry, dict):
            return None, "unknown"
        in_rate = float(entry.get("input_per_1m", 0.0))
        out_rate = float(entry.get("output_per_1m", 0.0))
        cost = ((input_tokens / 1_000_000.0) * in_rate) + ((output_tokens / 1_000_000.0) * out_rate)
        return round(cost, 6), "configured_v1"

    async def record_usage(
        self,
        *,
        provider: str,
        model: str,
        category: str,
        endpoint: str,
        input_tokens: int,
        output_tokens: int,
        is_estimated: bool,
        latency_ms: int,
        success: bool,
        error_reason: str | None = None,
    ) -> dict[str, Any]:
        total_tokens = max(0, input_tokens) + max(0, output_tokens)
        status_label = "success" if success else "failure"
        AI_REQUESTS_TOTAL.labels(
            category=category,
            provider=provider,
            model=model,
            status=status_label,
        ).inc()

        if provider == "gemini" and success:
            GEMINI_INPUT_TOKENS.labels(model=model, category=category).inc(max(0, input_tokens))
            GEMINI_OUTPUT_TOKENS.labels(model=model, category=category).inc(max(0, output_tokens))
            estimated_cost, _ = self.estimate_cost_usd(model, input_tokens, output_tokens)
            if estimated_cost is not None:
                GEMINI_ESTIMATED_COST_USD.labels(model=model, category=category).inc(estimated_cost)
        if not success:
            AI_REQUEST_FAILURES_TOTAL.labels(
                provider=provider,
                reason=error_reason or "unknown",
            ).inc()

        cost_usd, pricing_version = self.estimate_cost_usd(model, input_tokens, output_tokens)
        record = {
            "provider": provider,
            "model": model,
            "category": category,
            "endpoint": endpoint,
            "input_tokens": max(0, input_tokens),
            "output_tokens": max(0, output_tokens),
            "total_tokens": total_tokens,
            "is_estimated": is_estimated,
            "estimated_cost_usd": cost_usd if cost_usd is not None else 0.0,
            "latency_ms": max(0, latency_ms),
            "success": success,
            "created_at": utcnow().isoformat(),
        }
        try:
            saved = await self._insert(record)
            saved["pricing_version"] = pricing_version
            saved["cost_known"] = cost_usd is not None
            return saved
        except Exception as exc:  # noqa: BLE001 - never fail citizen request on metrics log error
            logger.debug("AI usage persistence skipped (%s)", type(exc).__name__)
            return record
