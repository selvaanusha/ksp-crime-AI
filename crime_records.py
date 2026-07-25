import uuid
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.crime_record import CrimeRecord
from app.models.user import User, UserRole
from app.schemas.crime_record import CrimeRecordCreate, CrimeRecordOut, CrimeRecordUpdate
from app.dependencies import get_current_user, require_investigator_up
from app.utils.audit import log_action

router = APIRouter(prefix="/api/crime-records", tags=["Crime Records"])

STATE_WIDE_ROLES = {UserRole.ADMIN, UserRole.SUPERVISOR, UserRole.ANALYST}


def _scope_query(query, user: User):
    if user.role not in STATE_WIDE_ROLES:
        query = query.filter(CrimeRecord.district == user.district)
    return query


@router.get("", response_model=List[CrimeRecordOut])
def list_crime_records(
    district: Optional[str] = None,
    crime_type: Optional[str] = None,
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = _scope_query(db.query(CrimeRecord), user)
    if district:
        q = q.filter(CrimeRecord.district.ilike(f"%{district}%"))
    if crime_type:
        q = q.filter(CrimeRecord.crime_type.ilike(f"%{crime_type}%"))
    if status:
        q = q.filter(CrimeRecord.status == status)
    return q.order_by(CrimeRecord.date_reported.desc()).offset(skip).limit(limit).all()


@router.get("/{record_id}", response_model=CrimeRecordOut)
def get_crime_record(record_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    record = db.query(CrimeRecord).filter(CrimeRecord.id == record_id).first()
    if not record:
        raise HTTPException(404, "Crime record not found")
    if user.role not in STATE_WIDE_ROLES and record.district != user.district:
        raise HTTPException(403, "You are not authorized to view records outside your district")
    return record


@router.post("", response_model=CrimeRecordOut, status_code=201)
def create_crime_record(
    payload: CrimeRecordCreate, db: Session = Depends(get_db), user: User = Depends(require_investigator_up)
):
    record = CrimeRecord(**payload.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    log_action(db, user.id, "CREATE_CRIME_RECORD", "crime_records", str(record.id))
    return record


@router.put("/{record_id}", response_model=CrimeRecordOut)
def update_crime_record(
    record_id: uuid.UUID,
    payload: CrimeRecordUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_investigator_up),
):
    record = db.query(CrimeRecord).filter(CrimeRecord.id == record_id).first()
    if not record:
        raise HTTPException(404, "Crime record not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(record, field, value)
    db.commit()
    db.refresh(record)
    log_action(db, user.id, "UPDATE_CRIME_RECORD", "crime_records", str(record.id))
    return record


@router.delete("/{record_id}", status_code=204)
def delete_crime_record(
    record_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    if user.role != UserRole.ADMIN:
        raise HTTPException(403, "Only administrators may delete crime records")
    record = db.query(CrimeRecord).filter(CrimeRecord.id == record_id).first()
    if not record:
        raise HTTPException(404, "Crime record not found")
    db.delete(record)
    db.commit()
    log_action(db, user.id, "DELETE_CRIME_RECORD", "crime_records", str(record_id))
