import uuid
from typing import Optional, List
from pydantic import BaseModel


class ChatQueryRequest(BaseModel):
    session_id: Optional[uuid.UUID] = None
    message: str
    language: Optional[str] = "en"


class SourceItem(BaseModel):
    type: str
    reference: str
    snippet: str


class ChatQueryResponse(BaseModel):
    session_id: uuid.UUID
    answer: str
    answer_type: str
    sources: List[SourceItem] = []
    sql_used: Optional[str] = None
