"""
Conversation memory: persists chat turns to Postgres (ChatSession/ChatMessage)
and provides a windowed history for prompt construction so multi-turn
follow-ups like "who is investigating it?" resolve correctly.
"""
import uuid
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.chat import ChatSession, ChatMessage

MAX_HISTORY_TURNS = 8


def get_or_create_session(db: Session, user_id, session_id: Optional[uuid.UUID], language: str) -> ChatSession:
    if session_id:
        session = db.query(ChatSession).filter(ChatSession.id == session_id, ChatSession.user_id == user_id).first()
        if session:
            return session
    session = ChatSession(user_id=user_id, language=language)
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def append_message(db: Session, session_id, role: str, content: str, retrieved_context: str = None):
    msg = ChatMessage(session_id=session_id, role=role, content=content, retrieved_context=retrieved_context)
    db.add(msg)
    db.commit()


def get_recent_history(db: Session, session_id, limit: int = MAX_HISTORY_TURNS) -> List[dict]:
    msgs = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(limit)
        .all()
    )
    msgs.reverse()
    return [{"role": m.role, "content": m.content} for m in msgs]


def history_as_text(history: List[dict]) -> str:
    lines = []
    for turn in history:
        prefix = "User" if turn["role"] == "user" else "Assistant"
        lines.append(f"{prefix}: {turn['content']}")
    return "\n".join(lines)
