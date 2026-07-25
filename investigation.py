import uuid
from datetime import datetime

from sqlalchemy import Column, String, DateTime, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base


class InvestigationUpdate(Base):
    """Timeline of investigation activity logged against an FIR."""
    __tablename__ = "investigation_updates"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    fir_id = Column(UUID(as_uuid=True), ForeignKey("firs.id"), nullable=False)
    officer_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    update_text = Column(Text, nullable=False)
    status_change_to = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
