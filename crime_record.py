import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class CrimeRecordBase(BaseModel):
    crime_type: str
    sub_type: Optional[str] = None
    district: str
    police_station: str
    location_desc: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    date_occurred: Optional[datetime] = None
    status: Optional[str] = "Under Investigation"
    severity: Optional[str] = None
    description: Optional[str] = None
    victim_count: Optional[int] = 1
    property_loss_value: Optional[float] = None


class CrimeRecordCreate(CrimeRecordBase):
    pass


class CrimeRecordUpdate(BaseModel):
    status: Optional[str] = None
    severity: Optional[str] = None
    description: Optional[str] = None


class CrimeRecordOut(CrimeRecordBase):
    id: uuid.UUID
    date_reported: datetime
    created_at: datetime

    class Config:
        from_attributes = True
