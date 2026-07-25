import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class MissingPersonCreate(BaseModel):
    case_number: str
    full_name: str
    age: Optional[int] = None
    gender: Optional[str] = None
    last_seen_location: Optional[str] = None
    district: str
    description: Optional[str] = None


class MissingPersonOut(MissingPersonCreate):
    id: uuid.UUID
    status: str
    date_reported_missing: datetime

    class Config:
        from_attributes = True
