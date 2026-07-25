from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.crime_record import CrimeRecord
from app.models.fir import FIR
from app.models.missing_person import MissingPerson
from app.models.stolen_vehicle import StolenVehicle
from app.models.user import User, UserRole
from app.dependencies import get_current_user

router = APIRouter(prefix="/api/analytics", tags=["Crime Analytics"])

STATE_WIDE_ROLES = {UserRole.ADMIN, UserRole.SUPERVISOR, UserRole.ANALYST}


def _scoped(query, model, user: User):
    if user.role not in STATE_WIDE_ROLES:
        query = query.filter(model.district == user.district)
    return query


@router.get("/summary")
def summary(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    crime_q = _scoped(db.query(CrimeRecord), CrimeRecord, user)
    fir_q = _scoped(db.query(FIR), FIR, user)
    missing_q = _scoped(db.query(MissingPerson), MissingPerson, user)
    vehicle_q = _scoped(db.query(StolenVehicle), StolenVehicle, user)

    return {
        "total_crime_records": crime_q.count(),
        "total_firs": fir_q.count(),
        "open_investigations": fir_q.filter(FIR.status.in_(["Registered", "Investigation"])).count(),
        "missing_persons_active": missing_q.filter(MissingPerson.status == "Missing").count(),
        "stolen_vehicles_pending": vehicle_q.filter(StolenVehicle.status == "Stolen").count(),
    }


@router.get("/crime-type-distribution")
def crime_type_distribution(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = _scoped(db.query(CrimeRecord.crime_type, func.count(CrimeRecord.id)), CrimeRecord, user)
    rows = q.group_by(CrimeRecord.crime_type).all()
    return [{"crime_type": r[0], "count": r[1]} for r in rows]


@router.get("/monthly-trends")
def monthly_trends(year: Optional[int] = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = _scoped(
        db.query(
            func.to_char(CrimeRecord.date_reported, "YYYY-MM").label("month"),
            func.count(CrimeRecord.id),
        ),
        CrimeRecord,
        user,
    )
    if year:
        q = q.filter(func.extract("year", CrimeRecord.date_reported) == year)
    rows = q.group_by("month").order_by("month").all()
    return [{"month": r[0], "count": r[1]} for r in rows]


@router.get("/district-comparison")
def district_comparison(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(CrimeRecord.district, func.count(CrimeRecord.id))
    if user.role not in STATE_WIDE_ROLES:
        q = q.filter(CrimeRecord.district == user.district)
    rows = q.group_by(CrimeRecord.district).order_by(func.count(CrimeRecord.id).desc()).all()
    return [{"district": r[0], "count": r[1]} for r in rows]


@router.get("/hotspots")
def crime_hotspots(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Returns lat/lng + intensity for a map heat-layer (placeholder-friendly)."""
    q = _scoped(db.query(CrimeRecord), CrimeRecord, user).filter(
        CrimeRecord.latitude.isnot(None), CrimeRecord.longitude.isnot(None)
    )
    return [
        {
            "latitude": r.latitude,
            "longitude": r.longitude,
            "crime_type": r.crime_type,
            "district": r.district,
            "severity": r.severity,
        }
        for r in q.limit(500).all()
    ]


@router.get("/investigation-status")
def investigation_status(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = _scoped(db.query(FIR.status, func.count(FIR.id)), FIR, user)
    rows = q.group_by(FIR.status).all()
    return [{"status": r[0], "count": r[1]} for r in rows]
