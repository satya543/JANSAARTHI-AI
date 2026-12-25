"""Request correlation ID middleware and context accessor."""

from __future__ import annotations

import re
from contextvars import ContextVar
from uuid import uuid4

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

_REQUEST_ID_CTX: ContextVar[str | None] = ContextVar("request_id", default=None)
_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9._\-]{1,128}$")


def get_request_id() -> str | None:
    """Return the active request correlation ID, if any."""
    return _REQUEST_ID_CTX.get()


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    """Propagate or generate ``X-Request-ID`` for every HTTP request."""

    header_name = "X-Request-ID"

    async def dispatch(self, request: Request, call_next) -> Response:
        incoming = request.headers.get(self.header_name, "").strip()
        request_id = incoming if incoming and _SAFE_ID_RE.match(incoming) else str(uuid4())
        request.state.request_id = request_id
        token = _REQUEST_ID_CTX.set(request_id)
        try:
            response = await call_next(request)
        finally:
            _REQUEST_ID_CTX.reset(token)
        response.headers[self.header_name] = request_id
        return response
