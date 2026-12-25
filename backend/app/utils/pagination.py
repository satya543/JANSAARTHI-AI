"""Pagination helpers."""

from __future__ import annotations

import math
from typing import Any


def build_page(items: list[Any], total: int, page: int, page_size: int) -> dict[str, Any]:
    pages = math.ceil(total / page_size) if total > 0 else 0
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": pages,
    }
