import csv
import io

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.crime_record import CrimeRecord
from app.models.user import User, UserRole
from app.dependencies import get_current_user, require_investigator_up
from app.utils.audit import log_action

router = APIRouter(prefix="/api/reports", tags=["Reports"])

STATE_WIDE_ROLES = {UserRole.ADMIN, UserRole.SUPERVISOR, UserRole.ANALYST}


@router.get("/crime-records/export")
def export_crime_records_csv(db: Session = Depends(get_db), user: User = Depends(require_investigator_up)):
    q = db.query(CrimeRecord)
    if user.role not in STATE_WIDE_ROLES:
        q = q.filter(CrimeRecord.district == user.district)

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["ID", "Crime Type", "District", "Police Station", "Status", "Date Reported", "Severity"])
    for r in q.limit(5000).all():
        writer.writerow([r.id, r.crime_type, r.district, r.police_station, r.status, r.date_reported, r.severity])
    buffer.seek(0)

    log_action(db, user.id, "EXPORT_REPORT", "crime_records", "CSV export")
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=crime_records_report.csv"},
    )
