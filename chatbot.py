import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.chat import ChatSession, ChatMessage
from app.schemas.chat import ChatQueryRequest, ChatQueryResponse, SourceItem
from app.dependencies import get_current_user
from app.ai.orchestrator import handle_chat_turn

router = APIRouter(prefix="/api/chat", tags=["AI Chatbot"])


@router.post("/query", response_model=ChatQueryResponse)
def chat_query(payload: ChatQueryRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not payload.message or not payload.message.strip():
        raise HTTPException(400, "Message cannot be empty")

    session_id, answer, answer_type, sources, sql_used = handle_chat_turn(
        db=db, user=user, session_id=payload.session_id, message=payload.message.strip(),
        language=payload.language or "en",
    )
    return ChatQueryResponse(
        session_id=session_id,
        answer=answer,
        answer_type=answer_type,
        sources=[SourceItem(**s) for s in sources],
        sql_used=sql_used,
    )


@router.get("/sessions")
def list_sessions(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    sessions = (
        db.query(ChatSession)
        .filter(ChatSession.user_id == user.id)
        .order_by(ChatSession.created_at.desc())
        .limit(50)
        .all()
    )
    return [{"id": s.id, "title": s.title, "language": s.language, "created_at": s.created_at} for s in sessions]


@router.get("/sessions/{session_id}/messages")
def session_messages(session_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    session = db.query(ChatSession).filter(ChatSession.id == session_id, ChatSession.user_id == user.id).first()
    if not session:
        raise HTTPException(404, "Session not found")
    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    return [{"role": m.role, "content": m.content, "created_at": m.created_at} for m in messages]
