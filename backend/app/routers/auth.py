from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import create_access_token, hash_password, verify_password
from app.models import Hospital, User
from app.schemas import LoginRequest, PatientRegister, PatientRegisterResponse, TokenResponse, UserSummary
from app.utils import generate_ehr_id

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _user_summary(user: User) -> UserSummary:
    return UserSummary(
        id=user.id,
        name=user.full_name,
        email=user.email,
        role=user.role,
        ehrId=user.ehr_id,
        hospitalId=user.hospital_id,
        hospitalName=user.hospital.name if user.hospital else None,
    )


@router.post("/register", response_model=PatientRegisterResponse, status_code=status.HTTP_201_CREATED)
def register_patient(payload: PatientRegister, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "An account with this email already exists")

    ehr_id = generate_ehr_id()
    while db.query(User).filter(User.ehr_id == ehr_id).first():
        ehr_id = generate_ehr_id()

    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        full_name=payload.name,
        role="patient",
        ehr_id=ehr_id,
        age=payload.age,
        gender=payload.gender,
        phone=payload.phone,
        blood_type="Unknown",
    )
    db.add(user)
    db.commit()

    return PatientRegisterResponse(ehrId=ehr_id)


def _resolve_login_user(identifier: str, role: str, db: Session) -> User | None:
    """Email always works. A patient may also sign in with their EHR ID; a
    hospital staff member may also sign in with their hospital's code."""
    user = db.query(User).filter(User.email == identifier, User.role == role).first()
    if user:
        return user

    if role == "patient":
        return db.query(User).filter(User.ehr_id == identifier, User.role == "patient").first()

    if role == "hospital":
        hospital = db.query(Hospital).filter(Hospital.hospital_code == identifier).first()
        if hospital:
            return db.query(User).filter(User.hospital_id == hospital.id, User.role == "hospital").first()

    return None


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    identifier = payload.identifier.strip()
    user = _resolve_login_user(identifier, payload.role, db)
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")

    token = create_access_token(user)
    return TokenResponse(
        token=token,
        expiresIn=settings.access_token_expire_minutes * 60,
        user=_user_summary(user),
    )
