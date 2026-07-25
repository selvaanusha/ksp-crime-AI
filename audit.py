"""Helper to write immutable audit-log entries."""
from sqlalchemy.orm import Session
from app.models.audit_log import AuditLog


def log_action(db: Session, user_id, action: str, resource: str = "", details: str = "", ip: str = ""):
    entry = AuditLog(
        user_id=user_id,
        action=action,
        resource=resource,
        details=details,
        ip_address=ip,
    )
    db.add(entry)
    db.commit()
