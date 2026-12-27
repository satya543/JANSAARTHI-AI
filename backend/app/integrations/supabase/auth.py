"""Supabase Auth adapter and secure access-token verification.


Supabase Auth is the single source of truth for identities. Access tokens are
verified locally against the project JWT secret (HS256) or the project JWKS
endpoint (asymmetric algorithms) before any user ID is trusted. Frontend-
supplied user IDs are never used to identify the caller.
"""


from __future__ import annotations


import logging
from dataclasses import dataclass
from typing import Any


import jwt
from jwt import ExpiredSignatureError, InvalidTokenError, PyJWKClient
from supabase import acreate_client

from app.core.config import Settings
from app.core.exceptions import AppError, ConflictError, ForbiddenError, UnauthorizedError


logger = logging.getLogger(__name__)




@dataclass(frozen=True)
class SupabaseAuthResult:
    access_token: str
    expires_in: int
    user_id: str
    email: str
    user_metadata: dict[str, Any]




class SupabaseAuthAdapter:
    """Wraps Supabase Auth GoTrue and verifies Supabase-issued JWTs."""

