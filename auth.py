from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserLogin, UserOut, Token
from app.security import hash_password, verify_password, create_access_token, create_refresh_token, decode_token
from app.dependencies import get_current_user, require_admin
from app.utils.audit import log_action

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=UserOut, status_code=201)
def register(payload: UserCreate, db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    """Only an admin can create new officer accounts (no public self-signup for a police system)."""
    if db.query(User).filter((User.email == payload.email) | (User.badge_id == payload.badge_id)).first():
        raise HTTPException(400, "A user with this email or badge ID already exists.")
    user = User(
        badge_id=payload.badge_id,
        full_name=payload.full_name,
        email=payload.email,
        hashed_password=hash_password(payload.password),
        role=payload.role,
        district=payload.district,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    log_action(db, _admin.id, "CREATE_USER", "users", f"created {user.email}")
    return user


@router.post("/login", response_model=Token)
def login(payload: UserLogin, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        log_action(db, None, "LOGIN_FAILED", "auth", payload.email, request.client.host if request.client else "")
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Account is deactivated. Contact your administrator.")

    from datetime import datetime
    user.last_login = datetime.utcnow()
    db.commit()

    token_data = {"sub": str(user.id), "role": user.role.value}
    access = create_access_token(token_data)
    refresh = create_refresh_token(token_data)
    log_action(db, user.id, "LOGIN_SUCCESS", "auth", "", request.client.host if request.client else "")
    return Token(access_token=access, refresh_token=refresh, user=user)


@router.post("/refresh", response_model=Token)
def refresh_token(refresh_token: str, db: Session = Depends(get_db)):
    try:
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh":
            raise ValueError()
    except ValueError:
        raise HTTPException(401, "Invalid refresh token")

    user = db.query(User).filter(User.id == payload["sub"]).first()
    if not user or not user.is_active:
        raise HTTPException(401, "User no longer active")

    token_data = {"sub": str(user.id), "role": user.role.value}
    access = create_access_token(token_data)
    new_refresh = create_refresh_token(token_data)
    return Token(access_token=access, refresh_token=new_refresh, user=user)


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user
