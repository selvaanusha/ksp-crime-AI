"""
Reusable FastAPI dependencies: current-user resolution and
role-based-access-control (RBAC) guards.
"""
from typing import Iterable

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User, UserRole
from app.security import decode_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise credentials_exception
        user_id = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except ValueError:
        raise credentials_exception

    user = db.query(User).filter(User.id == user_id).first()
    if user is None or not user.is_active:
        raise credentials_exception
    return user


def require_roles(allowed: Iterable[UserRole]):
    """Dependency factory: raises 403 if current user's role isn't in `allowed`."""
    allowed_set = set(allowed)

    def guard(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_set:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user.role.value}' is not authorized for this operation.",
            )
        return user

    return guard


# Convenience pre-built guards
require_admin = require_roles([UserRole.ADMIN])
require_admin_or_supervisor = require_roles([UserRole.ADMIN, UserRole.SUPERVISOR])
require_investigator_up = require_roles(
    [UserRole.ADMIN, UserRole.SUPERVISOR, UserRole.INVESTIGATOR]
)
require_any_authenticated = require_roles(list(UserRole))
