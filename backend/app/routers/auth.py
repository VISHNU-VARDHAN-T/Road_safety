from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.security import create_access_token, get_current_user, verify_password
from app.database import get_db
from app.models.domain import PoliceOfficer, User
from app.schemas.api import LoginRequest, TokenResponse, UserProfile
from app.services.audit import record_audit_log

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _to_profile(user: User) -> UserProfile:
    checkpoint_id = None
    checkpoint_name = None
    if user.police_officer:
        checkpoint_id = user.police_officer.checkpoint_id
        if user.police_officer.checkpoint:
            checkpoint_name = user.police_officer.checkpoint.name
    return UserProfile(
        id=user.id,
        username=user.username,
        full_name=user.full_name,
        role=user.role,
        ambulance_id=user.ambulance_id,
        police_officer_id=user.police_officer_id,
        checkpoint_id=checkpoint_id,
        checkpoint_name=checkpoint_name,
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = (
        db.query(User)
        .options(joinedload(User.police_officer).joinedload(PoliceOfficer.checkpoint))
        .filter(User.username == payload.username.strip())
        .first()
    )
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    token = create_access_token(
        {
            "sub": user.username,
            "role": user.role,
            "user_id": user.id,
            "ambulance_id": user.ambulance_id,
            "police_officer_id": user.police_officer_id,
        }
    )
    record_audit_log(
        db,
        actor=user,
        action="USER_LOGIN",
        entity_type="user",
        entity_id=str(user.id),
        details={"username": user.username, "role": user.role},
    )
    db.commit()
    return TokenResponse(access_token=token, user=_to_profile(user))


@router.get("/me", response_model=UserProfile)
def me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user = (
        db.query(User)
        .options(joinedload(User.police_officer).joinedload(PoliceOfficer.checkpoint))
        .filter(User.id == current_user.id)
        .first()
    )
    return _to_profile(user or current_user)
