from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, hash_password, verify_password
from app.models import User
from app.schemas import ChangePasswordRequest, PatientProfile, PatientProfileUpdate
from app.services.timeline import build_timeline

router = APIRouter(prefix="/api/account", tags=["account"])


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    payload: ChangePasswordRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.currentPassword, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is incorrect")
    user.password_hash = hash_password(payload.newPassword)
    db.commit()


@router.patch("/profile", response_model=PatientProfile)
def update_profile(
    payload: PatientProfileUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.role != "patient":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only patient accounts have an editable profile here")

    if payload.phone is not None:
        user.phone = payload.phone
    if payload.bloodType is not None:
        user.blood_type = payload.bloodType
    db.commit()
    db.refresh(user)

    timeline = build_timeline(user.id, db, ascending=False)
    return PatientProfile(
        name=user.full_name,
        ehrId=user.ehr_id,
        age=user.age,
        gender=user.gender,
        phone=user.phone,
        bloodType=user.blood_type,
        lastVisit=timeline[0].visitDate.isoformat() if timeline else None,
    )
