"""Authentication endpoints backed by Supabase Auth."""

from __future__ import annotations

from typing import Annotated

from app.core.deps import (
    AuthAdapterDep,
    CurrentUser,
    DbDep,
    SettingsDep,
    bearer_scheme,
)
from app.core.rate_limit import auth_rate_limit, default_rate_limit
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    OTPChallengeResponse,
    OTPSendRequest,
    OTPVerifyRequest,
    OTPVerifyResponse,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
)
from app.schemas.common import MessageResponse
from app.schemas.user import UserOut
from app.services.auth_service import AuthService
from app.services.otp_service import OTPService
from fastapi import APIRouter, Depends, Request, status
from fastapi.security import HTTPAuthorizationCredentials

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new citizen account via Supabase Auth",
    dependencies=[Depends(auth_rate_limit)],
)
async def register(
    payload: RegisterRequest,
    db: DbDep,
    settings: SettingsDep,
    auth_adapter: AuthAdapterDep,
) -> dict:
    return await AuthService(db, settings, auth_adapter).register_verified_user(payload)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Log in via Supabase Auth and obtain an access token",
    dependencies=[Depends(auth_rate_limit)],
)
async def login(
    payload: LoginRequest,
    db: DbDep,
    settings: SettingsDep,
    auth_adapter: AuthAdapterDep,
) -> dict:
    return await AuthService(db, settings, auth_adapter).login(payload)


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Log out the current Supabase Auth session",
    dependencies=[Depends(default_rate_limit)],
)
async def logout(
    current_user: CurrentUser,
    db: DbDep,
    settings: SettingsDep,
    auth_adapter: AuthAdapterDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)] = None,
) -> dict:
    token = credentials.credentials if credentials else ""
    return await AuthService(db, settings, auth_adapter).logout(token)


@router.get(
    "/me",
    response_model=UserOut,
    summary="Get the authenticated user",
    dependencies=[Depends(default_rate_limit)],
)
async def me(current_user: CurrentUser) -> dict:
    return current_user


@router.post(
    "/register/initiate",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register and sign in without email OTP",
    dependencies=[Depends(auth_rate_limit)],
)
async def register_initiate(
    payload: RegisterRequest,
    db: DbDep,
    settings: SettingsDep,
    auth_adapter: AuthAdapterDep,
) -> dict:
    # Keep the old route as a direct-session alias for existing clients.
    return await AuthService(db, settings, auth_adapter).register_verified_user(payload)


@router.post(
    "/login/initiate",
    response_model=TokenResponse,
    summary="Sign in with email and password without email OTP",
    dependencies=[Depends(auth_rate_limit)],
)
async def login_initiate(
    payload: LoginRequest,
    db: DbDep,
    settings: SettingsDep,
    auth_adapter: AuthAdapterDep,
) -> dict:
    # Keep the old route as a direct-session alias for existing clients.
    return await AuthService(db, settings, auth_adapter).login(payload)


@router.post(
    "/otp/send",
    response_model=OTPChallengeResponse,
    summary="Send a 6-digit email OTP",
    dependencies=[Depends(auth_rate_limit)],
)
async def send_otp(
    request: Request,
    payload: OTPSendRequest,
    db: DbDep,
    settings: SettingsDep,
) -> dict:
    ip = request.client.host if request.client else None
    return await OTPService(db, settings).issue_otp(
        email=str(payload.email),
        purpose=payload.purpose,
        ip_address=ip,
    )


@router.post(
    "/otp/resend",
    response_model=OTPChallengeResponse,
    summary="Resend a 6-digit email OTP with cooldown",
    dependencies=[Depends(auth_rate_limit)],
)
async def resend_otp(
    request: Request,
    payload: OTPSendRequest,
    db: DbDep,
    settings: SettingsDep,
) -> dict:
    ip = request.client.host if request.client else None
    return await OTPService(db, settings).issue_otp(
        email=str(payload.email),
        purpose=payload.purpose,
        ip_address=ip,
        enforce_cooldown=True,
    )


@router.post(
    "/otp/verify",
    response_model=OTPVerifyResponse,
    summary="Verify a 6-digit email OTP and issue session when credentials provided",
    dependencies=[Depends(auth_rate_limit)],
)
async def verify_otp(
    payload: OTPVerifyRequest,
    db: DbDep,
    settings: SettingsDep,
) -> dict:
    otp_service = OTPService(db, settings)
    verified = await otp_service.verify_otp(
        email=str(payload.email),
        purpose="reset",
        otp_code=payload.otp_code,
    )
    return {
        "verified": True,
        "email": verified["email"],
        "purpose": "reset",
    }


@router.post(
    "/forgot-password",
    response_model=OTPChallengeResponse,
    summary="Request a 6-digit password reset OTP without email enumeration",
    dependencies=[Depends(auth_rate_limit)],
)
async def forgot_password(
    request: Request,
    payload: ForgotPasswordRequest,
    db: DbDep,
    settings: SettingsDep,
) -> dict:
    ip = request.client.host if request.client else None
    return await OTPService(db, settings).issue_otp(
        email=str(payload.email),
        purpose="reset",
        ip_address=ip,
    )


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    summary="Reset password after verifying 6-digit OTP",
    dependencies=[Depends(auth_rate_limit)],
)
async def reset_password(
    payload: ResetPasswordRequest,
    db: DbDep,
    settings: SettingsDep,
    auth_adapter: AuthAdapterDep,
) -> dict:
    await OTPService(db, settings).verify_otp(
        email=str(payload.email),
        purpose="reset",
        otp_code=payload.otp_code,
    )
    await auth_adapter.reset_password(str(payload.email), payload.new_password)
    return {"message": "Password reset completed successfully"}
