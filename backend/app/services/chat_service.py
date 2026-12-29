"""Chatbot service.

Uses the AI module chat endpoint through ``AIServiceProtocol``. When the AI
service is unavailable or times out, the service returns a localized fallback
message; the response
``provider`` field is ``"ai"`` or ``"fallback"`` accordingly.
"""

from __future__ import annotations

import logging
import time
from datetime import timedelta
from typing import Any

from app.core.config import Settings
from app.core.exceptions import AIServiceError, AIServiceTimeoutError, NotFoundError
from app.core.monitoring import AI_SERVICE_LATENCY
from app.repositories.chat import ChatMessageRepository, ChatSessionRepository
from app.repositories.schemes import SchemeRepository
from app.schemas.ai import AIChatMessage, AIChatRequest
from app.schemas.chat import ChatQueryRequest, ChatQueryResponse
from app.services.ai_client import AIServiceProtocol
from app.services.ai_usage_service import AIUsageService
from app.utils.pagination import build_page
from app.utils.time import utcnow
from app.utils.validators import parse_uuid

logger = logging.getLogger(__name__)

class ChatService:
    def __init__(self, db: Any, settings: Settings | None = None) -> None:
        self.sessions = ChatSessionRepository(db)
        self.messages = ChatMessageRepository(db)
        self.schemes = SchemeRepository(db)
        self.db = db
        self.settings = settings

    async def _get_owned_session(self, user_id: str, session_id: str) -> dict[str, Any]:
        session = await self.sessions.find_by_id(session_id)
        if session is None or session.get("user_id") != str(user_id):
            raise NotFoundError("Chat session not found", "chat_session_not_found")
        return session

    async def _fallback_reply(
        self,
        message: str,
        context: dict[str, Any] | None,
        language: str = "en",
    ) -> tuple[str, list[str]]:
        scheme = None
        if context:
            scheme = {"id": context.get("scheme_id"), "name": context.get("scheme_name")}
        else:
            lowered = (message or "").lower()
            search_term = next(
                (term for term in ("kisan", "farmer", "agriculture", "scholarship", "pension", "health") if term in lowered),
                None,
            )
            if search_term:
                try:
                    rows, _ = await self.schemes.list(search=search_term, limit=3)
                    scheme = rows[0] if rows else None
                except Exception as exc:  # noqa: BLE001 - keep fallback copy available during catalog outages
                    logger.debug("Fallback scheme lookup skipped (%s)", type(exc).__name__)

        if scheme and scheme.get("name"):
            name = str(scheme["name"])
            scheme_id = str(scheme.get("id") or "")
            if (language or "en").lower()[:2] == "hi":
                return f"AI सहायक अभी उपलब्ध नहीं है। आपकी योजना सूची में {name} मिली। विवरण के लिए योजना पृष्ठ खोलें।", [name, "मेरी पात्रता जाँचें"]
            if (language or "en").lower()[:2] == "te":
                return f"AI సహాయకుడు ప్రస్తుతం అందుబాటులో లేరు. మీ పథకాల జాబితాలో {name} కనిపించింది. వివరాల కోసం పథకం పేజీని తెరవండి.", [name, "నా అర్హతను తనిఖీ చేయండి"]
            return (
                f"The AI assistant is temporarily unavailable. I found {name} in the scheme catalog. "
                + f"Open /api/v1/schemes/{scheme_id} for its details, or browse /api/v1/schemes/.",
                [name, "Check my eligibility"],
            )

        fallback_by_language = {
            "en": (
                ("The AI assistant is temporarily unavailable. Please try again shortly, "
                 + "or browse the scheme catalog at /api/v1/schemes/."),
                ["List available schemes", "Check my eligibility", "What documents do I need?"],
            ),
            "hi": (
                ("AI सहायक अभी उपलब्ध नहीं है। कृपया थोड़ी देर बाद फिर प्रयास करें, "
                 + "या योजनाएँ देखने के लिए योजना पृष्ठ खोलें।"),
                ["उपलब्ध योजनाएँ दिखाएँ", "मेरी पात्रता जाँचें", "कौन से दस्तावेज़ चाहिए?"],
            ),
            "te": (
                ("AI సహాయకుడు ప్రస్తుతం అందుబాటులో లేరు. దయచేసి కొద్దిసేపటి తర్వాత మళ్లీ ప్రయత్నించండి, "
                 + "లేదా పథకాలను చూడటానికి పథకాల పేజీని తెరవండి."),
                ["అందుబాటులో ఉన్న పథకాలు చూపించండి", "నా అర్హతను తనిఖీ చేయండి", "ఏ పత్రాలు అవసరం?"],
            ),
        }
        lang = (language or "en").lower()[:2]
        return fallback_by_language.get(lang, fallback_by_language["en"])

    async def query(
        self, user: dict[str, Any], payload: ChatQueryRequest, ai_service: AIServiceProtocol
    ) -> dict[str, Any]:
        user_id = user["id"]
        now = utcnow()

        context: dict[str, Any] | None = None
        if payload.scheme_id:
            scheme = await self.schemes.find_by_identifier(payload.scheme_id)
            if scheme is None:
                raise NotFoundError("Scheme not found", "scheme_not_found")
            context = {"scheme_id": scheme["id"], "scheme_name": scheme["name"]}

        if payload.session_id:
            session = await self._get_owned_session(user_id, payload.session_id)
        else:
            title = payload.message[:60] if payload.message else "New conversation"
            session = await self.sessions.create(
                {
                    "user_id": parse_uuid(user_id, "user_id"),
                    "title": title,
                    "language": payload.language or "en",
                    "scheme_id": parse_uuid(context["scheme_id"], "scheme_id") if context else None,
                    "document_id": None,
                    "created_at": now,
                    "updated_at": now,
                }
            )

        user_message = await self.messages.create(
            {
                "session_id": parse_uuid(session["id"], "session_id"),
                "user_id": parse_uuid(user_id, "user_id"),
                "role": "user",
                "content": payload.message,
                "language": payload.language,
                "provider": None,
                "citations": [],
                "created_at": now,
            }
        )

        recent = await self.messages.recent_by_session(session["id"], limit=10)
        history = [
            AIChatMessage(role=item["role"], content=item["content"])
            for item in recent
            if item["id"] != user_message["id"]
            and item.get("role") in {"user", "assistant"}
        ]

        fallback_used = False
        citations: list[dict[str, Any]] = []
        ai_started = time.perf_counter()
        try:
            ai_result = await ai_service.chat(
                AIChatRequest(
                    session_id=session["id"],
                    message=payload.message,
                    language=payload.language,
                    history=history,
                    context=context,
                )
            )
            reply = ai_result.reply
            provider = "ai"
            language = ai_result.language or payload.language
            suggestions = ai_result.suggestions or []
            citations = list(getattr(ai_result, "citations", None) or [])
            raw_provider = str(getattr(ai_result, "provider", None) or "unknown").lower()
            if raw_provider.startswith("rag:"):
                AI_SERVICE_LATENCY.labels(operation="chat").observe(
                    max(0.0, time.perf_counter() - ai_started)
                )
            if self.settings is not None:
                ai_provider = raw_provider.removeprefix("rag:").split(":", 1)[0]
                token_usage = getattr(ai_result, "token_usage", None) or {}
                try:
                    await AIUsageService(self.db, self.settings).record_usage(
                        provider=ai_provider,
                        model=str(getattr(ai_result, "model_used", None) or "unknown"),
                        category="chat",
                        endpoint="/api/v1/chat/query",
                        input_tokens=max(0, int(token_usage.get("input_tokens") or 0)),
                        output_tokens=max(0, int(token_usage.get("output_tokens") or 0)),
                        is_estimated=bool(token_usage.get("is_estimated", False)),
                        latency_ms=max(0, int((time.perf_counter() - ai_started) * 1000)),
                        success=True,
                    )
                except Exception as usage_exc:  # noqa: BLE001 - monitoring never blocks answers
                    logger.debug("AI usage metric recording skipped (%s)", type(usage_exc).__name__)
        except (AIServiceError, AIServiceTimeoutError) as exc:
            logger.warning("AI chat unavailable (%s); using fallback reply", exc.error_code)
            fallback_used = True
            reply, suggestions = await self._fallback_reply(
                payload.message, context, payload.language
            )
            provider = "fallback"
            language = payload.language
            if self.settings is not None:
                try:
                    await AIUsageService(self.db, self.settings).record_usage(
                        provider="unavailable",
                        model="unknown",
                        category="chat",
                        endpoint="/api/v1/chat/query",
                        input_tokens=0,
                        output_tokens=0,
                        is_estimated=False,
                        latency_ms=max(0, int((time.perf_counter() - ai_started) * 1000)),
                        success=False,
                        error_reason=exc.error_code,
                    )
                except Exception as usage_exc:  # noqa: BLE001 - monitoring never blocks answers
                    logger.debug("AI failure metric recording skipped (%s)", type(usage_exc).__name__)

        assistant_now = max(utcnow(), now + timedelta(microseconds=1))
        assistant_message = await self.messages.create(
            {
                "session_id": parse_uuid(session["id"], "session_id"),
                "user_id": parse_uuid(user_id, "user_id"),
                "role": "assistant",
                "content": reply,
                "language": language,
                "provider": provider,
                "citations": citations,
                "created_at": assistant_now,
            }
        )
        await self.sessions.update(
            session["id"],
            {
                "language": language,
                "message_count": int(session.get("message_count", 0)) + 2,
                "last_message": reply[:200],
                "updated_at": assistant_now,
            },
        )

        return ChatQueryResponse(
            session_id=session["id"],
            user_message_id=user_message["id"],
            assistant_message_id=assistant_message["id"],
            reply=reply,
            language=language,
            provider="fallback" if fallback_used else "ai",
            suggestions=suggestions,
            citations=citations,
            created_at=assistant_now,
        ).model_dump(mode="json")

    async def rename_session(self, user_id: str, session_id: str, title: str) -> dict[str, Any]:
        await self._get_owned_session(user_id, session_id)
        cleaned = (title or "").strip()[:120]
        if not cleaned:
            cleaned = "Untitled conversation"
        updated = await self.sessions.update(session_id, {"title": cleaned})
        return updated or {"id": session_id, "title": cleaned}

    async def delete_session(self, user_id: str, session_id: str) -> None:
        await self._get_owned_session(user_id, session_id)
        await self.messages.collection.delete_many(
            {"session_id": parse_uuid(session_id, "session_id")}
        )
        await self.sessions.collection.delete_one(
            {"id": parse_uuid(session_id, "session_id")}
        )

    async def history(
        self,
        user_id: str,
        *,
        session_id: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        skip = (page - 1) * page_size
        if session_id:
            await self._get_owned_session(user_id, session_id)
            messages, total = await self.messages.list_by_session(
                session_id, skip=skip, limit=page_size
            )
            page_data = build_page(messages, total, page, page_size)
            return {
                "session_id": session_id,
                "sessions": [],
                "messages": page_data["items"],
                "total": page_data["total"],
                "page": page_data["page"],
                "page_size": page_data["page_size"],
                "pages": page_data["pages"],
            }

        sessions, total = await self.sessions.list_by_user(
            user_id, skip=skip, limit=page_size
        )
        enriched_sessions: list[dict[str, Any]] = []
        for s in sessions:
            item = dict(s)
            if "last_message" not in item or "message_count" not in item:
                recent_msgs = await self.messages.recent_by_session(str(item["id"]), limit=20)
                item.setdefault("message_count", len(recent_msgs))
                item.setdefault(
                    "last_message",
                    recent_msgs[-1]["content"][:200] if recent_msgs else None,
                )
            item.setdefault("language", "en")
            enriched_sessions.append(item)
        page_data = build_page(enriched_sessions, total, page, page_size)
        return {
            "session_id": None,
            "sessions": page_data["items"],
            "messages": [],
            "total": page_data["total"],
            "page": page_data["page"],
            "page_size": page_data["page_size"],
            "pages": page_data["pages"],
        }
