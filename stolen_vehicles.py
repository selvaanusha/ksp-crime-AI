import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.stolen_vehicle import StolenVehicle
from app.models.user import User, UserRole
from app.schemas.stolen_vehicle import StolenVehicleCreate, StolenVehicleOut
from app.dependencies import get_current_user, require_investigator_up
from app.utils.audit import log_action

router = APIRouter(prefix="/api/stolen-vehicles", tags=["Stolen Vehicles"])

STATE_WIDE_ROLES = {UserRole.ADMIN, UserRole.SUPERVISOR, UserRole.ANALYST}


@router.get("", response_model=List[StolenVehicleOut])
def list_stolen_vehicles(
    district: Optional[str] = None,
    status: Optional[str] = None,
    registration_number: Optional[str] = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = db.query(StolenVehicle)
    if user.role not in STATE_WIDE_ROLES:
        q = q.filter(StolenVehicle.district == user.district)
    if district:
        q = q.filter(StolenVehicle.district.ilike(f"%{district}%"))
    if status:
        q = q.filter(StolenVehicle.status == status)
    if registration_number:
        q = q.filter(StolenVehicle.registration_number.ilike(f"%{registration_number}%"))
    return q.order_by(StolenVehicle.reported_date.desc()).limit(100).all()


@router.post("", response_model=StolenVehicleOut, status_code=201)
def report_stolen_vehicle(
    payload: StolenVehicleCreate, db: Session = Depends(get_db), user: User = Depends(require_investigator_up)
):
    if db.query(StolenVehicle).filter(StolenVehicle.registration_number == payload.registration_number).first():
        raise HTTPException(400, "This vehicle is already reported")
    record = StolenVehicle(**payload.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    log_action(db, user.id, "CREATE_STOLEN_VEHICLE", "stolen_vehicles", record.registration_number)
    return record


@router.put("/{record_id}/status")
def update_status(
    record_id: uuid.UUID, status: str, db: Session = Depends(get_db), user: User = Depends(require_investigator_up)
):
    record = db.query(StolenVehicle).filter(StolenVehicle.id == record_id).first()
    if not record:
        raise HTTPException(404, "Record not found")
    record.status = status
    db.commit()
    log_action(db, user.id, "UPDATE_STOLEN_VEHICLE_STATUS", "stolen_vehicles", record.registration_number)
    return {"message": "Status updated", "status": status}
