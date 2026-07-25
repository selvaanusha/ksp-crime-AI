import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class StolenVehicleCreate(BaseModel):
    fir_number: Optional[str] = None
    registration_number: str
    vehicle_type: str
    make_model: Optional[str] = None
    color: Optional[str] = None
    district: str
    stolen_date: Optional[datetime] = None
    remarks: Optional[str] = None


class StolenVehicleOut(StolenVehicleCreate):
    id: uuid.UUID
    status: str
    reported_date: datetime

    class Config:
        from_attributes = True
