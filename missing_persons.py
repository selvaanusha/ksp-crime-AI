import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.missing_person import MissingPerson
from app.models.user import User, UserRole
from app.schemas.missing_person import MissingPersonCreate, MissingPersonOut
from app.dependencies import get_current_user, require_investigator_up
from app.utils.audit import log_action

router = APIRouter(prefix="/api/missing-persons", tags=["Missing Persons"])

STATE_WIDE_ROLES = {UserRole.ADMIN, UserRole.SUPERVISOR, UserRole.ANALYST}


@router.get("", response_model=List[MissingPersonOut])
def list_missing_persons(
    district: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = db.query(MissingPerson)
    if user.role not in STATE_WIDE_ROLES and user.role != UserRole.PUBLIC_LIAISON:
        q = q.filter(MissingPerson.district == user.district)
    if district:
        q = q.filter(MissingPerson.district.ilike(f"%{district}%"))
    if status:
        q = q.filter(MissingPerson.status == status)
    return q.order_by(MissingPerson.date_reported_missing.desc()).limit(100).all()


@router.post("", response_model=MissingPersonOut, status_code=201)
def report_missing_person(
    payload: MissingPersonCreate, db: Session = Depends(get_db), user: User = Depends(require_investigator_up)
):
    record = MissingPerson(**payload.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    log_action(db, user.id, "CREATE_MISSING_PERSON", "missing_persons", record.case_number)
    return record


@router.put("/{record_id}/status")
def update_status(
    record_id: uuid.UUID, status: str, db: Session = Depends(get_db), user: User = Depends(require_investigator_up)
):
    record = db.query(MissingPerson).filter(MissingPerson.id == record_id).first()
    if not record:
        raise HTTPException(404, "Record not found")
    record.status = status
    db.commit()
    log_action(db, user.id, "UPDATE_MISSING_PERSON_STATUS", "missing_persons", record.case_number)
    return {"message": "Status updated", "status": status}
