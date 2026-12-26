"""Chatbot service.

Uses the AI module chat endpoint through ``AIServiceProtocol``.  When the AI
service is unavailable or times out, the service falls back to a deterministic
catalogue-based reply so citizens still receive useful guidance; the response
``provider`` field is ``"ai"`` or ``"fallback"`` accordingly.
"""

from __future__ import annotations

import logging
import re
from datetime import timedelta
from typing import Any

from app.core.exceptions import AIServiceError, AIServiceTimeoutError, NotFoundError
from app.repositories.chat import ChatMessageRepository, ChatSessionRepository
from app.repositories.schemes import SchemeRepository
from app.schemas.ai import AIChatMessage, AIChatRequest
from app.schemas.chat import ChatQueryRequest, ChatQueryResponse
from app.services.ai_client import AIServiceProtocol
from app.utils.pagination import build_page
from app.utils.time import utcnow
from app.utils.validators import parse_uuid

logger = logging.getLogger(__name__)

_STOPWORDS = {
    "about", "after", "again", "also", "apply", "available", "benefit", "benefits",
    "could", "document", "documents", "eligible", "eligibility", "have", "help",
    "information", "need", "please", "scheme", "schemes", "should", "tell", "that",
    "their", "there", "these", "this", "what", "when", "where", "which", "with",
    "would", "your", "government", "india", "know", "want", "give", "list",
}


class ChatService:
    def __init__(self, db: Any) -> None:
        self.sessions = ChatSessionRepository(db)
        self.messages = ChatMessageRepository(db)
        self.schemes = SchemeRepository(db)

    async def _get_owned_session(self, user_id: str, session_id: str) -> dict[str, Any]:
        session = await self.sessions.find_by_id(session_id)
        if session is None or session.get("user_id") != str(user_id):
            raise NotFoundError("Chat session not found", "chat_session_not_found")
        return session

    async def _fallback_reply(
        self, message: str, context: dict[str, Any] | None
    ) -> tuple[str, list[str]]:
        tokens = [
            token.lower()
            for token in re.findall(r"[A-Za-z]{4,}", message)
            if token.lower() not in _STOPWORDS
        ]
        schemes, _ = await self.schemes.list(active_only=True, skip=0, limit=100)

        matched: list[dict[str, Any]] = []
        context_scheme_id = context.get("scheme_id") if context else None
        for scheme in schemes:
            if context_scheme_id and scheme["id"] == context_scheme_id:
                matched.append(scheme)
                continue
            haystack = " ".join(
                [
                    scheme.get("name") or "",
                    scheme.get("description") or "",
                    scheme.get("category") or "",
                    " ".join(scheme.get("tags") or []),
                ]
            ).lower()
            if any(token in haystack for token in tokens):
                matched.append(scheme)

        if matched:
            top = matched[:3]
            lines = ["Here are relevant schemes from the catalogue:"]
            for scheme in top:
                lines.append(f"- {scheme['name']}: {scheme['description'][:180]}")
            lines.append(
                "You can check your eligibility with POST /api/v1/eligibility/assess "
                "and generate a document checklist with POST /api/v1/checklists/generate."
            )
            return "\n".join(lines), [
                "Check my eligibility",
                "What documents do I need?",
                "How do I apply?",
            ]

        reply = (
            "The AI assistant is temporarily unavailable, so I am sharing general guidance. "
            "You can browse schemes with GET /api/v1/schemes/, check your eligibility with "
            "POST /api/v1/eligibility/assess, upload documents with "
            "POST /api/v1/documents/upload, and generate a document checklist with "
            "POST /api/v1/checklists/generate. Please try your question again in a moment."
        )
        return reply, [
            "List available schemes",
            "Check my eligibility",
            "What documents do I need?",
        ]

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
        except (AIServiceError, AIServiceTimeoutError) as exc:
            logger.warning("AI chat unavailable (%s); using fallback reply", exc.error_code)
            fallback_used = True
            reply, suggestions = await self._fallback_reply(payload.message, context)
            provider = "fallback"
            language = payload.language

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
