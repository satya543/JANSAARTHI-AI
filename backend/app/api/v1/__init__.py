"""API v1 router assembly."""

from __future__ import annotations

from app.api.v1 import (
    admin,
    applications,
    auth,
    chatbot,
    checklists,
    documents,
    eligibility,
    forms,
    notifications,
    schemes,
    users,
)
from app.core.rate_limit import default_rate_limit
from fastapi import APIRouter, Depends

api_router = APIRouter()

# Auth register/login use the stricter auth_rate_limit dependency; /auth/me
# carries the default limiter (see auth.py).
api_router.include_router(auth.router)
api_router.include_router(admin.router)
api_router.include_router(users.router, dependencies=[Depends(default_rate_limit)])
api_router.include_router(documents.router, dependencies=[Depends(default_rate_limit)])
api_router.include_router(schemes.router, dependencies=[Depends(default_rate_limit)])
api_router.include_router(eligibility.router, dependencies=[Depends(default_rate_limit)])
api_router.include_router(applications.router, dependencies=[Depends(default_rate_limit)])
api_router.include_router(chatbot.router, dependencies=[Depends(default_rate_limit)])
api_router.include_router(checklists.router, dependencies=[Depends(default_rate_limit)])
api_router.include_router(forms.router, dependencies=[Depends(default_rate_limit)])
api_router.include_router(notifications.router, dependencies=[Depends(default_rate_limit)])
