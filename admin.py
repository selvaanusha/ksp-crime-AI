import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.audit_log import AuditLog
from app.models.crime_record import CrimeRecord
from app.models.fir import FIR
from app.schemas.user import UserOut
from app.dependencies import require_admin
from app.ai.rag_engine import get_rag_engine, DocChunk

router = APIRouter(prefix="/api/admin", tags=["Admin Dashboard"])


@router.get("/users", response_model=List[UserOut])
def list_users(db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    return db.query(User).order_by(User.created_at.desc()).all()


@router.put("/users/{user_id}/deactivate")
def deactivate_user(user_id: uuid.UUID, db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    user.is_active = False
    db.commit()
    return {"message": f"User {user.email} deactivated"}


@router.put("/users/{user_id}/activate")
def activate_user(user_id: uuid.UUID, db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    user.is_active = True
    db.commit()
    return {"message": f"User {user.email} activated"}


@router.get("/audit-logs")
def audit_logs(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).offset(skip).limit(limit).all()
    return [
        {
            "id": l.id, "user_id": l.user_id, "action": l.action, "resource": l.resource,
            "details": l.details, "ip_address": l.ip_address, "created_at": l.created_at,
        }
        for l in logs
    ]


@router.post("/reindex-vector-store")
def reindex_vector_store(db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    """Rebuilds the FAISS semantic index from all FIRs and crime records currently in Postgres."""
    docs: List[DocChunk] = []
    for fir in db.query(FIR).all():
        text = fir.original_text or (
            f"FIR {fir.fir_number} filed by {fir.complainant_name} at {fir.police_station}, "
            f"{fir.district}. Sections: {fir.sections_applied}. Status: {fir.status}. {fir.summary or ''}"
        )
        docs.append(DocChunk(doc_id=f"fir:{fir.id}", doc_type="fir", reference=fir.fir_number,
                              text=text[:4000], district=fir.district))
    for cr in db.query(CrimeRecord).all():
        text = f"{cr.crime_type} ({cr.sub_type or ''}) in {cr.district}, {cr.police_station}. {cr.description or ''}"
        docs.append(DocChunk(doc_id=f"crime:{cr.id}", doc_type="crime_record", reference=str(cr.id),
                              text=text[:4000], district=cr.district))
    get_rag_engine().rebuild(docs)
    return {"message": "Vector store rebuilt", "documents_indexed": len(docs)}
