import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class FIRCreate(BaseModel):
    fir_number: str
    complainant_name: str
    complainant_contact: Optional[str] = None
    sections_applied: Optional[str] = None
    police_station: str
    district: str
    crime_record_id: Optional[uuid.UUID] = None


class FIRUpdate(BaseModel):
    status: Optional[str] = None
    investigating_officer_id: Optional[uuid.UUID] = None
    summary: Optional[str] = None


class FIROut(BaseModel):
    id: uuid.UUID
    fir_number: str
    complainant_name: str
    sections_applied: Optional[str]
    police_station: str
    district: str
    filed_date: datetime
    status: str
    summary: Optional[str]
    investigating_officer_id: Optional[uuid.UUID]

    class Config:
        from_attributes = True
