"""Cryptographically secure 6-digit email OTP service with SMTP and HTTPS delivery."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import logging
import secrets
import smtplib
from datetime import UTC, datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Any, Protocol
from uuid import uuid4

import httpx
from app.core.config import Settings
from app.core.exceptions import (
    AppError,
    BadRequestError,
    RateLimitError,
    UnauthorizedError,
)
from app.repositories.base import BaseRepository
from app.utils.time import utcnow

logger = logging.getLogger(__name__)

# Process-local HMAC-hashed OTP fallback ONLY when `public.auth_otps` migration
# has not yet been applied in non-production environments.
_DEV_MEMORY_OTPS: list[dict[str, Any]] = []


class EmailSenderProtocol(Protocol):
    async def send_otp_email(self, to_email: str, otp_code: str, purpose: str, expires_minutes: int) -> None: ...


class SMTPEmailSender:
    """Sends branded JANSAARTHI-AI verification emails via SMTP."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def _build_message(self, to_email: str, otp_code: str, purpose: str, expires_minutes: int) -> MIMEMultipart:
        sender = self.settings.email_name or "no-reply@jansaarthi.in"
        support = self.settings.support_contact_email
        purpose_label = {
            "register": "Complete Your Citizen Registration",
            "login": "Sign-In Verification Code",
            "reset": "Password Reset Verification",
        }.get(purpose, "Email Verification Code")

        msg = MIMEMultipart("alternative")
        msg["Subject"] = "JANSAARTHI-AI — Your Email Verification Code"
        msg["From"] = f"JANSAARTHI-AI <{sender}>"
        msg["To"] = to_email

        text_body = (
            f"JANSAARTHI-AI — Indian Government Scheme & Document Assistant\n\n"
            f"{purpose_label}\n"
            f"Your 6-digit verification code is: {otp_code}\n\n"
            f"This code expires in {expires_minutes} minutes and can only be used once.\n"
            f"Security Notice: Never share this code with anyone. JANSAARTHI-AI officials "
            f"will never ask for your OTP over phone or chat.\n\n"
            f"Need help? Contact {support}\n"
        )

        html_body = f"""<!DOCTYPE html>
<html lang="en">
<body style="margin:0;padding:0;background:#F7F5ED;font-family:'Plus Jakarta Sans',Arial,sans-serif;color:#202B28;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="padding:32px 16px;">
    <tr>
      <td align="center">
        <table role="presentation" width="560" cellspacing="0" cellpadding="0" style="background:#FFFFFF;border:1px solid #DCE8D8;border-radius:16px;overflow:hidden;">
          <tr>
            <td style="background:#173A32;padding:24px 32px;color:#F7F5ED;">
              <div style="font-size:12px;letter-spacing:2px;text-transform:uppercase;color:#C7A96B;font-weight:700;">JANSAARTHI-AI</div>
              <h1 style="margin:8px 0 0;font-size:22px;font-weight:700;color:#F7F5ED;">{purpose_label}</h1>
            </td>
          </tr>
          <tr>
            <td style="padding:32px;">
              <p style="margin:0 0 16px;font-size:15px;line-height:1.6;color:#202B28;">
                Use the six-digit verification code below to securely verify your JANSAARTHI-AI session:
              </p>
              <div style="margin:24px 0;padding:20px;background:#F7F5ED;border:1px solid #C7A96B;border-radius:12px;text-align:center;">
                <span style="font-family:monospace;font-size:34px;font-weight:800;letter-spacing:10px;color:#173A32;">{otp_code}</span>
              </div>
              <p style="margin:0 0 12px;font-size:14px;color:#245B4A;">
                <strong>Expiration Notice:</strong> This single-use code expires in <strong>{expires_minutes} minutes</strong>.
              </p>
              <div style="margin-top:20px;padding:14px 16px;background:#EAE8DF;border-left:4px solid #173A32;border-radius:6px;font-size:13px;line-height:1.5;color:#202B28;">
                <strong>Security Warning:</strong> Never share this verification code with anyone.
                If you did not request this code, please ignore this email or contact our support desk immediately.
              </div>
              <p style="margin:24px 0 0;font-size:12px;color:#55635E;">
                Support Contact: <a href="mailto:{support}" style="color:#245B4A;">{support}</a>
              </p>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""

        msg.attach(MIMEText(text_body, "plain", "utf-8"))
        msg.attach(MIMEText(html_body, "html", "utf-8"))
        return msg

    def _send_sync(self, to_email: str, otp_code: str, purpose: str, expires_minutes: int) -> None:
        if not self.settings.email_name or not self.settings.email_password:
            raise BadRequestError("Email SMTP credentials are not configured", "smtp_not_configured")
        msg = self._build_message(to_email, otp_code, purpose, expires_minutes)
        with smtplib.SMTP(self.settings.smtp_host, self.settings.smtp_port, timeout=15) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(self.settings.email_name, self.settings.email_password)
            refused = server.sendmail(self.settings.email_name, [to_email], msg.as_string())
            if refused:
                raise BadRequestError("Email recipient was rejected by SMTP server", "email_delivery_failed")

    async def send_otp_email(self, to_email: str, otp_code: str, purpose: str, expires_minutes: int) -> None:
        await asyncio.to_thread(self._send_sync, to_email, otp_code, purpose, expires_minutes)


class ResendEmailSender:
    """Sends OTP email through Resend's HTTPS API (works on Render Free)."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def send_otp_email(self, to_email: str, otp_code: str, purpose: str, expires_minutes: int) -> None:
        api_key = self.settings.resend_api_key
        sender = self.settings.email_from or self.settings.email_name
        if not api_key or not sender:
            raise AppError(
                "Email delivery is not configured. Set RESEND_API_KEY and EMAIL_FROM.",
                "email_provider_not_configured",
                status_code=503,
            )

        message = SMTPEmailSender(self.settings)._build_message(
            to_email, otp_code, purpose, expires_minutes
        )
        parts = message.get_payload()
        payload = {
            "from": sender,
            "to": [to_email],
            "subject": str(message["Subject"]),
            "text": parts[0].get_payload(decode=True).decode("utf-8"),
            "html": parts[1].get_payload(decode=True).decode("utf-8"),
        }
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    "https://api.resend.com/emails",
                    headers={"Authorization": f"Bearer {api_key}"},
                    json=payload,
                )
        except httpx.HTTPError as exc:
            logger.warning("OTP email API request failed (%s)", type(exc).__name__)
            raise AppError(
                "Email delivery is temporarily unavailable. Please try again shortly.",
                "email_delivery_unavailable",
                status_code=503,
            ) from exc

        if not response.is_success:
            logger.warning("OTP email API rejected delivery (status=%s)", response.status_code)
            raise AppError(
                "Email delivery is temporarily unavailable. Please try again shortly.",
                "email_delivery_unavailable",
                status_code=503,
            )


def create_email_sender(settings: Settings) -> EmailSenderProtocol:
    if settings.otp_email_provider == "resend":
        return ResendEmailSender(settings)
    return SMTPEmailSender(settings)


class OTPService(BaseRepository):
    """Manages cryptographically secure 6-digit OTP lifecycle in Supabase."""

    table_name = "auth_otps"

    def __init__(
        self,
        db: Any,
        settings: Settings,
        email_sender: EmailSenderProtocol | None = None,
    ) -> None:
        super().__init__(db)
        self.settings = settings
        self.email_sender = email_sender or create_email_sender(settings)

    def _secret(self) -> bytes:
        raw = self.settings.otp_hmac_secret or self.settings.supabase_jwt_secret
        return raw.encode("utf-8")

    def _hash_otp(self, email: str, purpose: str, otp_code: str) -> str:
        msg = f"{email.strip().lower()}:{purpose}:{otp_code}".encode()
        return hmac.new(self._secret(), msg, hashlib.sha256).hexdigest()

    @staticmethod
    def generate_code() -> str:
        return f"{secrets.randbelow(1_000_000):06d}"

    @staticmethod
    def _parse_ts(val: Any) -> datetime:
        if isinstance(val, datetime):
            return val if val.tzinfo else val.replace(tzinfo=UTC)
        if isinstance(val, str):
            dt = datetime.fromisoformat(val)
            return dt if dt.tzinfo else dt.replace(tzinfo=UTC)
        return utcnow()

    async def issue_otp(
        self,
        *,
        email: str,
        purpose: str,
        user_id: str | None = None,
        ip_address: str | None = None,
        enforce_cooldown: bool = False,
    ) -> dict[str, Any]:
        normalized_email = email.strip().lower()
        email_delivery_configured = (
            bool(self.settings.resend_api_key and (self.settings.email_from or self.settings.email_name))
            if self.settings.otp_email_provider == "resend"
            else bool(self.settings.email_name and self.settings.email_password)
        )
        if self.settings.app_env == "production" and not email_delivery_configured:
            raise AppError(
                "Email delivery is not configured for the selected provider.",
                "email_provider_not_configured",
                status_code=503,
            )
        now = utcnow()
        use_memory_fallback = False
        try:
            existing = await self._find_many(
                {"email": normalized_email, "purpose": purpose, "is_used": False, "invalidated": False},
                sort=[("created_at", -1)],
                limit=10,
            )
        except AppError as exc:
            if exc.error_code == "database_table_missing" and self.settings.app_env != "production":
                logger.warning("auth_otps table missing; using dev fallback store (apply 004_v3_platform_tables.sql)")
                use_memory_fallback = True
                existing = [
                    r for r in _DEV_MEMORY_OTPS
                    if r["email"] == normalized_email and r["purpose"] == purpose and not r["is_used"] and not r["invalidated"]
                ]
                existing.sort(key=lambda r: r["created_at"], reverse=True)
            else:
                raise

        if enforce_cooldown and existing:
            latest_created = self._parse_ts(existing[0].get("created_at"))
            elapsed = (now - latest_created).total_seconds()
            cooldown = self.settings.otp_resend_cooldown_seconds
            if elapsed < cooldown:
                raise RateLimitError(max(1, int(cooldown - elapsed)))

        # Invalidate all prior active OTPs for this email + purpose
        for row in existing:
            if use_memory_fallback:
                row["invalidated"] = True
            else:
                await self.collection.update_one({"id": row["id"]}, {"$set": {"invalidated": True}})

        otp_code = self.generate_code()
        otp_hash = self._hash_otp(normalized_email, purpose, otp_code)
        expires_at = now + timedelta(seconds=self.settings.otp_expiry_seconds)

        record_doc = {
            "id": str(uuid4()),
            "email": normalized_email,
            "user_id": user_id,
            "purpose": purpose,
            "otp_hash": otp_hash,
            "attempts": 0,
            "max_attempts": self.settings.otp_max_attempts,
            "is_used": False,
            "invalidated": False,
            "ip_address": ip_address,
            "expires_at": expires_at.isoformat(),
            "created_at": now.isoformat(),
        }
        if use_memory_fallback:
            _DEV_MEMORY_OTPS.append(record_doc)
        else:
            await self._insert(record_doc)

        expires_minutes = max(1, self.settings.otp_expiry_seconds // 60)
        if email_delivery_configured:
            try:
                await self.email_sender.send_otp_email(normalized_email, otp_code, purpose, expires_minutes)
            except Exception:
                if not use_memory_fallback:
                    await self.collection.update_one(
                        {"id": record_doc["id"]}, {"$set": {"invalidated": True}}
                    )
                raise
        elif self.settings.app_env != "production":
            logger.info("OTP generated in non-SMTP dev/test mode for purpose=%s", purpose)

        return {
            "otp_required": True,
            "purpose": purpose,
            "expires_in": self.settings.otp_expiry_seconds,
            "resend_cooldown": self.settings.otp_resend_cooldown_seconds,
            "message": "If the email is eligible, a 6-digit verification code has been sent.",
        }

    async def verify_otp(self, *, email: str, purpose: str, otp_code: str) -> dict[str, Any]:
        normalized_email = email.strip().lower()
        code = otp_code.strip()
        if len(code) != 6 or not code.isdigit():
            raise UnauthorizedError("Verification code must be 6 digits", "invalid_otp")

        use_memory_fallback = False
        try:
            records = await self._find_many(
                {"email": normalized_email, "purpose": purpose, "is_used": False, "invalidated": False},
                sort=[("created_at", -1)],
                limit=1,
            )
        except AppError as exc:
            if exc.error_code == "database_table_missing" and self.settings.app_env != "production":
                use_memory_fallback = True
                records = [
                    r for r in _DEV_MEMORY_OTPS
                    if r["email"] == normalized_email and r["purpose"] == purpose and not r["is_used"] and not r["invalidated"]
                ]
                records.sort(key=lambda r: r["created_at"], reverse=True)
            else:
                raise
        if not records:
            raise UnauthorizedError("Invalid or expired verification code", "invalid_otp")

        record = records[0]
        now = utcnow()
        expires_at = self._parse_ts(record.get("expires_at"))
        if now > expires_at:
            if use_memory_fallback:
                record["invalidated"] = True
            else:
                await self.collection.update_one({"id": record["id"]}, {"$set": {"invalidated": True}})
            raise UnauthorizedError("Verification code has expired", "otp_expired")

        attempts = int(record.get("attempts") or 0)
        max_attempts = int(record.get("max_attempts") or self.settings.otp_max_attempts)
        if attempts >= max_attempts:
            if use_memory_fallback:
                record["invalidated"] = True
            else:
                await self.collection.update_one({"id": record["id"]}, {"$set": {"invalidated": True}})
            raise UnauthorizedError("Maximum verification attempts exceeded", "otp_max_attempts")

        expected_hash = self._hash_otp(normalized_email, purpose, code)
        if not hmac.compare_digest(expected_hash, str(record.get("otp_hash", ""))):
            new_attempts = attempts + 1
            if use_memory_fallback:
                record["attempts"] = new_attempts
                if new_attempts >= max_attempts:
                    record["invalidated"] = True
            else:
                patch: dict[str, Any] = {"attempts": new_attempts}
                if new_attempts >= max_attempts:
                    patch["invalidated"] = True
                await self.collection.update_one({"id": record["id"]}, {"$set": patch})
            raise UnauthorizedError("Invalid or expired verification code", "invalid_otp")

        # Mark single-use OTP as consumed
        if use_memory_fallback:
            record["is_used"] = True
            record["used_at"] = now.isoformat()
        else:
            await self.collection.update_one(
                {"id": record["id"]},
                {"$set": {"is_used": True, "used_at": now.isoformat()}},
            )
        return {
            "verified": True,
            "email": normalized_email,
            "purpose": purpose,
            "user_id": record.get("user_id"),
        }
