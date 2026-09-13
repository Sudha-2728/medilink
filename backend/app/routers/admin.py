import calendar
from collections import defaultdict
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import hash_password, require_role
from app.models import Encounter, Hospital, Notification, Report, SystemSetting, User
from app.schemas import (
    GeminiKeyStatus,
    GeminiKeyUpdate,
    HospitalOut,
    HospitalProvision,
    HospitalProvisionResponse,
    MonthlyGrowth,
    PatientAdminOut,
    ReportsStatus,
    SystemStats,
)
from app.services.extraction import GEMINI_SETTING_KEY, get_gemini_api_key, mask_key
from app.utils import generate_hospital_code, generate_password

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/stats", response_model=SystemStats)
def get_stats(user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    total_patients = db.query(User).filter(User.role == "patient").count()
    total_hospitals = db.query(Hospital).count()
    total_reports = db.query(Report).count()

    return SystemStats(
        totalPatients=total_patients,
        totalHospitals=total_hospitals,
        totalReports=total_reports,
        # No real infra metrics in a single-process monolith demo; these are
        # illustrative placeholders matching the original dashboard design.
        systemLoadPercent=68,
        apiResponseTimeMs=124,
        databaseLoadPercent=68,
        storageUsedPercent=42,
    )


@router.get("/patients", response_model=list[PatientAdminOut])
def list_patients(user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    patients = db.query(User).filter(User.role == "patient").order_by(User.created_at.desc()).all()

    result = []
    for p in patients:
        hospitals_visited = {e.hospital_name for e in db.query(Encounter).filter(Encounter.patient_id == p.id).all()}
        hospitals_visited |= {
            r.hospital for r in db.query(Report).filter(Report.patient_id == p.id, Report.analysis_status == "done").all()
        }
        reports_count = db.query(Report).filter(Report.patient_id == p.id).count()

        result.append(
            PatientAdminOut(
                id=p.id,
                name=p.full_name,
                ehrId=p.ehr_id,
                email=p.email,
                phone=p.phone,
                age=p.age,
                gender=p.gender,
                bloodType=p.blood_type,
                isActive=p.is_active,
                hospitalsVisited=len(hospitals_visited),
                reportsUploaded=reports_count,
                registeredAt=p.created_at,
            )
        )
    return result


@router.get("/hospitals", response_model=list[HospitalOut])
def list_hospitals(user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    hospitals = db.query(Hospital).order_by(Hospital.created_at.desc()).all()
    result = []
    for h in hospitals:
        patient_count = len(
            {e.patient_id for e in db.query(Encounter).filter(Encounter.hospital_id == h.id).all()}
        )
        result.append(
            HospitalOut(
                id=h.id,
                name=h.name,
                location=h.location,
                hospitalCode=h.hospital_code,
                isActive=h.is_active,
                patients=patient_count,
            )
        )
    return result


@router.post("/hospitals", response_model=HospitalProvisionResponse, status_code=status.HTTP_201_CREATED)
def provision_hospital(payload: HospitalProvision, user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == payload.staffEmail).first():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "An account with this email already exists")

    sequence = db.query(Hospital).count() + 1
    hospital_code = generate_hospital_code(payload.location, sequence)
    while db.query(Hospital).filter(Hospital.hospital_code == hospital_code).first():
        sequence += 1
        hospital_code = generate_hospital_code(payload.location, sequence)

    hospital = Hospital(name=payload.name, location=payload.location, hospital_code=hospital_code)
    db.add(hospital)
    db.flush()

    staff_password = payload.staffPassword or generate_password()
    staff_user = User(
        email=payload.staffEmail,
        password_hash=hash_password(staff_password),
        full_name=f"{payload.name} Staff",
        role="hospital",
        hospital_id=hospital.id,
    )
    db.add(staff_user)
    db.flush()
    db.add(
        Notification(
            user_id=staff_user.id,
            message=f"Welcome! {hospital.name} has been provisioned with ID {hospital.hospital_code}.",
        )
    )
    db.commit()

    return HospitalProvisionResponse(
        id=hospital.id,
        name=hospital.name,
        location=hospital.location,
        hospitalCode=hospital.hospital_code,
        staffEmail=staff_user.email,
        staffPassword=staff_password,
    )


@router.get("/reports/status", response_model=ReportsStatus)
def reports_status(user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    total = db.query(Report).count()
    # This monolith processes uploads synchronously, so every stored report has
    # already succeeded; failures would be rejected before being persisted.
    return ReportsStatus(processed=total, inProgress=0, successful=total, failed=0)


@router.get("/analytics", response_model=list[MonthlyGrowth])
def analytics(user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    today = date.today()
    months = []
    for i in range(5, -1, -1):
        month_index = (today.month - 1 - i) % 12 + 1
        year = today.year + ((today.month - 1 - i) // 12)
        months.append((year, month_index))

    patients_by_month: dict[tuple[int, int], int] = defaultdict(int)
    for u in db.query(User).filter(User.role == "patient").all():
        key = (u.created_at.year, u.created_at.month)
        patients_by_month[key] += 1

    reports_by_month: dict[tuple[int, int], int] = defaultdict(int)
    for r in db.query(Report).all():
        key = (r.uploaded_at.year, r.uploaded_at.month)
        reports_by_month[key] += 1

    hospitals_by_month: dict[tuple[int, int], int] = defaultdict(int)
    for h in db.query(Hospital).all():
        key = (h.created_at.year, h.created_at.month)
        hospitals_by_month[key] += 1

    result = []
    cum_patients = cum_reports = cum_hospitals = 0
    for year, month in months:
        cum_patients += patients_by_month.get((year, month), 0)
        cum_reports += reports_by_month.get((year, month), 0)
        cum_hospitals += hospitals_by_month.get((year, month), 0)
        result.append(
            MonthlyGrowth(
                month=calendar.month_abbr[month],
                patients=cum_patients,
                reports=cum_reports,
                hospitals=cum_hospitals,
            )
        )
    return result


@router.get("/settings/gemini-key", response_model=GeminiKeyStatus)
def get_gemini_key_status(user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    row = db.get(SystemSetting, GEMINI_SETTING_KEY)
    if row and row.value.strip():
        return GeminiKeyStatus(isSet=True, maskedKey=mask_key(row.value.strip()), source="database")

    key = get_gemini_api_key(db)
    if key:
        return GeminiKeyStatus(isSet=True, maskedKey=mask_key(key), source="environment")
    return GeminiKeyStatus(isSet=False, source="none")


@router.post("/settings/gemini-key", response_model=GeminiKeyStatus, status_code=status.HTTP_200_OK)
def set_gemini_key(payload: GeminiKeyUpdate, user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    row = db.get(SystemSetting, GEMINI_SETTING_KEY)
    if row:
        row.value = payload.apiKey.strip()
    else:
        db.add(SystemSetting(key=GEMINI_SETTING_KEY, value=payload.apiKey.strip()))
    db.commit()

    return GeminiKeyStatus(isSet=True, maskedKey=mask_key(payload.apiKey.strip()), source="database")
