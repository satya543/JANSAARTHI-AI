"""Application-level exceptions with consistent HTTP responses."""

from __future__ import annotations


class AppError(Exception):
    """Base exception handled by the global exception handlers."""

    status_code: int = 500
    error_code: str = "internal_error"

    def __init__(
        self,
        message: str,
        error_code: str | None = None,
        *,
        status_code: int | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        if error_code:
            self.error_code = error_code
        if status_code is not None:
            self.status_code = status_code
        self.headers = headers


class BadRequestError(AppError):
    status_code = 400
    error_code = "bad_request"


class UnauthorizedError(AppError):
    status_code = 401
    error_code = "unauthorized"

    def __init__(self, message: str, error_code: str | None = None, **kwargs) -> None:
        headers = kwargs.pop("headers", None) or {"WWW-Authenticate": "Bearer"}
        super().__init__(message, error_code, headers=headers, **kwargs)


class ForbiddenError(AppError):
    status_code = 403
    error_code = "forbidden"


class NotFoundError(AppError):
    status_code = 404
    error_code = "not_found"


class ConflictError(AppError):
    status_code = 409
    error_code = "conflict"


class PayloadTooLargeError(AppError):
    status_code = 413
    error_code = "file_too_large"


class UnsupportedMediaTypeError(AppError):
    status_code = 415
    error_code = "unsupported_media_type"


class RateLimitError(AppError):
    status_code = 429
    error_code = "rate_limit_exceeded"

    def __init__(self, retry_after: int = 60, message: str = "Too many requests. Please try again later.") -> None:
        super().__init__(
            message,
            "rate_limit_exceeded",
            headers={"Retry-After": str(max(1, retry_after))},
        )


class DatabaseUnavailableError(AppError):
    status_code = 503
    error_code = "database_unavailable"

    def __init__(self, message: str = "The database is currently unavailable. Please try again later.") -> None:
        super().__init__(message, "database_unavailable")


class AIServiceError(AppError):
    status_code = 502
    error_code = "ai_service_error"

    def __init__(
        self,
        message: str = "The AI service returned an error.",
        error_code: str | None = None,
        *,
        status_code: int | None = None,
    ) -> None:
        super().__init__(message, error_code or "ai_service_error", status_code=status_code)


class AIServiceTimeoutError(AppError):
    status_code = 504
    error_code = "ai_service_timeout"

    def __init__(self, message: str = "The AI service did not respond in time.") -> None:
        super().__init__(message, "ai_service_timeout")
