"""Chatbot endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Query

from app.core.deps import AIServiceDep, CurrentUser, DbDep
from app.schemas.chat import ChatHistoryResponse, ChatQueryRequest, ChatQueryResponse
from app.services.chat_service import ChatService

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("/query", response_model=ChatQueryResponse, summary="Ask the scheme assistant a question")
async def chat_query(
    payload: ChatQueryRequest,
    current_user: CurrentUser,
    db: DbDep,
    ai_service: AIServiceDep,
) -> dict:
    return await ChatService(db).query(current_user, payload, ai_service)


@router.get("/history", response_model=ChatHistoryResponse, summary="Get chat sessions or messages")
async def chat_history(
    current_user: CurrentUser,
    db: DbDep,
    session_id: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> dict:
    return await ChatService(db).history(
        current_user["id"],
        session_id=session_id,
        page=page,
        page_size=page_size,
    )
