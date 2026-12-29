"""Chatbot endpoints."""

from __future__ import annotations

from app.core.deps import AIServiceDep, CurrentUser, DbDep, SettingsDep
from app.schemas.chat import ChatHistoryResponse, ChatQueryRequest, ChatQueryResponse
from app.schemas.common import MessageResponse, RequestModel
from app.services.chat_service import ChatService
from fastapi import APIRouter, Query
from pydantic import Field

router = APIRouter(prefix="/chat", tags=["Chat"])


class ChatSessionRenameRequest(RequestModel):
    title: str = Field(min_length=1, max_length=120)


@router.post("/query", response_model=ChatQueryResponse, summary="Ask the scheme assistant a question")
async def chat_query(
    payload: ChatQueryRequest,
    current_user: CurrentUser,
    db: DbDep,
    ai_service: AIServiceDep,
    settings: SettingsDep,
) -> dict:
    return await ChatService(db, settings).query(current_user, payload, ai_service)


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


@router.patch(
    "/sessions/{session_id}",
    summary="Rename an owned chat session",
)
async def rename_chat_session(
    session_id: str,
    payload: ChatSessionRenameRequest,
    current_user: CurrentUser,
    db: DbDep,
) -> dict:
    return await ChatService(db).rename_session(current_user["id"], session_id, payload.title)


@router.delete(
    "/sessions/{session_id}",
    response_model=MessageResponse,
    summary="Delete an owned chat session and its messages",
)
async def delete_chat_session(
    session_id: str,
    current_user: CurrentUser,
    db: DbDep,
) -> dict:
    await ChatService(db).delete_session(current_user["id"], session_id)
    return {"message": "Chat session deleted successfully"}
