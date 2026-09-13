import json
import os
import uuid
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import require_role
from app.models import Appointment, AuditLog, Consent, Hospital, Notification, Report, User
from app.schemas import (
    AppointmentOut,
    AskQuestionRequest,
    AuditLogOut,
    ConsentOut,
    ConsentUpdate,
    GraphBetweenEventOut,
    GraphOccurrenceOut,
    KnowledgeGraphOut,
    MedicationOut,
    MetricSeriesOut,
    PatientBriefOut,
    PatientGraphOut,
    PatientOverview,
    PatientProfile,
    RagAnswerOut,
    ReportAnalysis,
    ReportOut,
    TimelineEvent,
)
from app.services.consent import list_consents_for_patient
from app.services.directory import resolve_hospital_id
from app.services.extraction import analyze_report, get_gemini_api_key
from app.services.graph import build_patient_graph, find_events_between, find_first_occurrence, serialize_graph
from app.services.intelligence import build_patient_brief, serialize_patient_brief
from app.services.knowledge_graph import build_knowledge_graph, serialize_knowledge_graph
from app.services.rag import answer_patient_question, serialize_rag_answer
from app.services.timeline import build_timeline, collect_diagnoses_and_current_medications, raw_events
from app.services.trends import extract_trend_series, serialize_trend_series
from app.utils import parse_medications

router = APIRouter(prefix="/api/patients", tags=["patients"])

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
ALLOWED_CONTENT_TYPES = {"application/pdf", "image/png", "image/jpeg"}


def _report_out(report: Report, db: Session) -> ReportOut:
    analysis = None
    if report.analysis_status:
        verifier_name = None
        if report.analysis_verified_by_id:
            verifier = db.get(User, report.analysis_verified_by_id)
            verifier_name = verifier.hospital.name if verifier and verifier.hospital else (verifier.full_name if verifier else None)
        analysis = ReportAnalysis(
            status=report.analysis_status,
            diagnosis=report.analysis_diagnosis,
            medications=[MedicationOut(**m) for m in parse_medications(report.analysis_medications)],
            summary=report.analysis_summary,
            confidence=json.loads(report.analysis_confidence) if report.analysis_confidence else None,
            labValues=json.loads(report.analysis_lab_values) if report.analysis_lab_values else None,
            error=report.analysis_error,
            verifiedBy=verifier_name,
            verifiedAt=report.analysis_verified_at,
        )
    return ReportOut(
        id=report.id,
        name=report.original_filename,
        hospital=report.hospital,
        reportType=report.report_type,
        reportDate=report.report_date,
        uploadedAt=report.uploaded_at,
        analysis=analysis,
    )


@router.get("/profile", response_model=PatientProfile)
def get_profile(user: User = Depends(require_role("patient")), db: Session = Depends(get_db)):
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


@router.get("/overview", response_model=PatientOverview)
def get_overview(user: User = Depends(require_role("patient")), db: Session = Depends(get_db)):
    # "Hospital visits" counts every recorded medical event - both hospital
    # staff-entered encounters and events derived from the patient's own
    # analyzed reports (each report reflects a real visit to that hospital,
    # even though MediLink only learned about it via the uploaded document).
    hospital_visits = len(raw_events(user.id, db))
    reports_count = db.query(Report).filter(Report.patient_id == user.id).count()
    diagnoses, medications = collect_diagnoses_and_current_medications(user.id, db)

    return PatientOverview(
        totalReports=reports_count,
        hospitalVisits=hospital_visits,
        diagnoses=diagnoses,
        medications=[MedicationOut(**m) for m in medications],
    )


@router.get("/brief", response_model=PatientBriefOut)
def get_own_brief(user: User = Depends(require_role("patient")), db: Session = Depends(get_db)):
    return serialize_patient_brief(build_patient_brief(user.id, db))


@router.get("/trends", response_model=list[MetricSeriesOut])
def get_own_trends(user: User = Depends(require_role("patient")), db: Session = Depends(get_db)):
    return serialize_trend_series(extract_trend_series(user.id, db))


@router.get("/graph", response_model=PatientGraphOut)
def get_own_graph(user: User = Depends(require_role("patient")), db: Session = Depends(get_db)):
    return serialize_graph(build_patient_graph(user.id, db))


@router.get("/knowledge-graph", response_model=KnowledgeGraphOut)
def get_own_knowledge_graph(user: User = Depends(require_role("patient")), db: Session = Depends(get_db)):
    return serialize_knowledge_graph(build_knowledge_graph(user.id, db))


@router.get("/graph/first-occurrence", response_model=GraphOccurrenceOut)
def get_own_first_occurrence(term: str, user: User = Depends(require_role("patient")), db: Session = Depends(get_db)):
    graph = build_patient_graph(user.id, db)
    result = find_first_occurrence(graph, term)
    if result is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f'No diagnosis, medication, or allergy matching "{term}" was found in your records.')
    return GraphOccurrenceOut(**result)


@router.get("/graph/between", response_model=list[GraphBetweenEventOut])
def get_own_events_between(start: date, end: date, user: User = Depends(require_role("patient")), db: Session = Depends(get_db)):
    graph = build_patient_graph(user.id, db)
    return [GraphBetweenEventOut(**r) for r in find_events_between(graph, start, end)]


@router.post("/ask", response_model=RagAnswerOut)
def ask_about_own_records(
    payload: AskQuestionRequest,
    user: User = Depends(require_role("patient")),
    db: Session = Depends(get_db),
):
    api_key = get_gemini_api_key(db)
    if not api_key:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "AI question-answering isn't configured yet. Ask an admin to add a Gemini API key in Admin > Settings.",
        )
    return serialize_rag_answer(answer_patient_question(user.id, payload.question, db, api_key))


@router.get("/appointments", response_model=list[AppointmentOut])
def list_own_appointments(user: User = Depends(require_role("patient")), db: Session = Depends(get_db)):
    appointments = (
        db.query(Appointment)
        .filter(Appointment.patient_id == user.id)
        .order_by(Appointment.scheduled_date.desc(), Appointment.scheduled_time.desc())
        .all()
    )
    return [
        AppointmentOut(
            id=a.id,
            patientName=user.full_name,
            ehrId=user.ehr_id,
            hospitalName=a.hospital_name,
            doctorName=a.doctor_name,
            department=a.department,
            reason=a.reason,
            notes=a.notes,
            scheduledDate=a.scheduled_date,
            scheduledTime=a.scheduled_time,
            status=a.status,
            createdAt=a.created_at,
        )
        for a in appointments
    ]


@router.post("/appointments/{appointment_id}/cancel", response_model=AppointmentOut)
def cancel_own_appointment(appointment_id: int, user: User = Depends(require_role("patient")), db: Session = Depends(get_db)):
    appt = db.query(Appointment).filter(Appointment.id == appointment_id, Appointment.patient_id == user.id).first()
    if appt is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Appointment not found")
    if appt.status != "scheduled":
        raise HTTPException(status.HTTP_409_CONFLICT, f"Appointment is already {appt.status}.")

    appt.status = "cancelled"
    db.commit()
    db.refresh(appt)

    return AppointmentOut(
        id=appt.id,
        patientName=user.full_name,
        ehrId=user.ehr_id,
        hospitalName=appt.hospital_name,
        doctorName=appt.doctor_name,
        department=appt.department,
        reason=appt.reason,
        notes=appt.notes,
        scheduledDate=appt.scheduled_date,
        scheduledTime=appt.scheduled_time,
        status=appt.status,
        createdAt=appt.created_at,
    )


@router.get("/reports", response_model=list[ReportOut])
def list_reports(user: User = Depends(require_role("patient")), db: Session = Depends(get_db)):
    reports = (
        db.query(Report)
        .filter(Report.patient_id == user.id)
        .order_by(Report.uploaded_at.desc())
        .all()
    )
    return [_report_out(r, db) for r in reports]


@router.get("/timeline", response_model=list[TimelineEvent])
def get_timeline(user: User = Depends(require_role("patient")), db: Session = Depends(get_db)):
    return build_timeline(user.id, db, ascending=True)


@router.post("/reports/upload", response_model=ReportOut, status_code=status.HTTP_201_CREATED)
async def upload_report(
    file: UploadFile = File(...),
    reportType: str = Form(...),
    hospital: str = Form(...),
    reportDate: date = Form(...),
    user: User = Depends(require_role("patient")),
    db: Session = Depends(get_db),
):
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Only PDF, PNG or JPG files are supported")

    contents = await file.read()
    if len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "File too large. Max size is 10MB")

    patient_dir = os.path.join(settings.upload_dir, user.ehr_id)
    os.makedirs(patient_dir, exist_ok=True)
    ext = os.path.splitext(file.filename or "")[1]
    stored_filename = f"{uuid.uuid4().hex}{ext}"
    with open(os.path.join(patient_dir, stored_filename), "wb") as f:
        f.write(contents)

    report = Report(
        patient_id=user.id,
        hospital=hospital,
        hospital_id=resolve_hospital_id(hospital, db),
        report_type=reportType,
        report_date=reportDate,
        stored_filename=stored_filename,
        original_filename=file.filename or stored_filename,
        content_type=file.content_type,
        size_bytes=len(contents),
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    return _report_out(report, db)


@router.get("/reports/{report_id}/download")
def download_report(report_id: int, user: User = Depends(require_role("patient")), db: Session = Depends(get_db)):
    report = db.query(Report).filter(Report.id == report_id, Report.patient_id == user.id).first()
    if report is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found")
    path = os.path.join(settings.upload_dir, user.ehr_id, report.stored_filename)
    if not os.path.exists(path):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "File not found on disk")
    return FileResponse(path, media_type=report.content_type, filename=report.original_filename)


@router.post("/reports/{report_id}/analyze", response_model=ReportOut)
def analyze_report_endpoint(report_id: int, user: User = Depends(require_role("patient")), db: Session = Depends(get_db)):
    report = db.query(Report).filter(Report.id == report_id, Report.patient_id == user.id).first()
    if report is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found")

    api_key = get_gemini_api_key(db)
    if not api_key:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "AI extraction isn't configured yet. Ask an admin to add a Gemini API key in Admin > Settings.",
        )

    path = os.path.join(settings.upload_dir, user.ehr_id, report.stored_filename)
    if not os.path.exists(path):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "File not found on disk")
    with open(path, "rb") as f:
        file_bytes = f.read()

    result = analyze_report(file_bytes, report.content_type, api_key)

    if report.hospital_id is None:
        report.hospital_id = resolve_hospital_id(report.hospital, db)
    report.analysis_status = "failed" if result["error"] else "done"
    report.analysis_diagnosis = result["diagnosis"] or None
    report.analysis_medications = result["medications"] or None
    report.analysis_summary = result["summary"] or None
    report.analysis_confidence = json.dumps(result["confidence"]) if result.get("confidence") else None
    report.analysis_lab_values = json.dumps(result["lab_values"]) if result.get("lab_values") else None
    report.analysis_error = result["error"]
    report.analyzed_at = datetime.now(timezone.utc)
    # A fresh extraction invalidates any prior clinician verification - it was
    # a sign-off on the OLD diagnosis/medications, not whatever comes back
    # this time, so it must not carry forward silently.
    report.analysis_verified_by_id = None
    report.analysis_verified_at = None
    if report.analysis_status == "done":
        db.add(
            Notification(
                user_id=user.id,
                message=f"AI analysis is ready for {report.original_filename}: {report.analysis_diagnosis or 'no diagnosis found'}.",
            )
        )
        _notify_hospital_of_pending_verification(db, report, user)
    db.commit()
    db.refresh(report)

    return _report_out(report, db)


def _notify_hospital_of_pending_verification(db: Session, report: Report, patient: User) -> None:
    """Uses the hospital_id resolved and cached on the report at upload/analyze
    time (see resolve_hospital_id) - falls back to a fresh name match only for
    older rows uploaded before that column existed. If no hospital matches,
    the report simply has no one to notify; it still shows as unverified."""
    hospital_id = report.hospital_id or resolve_hospital_id(report.hospital, db)
    if hospital_id is None:
        return
    staff = db.query(User).filter(User.role == "hospital", User.hospital_id == hospital_id).all()
    for member in staff:
        db.add(
            Notification(
                user_id=member.id,
                message=(
                    f"New AI-analyzed report from {patient.full_name} ({patient.ehr_id}) needs "
                    f"clinician verification: {report.original_filename}."
                ),
            )
        )


@router.delete("/reports/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_report(report_id: int, user: User = Depends(require_role("patient")), db: Session = Depends(get_db)):
    report = db.query(Report).filter(Report.id == report_id, Report.patient_id == user.id).first()
    if report is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found")
    path = os.path.join(settings.upload_dir, user.ehr_id, report.stored_filename)
    if os.path.exists(path):
        os.remove(path)
    db.delete(report)
    db.commit()


@router.get("/consents", response_model=list[ConsentOut])
def get_consents(user: User = Depends(require_role("patient")), db: Session = Depends(get_db)):
    return [ConsentOut(**c) for c in list_consents_for_patient(user.id, db)]


@router.put("/consents/{hospital_id}", response_model=ConsentOut)
def set_consent(
    hospital_id: int,
    payload: ConsentUpdate,
    user: User = Depends(require_role("patient")),
    db: Session = Depends(get_db),
):
    hospital = db.get(Hospital, hospital_id)
    if hospital is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Hospital not found")

    consent = db.query(Consent).filter(Consent.patient_id == user.id, Consent.hospital_id == hospital_id).first()
    if consent is None:
        consent = Consent(patient_id=user.id, hospital_id=hospital_id)
        db.add(consent)

    consent.share_diagnoses = payload.shareDiagnoses
    consent.share_medications = payload.shareMedications
    consent.share_allergies = payload.shareAllergies
    consent.share_reports = payload.shareReports
    consent.share_full_history = payload.shareFullHistory
    consent.expires_at = payload.expiresAt
    db.commit()

    db.add(
        AuditLog(
            patient_id=user.id,
            actor_user_id=user.id,
            actor_label=user.full_name,
            action=f"Updated sharing settings for {hospital.name}",
        )
    )
    db.commit()

    return next(c for c in list_consents_for_patient(user.id, db) if c["hospitalId"] == hospital_id)


@router.delete("/consents/{hospital_id}", status_code=status.HTTP_204_NO_CONTENT)
def reset_consent(hospital_id: int, user: User = Depends(require_role("patient")), db: Session = Depends(get_db)):
    consent = db.query(Consent).filter(Consent.patient_id == user.id, Consent.hospital_id == hospital_id).first()
    if consent is None:
        return  # already at default - nothing to do

    hospital = db.get(Hospital, hospital_id)
    db.delete(consent)
    db.add(
        AuditLog(
            patient_id=user.id,
            actor_user_id=user.id,
            actor_label=user.full_name,
            action=f"Reset sharing settings for {hospital.name if hospital else 'a hospital'} to default (full access)",
        )
    )
    db.commit()


@router.get("/audit-log", response_model=list[AuditLogOut])
def get_audit_log(user: User = Depends(require_role("patient")), db: Session = Depends(get_db)):
    logs = (
        db.query(AuditLog)
        .filter(AuditLog.patient_id == user.id)
        .order_by(AuditLog.created_at.desc())
        .limit(100)
        .all()
    )
    return [AuditLogOut(id=l.id, actorLabel=l.actor_label, action=l.action, createdAt=l.created_at) for l in logs]
