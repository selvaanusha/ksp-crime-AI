"""
Lightweight in-app notification feed. For a production deployment this would
be backed by its own table + WebSocket/push channel; here it derives
"notifications" from recent, relevant events (new FIRs in the officer's
district, status changes) so the module is functional out of the box.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.fir import FIR
from app.models.missing_person import MissingPerson
from app.models.user import User, UserRole
from app.dependencies import get_current_user

router = APIRouter(prefix="/api/notifications", tags=["Notifications"])

STATE_WIDE_ROLES = {UserRole.ADMIN, UserRole.SUPERVISOR, UserRole.ANALYST}


@router.get("")
def get_notifications(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    notifications = []

    fir_q = db.query(FIR).order_by(FIR.filed_date.desc()).limit(10)
    if user.role not in STATE_WIDE_ROLES:
        fir_q = fir_q.filter(FIR.district == user.district)
    for fir in fir_q:
        notifications.append({
            "type": "new_fir",
            "message": f"New FIR {fir.fir_number} registered at {fir.police_station}",
            "timestamp": fir.filed_date,
        })

    mp_q = db.query(MissingPerson).filter(MissingPerson.status == "Missing").order_by(
        MissingPerson.date_reported_missing.desc()
    ).limit(5)
    if user.role not in STATE_WIDE_ROLES:
        mp_q = mp_q.filter(MissingPerson.district == user.district)
    for mp in mp_q:
        notifications.append({
            "type": "missing_person",
            "message": f"Missing person case {mp.case_number}: {mp.full_name}",
            "timestamp": mp.date_reported_missing,
        })

    notifications.sort(key=lambda n: n["timestamp"], reverse=True)
    return notifications[:15]
