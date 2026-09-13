from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import and_, func, or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_role
from app.models import Allergy, Appointment, Department, Doctor, Encounter, Notification, Report, User
from app.routers.patients import _report_out
from app.schemas import (
    AllergyCreate,
    AllergyOut,
    AppointmentCreate,
    AppointmentOut,
    AppointmentReschedule,
    AppointmentStatusUpdate,
    AskQuestionRequest,
    DepartmentCreate,
    DepartmentOut,
    DoctorCreate,
    DoctorOut,
    DoctorUpdate,
    GraphBetweenEventOut,
    GraphOccurrenceOut,
    HospitalStats,
    KnowledgeGraphOut,
    MetricSeriesOut,
    PatientBriefOut,
    PatientGraphOut,
    PatientLookupResult,
    RagAnswerOut,
    RecentVisit,
    ReportOut,
    TimelineEvent,
    VisitCreate,
)
from app.services.consent import log_access
from app.services.directory import resolve_doctor_id
from app.services.extraction import get_gemini_api_key
from app.services.graph import build_patient_graph, find_events_between, find_first_occurrence, serialize_graph
from app.services.intelligence import build_patient_brief, serialize_patient_brief
from app.services.knowledge_graph import build_knowledge_graph, serialize_knowledge_graph
from app.services.rag import answer_patient_question, serialize_rag_answer
from app.services.timeline import build_timeline
from app.services.trends import extract_trend_series, serialize_trend_series

router = APIRouter(prefix="/api/hospital", tags=["hospital"])


def _get_patient_or_404(ehr_id: str, db: Session) -> User:
    patient = db.query(User).filter(User.ehr_id == ehr_id, User.role == "patient").first()
    if patient is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Patient not found")
    return patient


@router.post("/departments", response_model=DepartmentOut, status_code=status.HTTP_201_CREATED)
def create_department(payload: DepartmentCreate, user: User = Depends(require_role("hospital")), db: Session = Depends(get_db)):
    existing = (
        db.query(Department)
        .filter(Department.hospital_id == user.hospital_id, Department.name == payload.name)
        .first()
    )
    if existing is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, f'A department named "{payload.name}" already exists.')

    dept = Department(hospital_id=user.hospital_id, name=payload.name)
    db.add(dept)
    db.commit()
    db.refresh(dept)
    return DepartmentOut(id=dept.id, name=dept.name, isActive=dept.is_active, doctorCount=0)


@router.get("/departments", response_model=list[DepartmentOut])
def list_departments(user: User = Depends(require_role("hospital")), db: Session = Depends(get_db)):
    departments = db.query(Department).filter(Department.hospital_id == user.hospital_id).order_by(Department.name).all()
    return [
        DepartmentOut(
            id=d.id,
            name=d.name,
            isActive=d.is_active,
            doctorCount=db.query(Doctor).filter(Doctor.department_id == d.id).count(),
        )
        for d in departments
    ]


def _doctor_appointment_filter(doctor: Doctor):
    """Matches on the cached doctor_id when set; falls back to a name match
    only for appointments booked before that column existed."""
    return or_(
        Appointment.doctor_id == doctor.id,
        and_(Appointment.doctor_id.is_(None), Appointment.doctor_name == doctor.full_name),
    )


def _doctor_out(doctor: Doctor, db: Session) -> DoctorOut:
    department = db.get(Department, doctor.department_id) if doctor.department_id else None
    today = date.today()
    today_count = (
        db.query(Appointment)
        .filter(
            Appointment.hospital_id == doctor.hospital_id,
            _doctor_appointment_filter(doctor),
            Appointment.scheduled_date == today,
            Appointment.status == "scheduled",
        )
        .count()
    )
    upcoming_count = (
        db.query(Appointment)
        .filter(
            Appointment.hospital_id == doctor.hospital_id,
            _doctor_appointment_filter(doctor),
            Appointment.scheduled_date >= today,
            Appointment.status == "scheduled",
        )
        .count()
    )
    return DoctorOut(
        id=doctor.id,
        fullName=doctor.full_name,
        specialization=doctor.specialization,
        departmentId=doctor.department_id,
        departmentName=department.name if department else None,
        isActive=doctor.is_active,
        appointmentsToday=today_count,
        appointmentsUpcoming=upcoming_count,
    )


@router.post("/doctors", response_model=DoctorOut, status_code=status.HTTP_201_CREATED)
def create_doctor(payload: DoctorCreate, user: User = Depends(require_role("hospital")), db: Session = Depends(get_db)):
    if payload.departmentId is not None:
        dept = db.query(Department).filter(Department.id == payload.departmentId, Department.hospital_id == user.hospital_id).first()
        if dept is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Department not found")

    doctor = Doctor(
        hospital_id=user.hospital_id,
        department_id=payload.departmentId,
        full_name=payload.fullName,
        specialization=payload.specialization,
    )
    db.add(doctor)
    db.commit()
    db.refresh(doctor)
    return _doctor_out(doctor, db)


@router.get("/doctors", response_model=list[DoctorOut])
def list_doctors(user: User = Depends(require_role("hospital")), db: Session = Depends(get_db)):
    doctors = db.query(Doctor).filter(Doctor.hospital_id == user.hospital_id).order_by(Doctor.full_name).all()
    return [_doctor_out(d, db) for d in doctors]


@router.patch("/doctors/{doctor_id}", response_model=DoctorOut)
def update_doctor(
    doctor_id: int, payload: DoctorUpdate, user: User = Depends(require_role("hospital")), db: Session = Depends(get_db)
):
    doctor = db.query(Doctor).filter(Doctor.id == doctor_id, Doctor.hospital_id == user.hospital_id).first()
    if doctor is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Doctor not found")

    if payload.departmentId is not None:
        dept = db.query(Department).filter(Department.id == payload.departmentId, Department.hospital_id == user.hospital_id).first()
        if dept is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Department not found")

    if payload.fullName is not None:
        doctor.full_name = payload.fullName
    if payload.specialization is not None:
        doctor.specialization = payload.specialization
    if payload.departmentId is not None:
        doctor.department_id = payload.departmentId
    if payload.isActive is not None:
        doctor.is_active = payload.isActive

    db.commit()
    db.refresh(doctor)
    return _doctor_out(doctor, db)


@router.delete("/doctors/{doctor_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_doctor(doctor_id: int, user: User = Depends(require_role("hospital")), db: Session = Depends(get_db)):
    doctor = db.query(Doctor).filter(Doctor.id == doctor_id, Doctor.hospital_id == user.hospital_id).first()
    if doctor is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Doctor not found")

    # Appointments keep their doctor_name text either way - only the link
    # back to this management record is cleared, same as an appointment
    # booked before a Doctor row existed for that name.
    db.query(Appointment).filter(Appointment.doctor_id == doctor.id).update({"doctor_id": None})
    db.delete(doctor)
    db.commit()


@router.delete("/departments/{department_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_department(department_id: int, user: User = Depends(require_role("hospital")), db: Session = Depends(get_db)):
    department = db.query(Department).filter(Department.id == department_id, Department.hospital_id == user.hospital_id).first()
    if department is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Department not found")

    db.query(Doctor).filter(Doctor.department_id == department.id).update({"department_id": None})
    db.delete(department)
    db.commit()


@router.get("/stats", response_model=HospitalStats)
def get_stats(user: User = Depends(require_role("hospital")), db: Session = Depends(get_db)):
    encounters = db.query(Encounter).filter(Encounter.hospital_id == user.hospital_id).all()
    patients_registered = len({e.patient_id for e in encounters})
    reports_analyzed = (
        db.query(Report)
        .filter(
            or_(
                Report.hospital_id == user.hospital_id,
                and_(Report.hospital_id.is_(None), func.lower(Report.hospital) == user.hospital.name.strip().lower()),
            )
        )
        .count()
        if user.hospital
        else 0
    )
    cutoff = date.today() - timedelta(days=30)
    active_visits = len([e for e in encounters if e.visit_date >= cutoff])

    return HospitalStats(
        patientsRegistered=patients_registered,
        reportsAnalyzed=reports_analyzed,
        activeVisits=active_visits,
    )


@router.get("/patients/{ehr_id}", response_model=PatientLookupResult)
def lookup_patient(ehr_id: str, user: User = Depends(require_role("hospital")), db: Session = Depends(get_db)):
    patient = _get_patient_or_404(ehr_id, db)

    history = build_timeline(patient.id, db, ascending=False, requesting_hospital_id=user.hospital_id)

    # A report can carry medications/notes without a diagnosis, so it may not
    # produce its own timeline card (build_timeline only keeps diagnosis-bearing
    # entries) - re-derive which reports this hospital may see the same way
    # raw_events/consent would, rather than assuming "in the timeline" == "visible."
    from app.services.timeline import raw_events

    allowed_events = raw_events(patient.id, db, user.hospital_id)
    visible_report_ids = {int(e.id.removeprefix("report-")) for e in allowed_events if e.source == "report"}
    reports = (
        db.query(Report)
        .filter(Report.patient_id == patient.id, Report.id.in_(visible_report_ids))
        .order_by(Report.uploaded_at.desc())
        .all()
        if visible_report_ids
        else []
    )

    log_access(db, patient.id, user, "Viewed patient record")

    return PatientLookupResult(
        name=patient.full_name,
        ehrId=patient.ehr_id,
        age=patient.age,
        bloodType=patient.blood_type,
        medicalHistory=history,
        reports=[_report_out(r, db) for r in reports],
    )


@router.post("/visits", response_model=TimelineEvent, status_code=status.HTTP_201_CREATED)
def create_visit(payload: VisitCreate, user: User = Depends(require_role("hospital")), db: Session = Depends(get_db)):
    patient = db.query(User).filter(User.ehr_id == payload.ehrId, User.role == "patient").first()
    if patient is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Patient not found")

    encounter = Encounter(
        patient_id=patient.id,
        hospital_id=user.hospital_id,
        hospital_name=user.hospital.name,
        created_by_id=user.id,
        doctor_name=payload.doctorName,
        department=payload.department,
        diagnosis=payload.diagnosis,
        clinical_notes=payload.clinicalNotes,
        medications=payload.medications,
        visit_date=payload.visitDate or date.today(),
    )
    db.add(encounter)
    db.add(
        Notification(
            user_id=patient.id,
            message=f"{user.hospital.name} recorded a new visit: {payload.diagnosis}",
        )
    )
    db.commit()
    db.refresh(encounter)
    log_access(db, patient.id, user, f"Recorded a new visit: {payload.diagnosis}")

    return TimelineEvent(
        id=f"visit-{encounter.id}",
        year=encounter.visit_date.year,
        hospital=encounter.hospital_name,
        doctorName=encounter.doctor_name,
        department=encounter.department,
        diagnosis=encounter.diagnosis,
        details=encounter.clinical_notes,
        visitDate=encounter.visit_date,
        recordedAt=encounter.created_at,
        source="hospital",
    )


@router.get("/visits/recent", response_model=list[RecentVisit])
def recent_visits(user: User = Depends(require_role("hospital")), db: Session = Depends(get_db)):
    encounters = (
        db.query(Encounter)
        .filter(Encounter.hospital_id == user.hospital_id)
        .order_by(Encounter.visit_date.desc())
        .limit(20)
        .all()
    )
    cutoff = date.today() - timedelta(days=30)
    results = []
    for e in encounters:
        patient = db.get(User, e.patient_id)
        if patient is None:
            continue
        results.append(
            RecentVisit(
                patientName=patient.full_name,
                ehrId=patient.ehr_id,
                lastVisit=e.visit_date,
                status="Active" if e.visit_date >= cutoff else "Discharged",
            )
        )
    return results


@router.get("/patients/{ehr_id}/brief", response_model=PatientBriefOut)
def get_patient_brief(ehr_id: str, user: User = Depends(require_role("hospital")), db: Session = Depends(get_db)):
    patient = _get_patient_or_404(ehr_id, db)
    log_access(db, patient.id, user, "Viewed Patient Intelligence Brief")
    return serialize_patient_brief(build_patient_brief(patient.id, db, requesting_hospital_id=user.hospital_id))


@router.post("/reports/{report_id}/verify", response_model=ReportOut)
def verify_report(report_id: int, user: User = Depends(require_role("hospital")), db: Session = Depends(get_db)):
    report = db.query(Report).filter(Report.id == report_id).first()
    if report is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found")
    if report.analysis_status != "done":
        raise HTTPException(status.HTTP_409_CONFLICT, "This report has no completed AI analysis to verify.")

    is_own_report = (
        report.hospital_id == user.hospital_id
        if report.hospital_id is not None
        else (user.hospital is not None and report.hospital.strip().lower() == user.hospital.name.strip().lower())
    )
    if not is_own_report:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You can only verify reports issued by your own hospital.")

    report.analysis_verified_by_id = user.id
    report.analysis_verified_at = datetime.now(timezone.utc)
    db.add(
        Notification(
            user_id=report.patient_id,
            message=f"{user.hospital.name} verified the AI analysis for {report.original_filename}.",
        )
    )
    db.commit()
    db.refresh(report)
    log_access(db, report.patient_id, user, f"Verified AI analysis for {report.original_filename}")

    return _report_out(report, db)


@router.post("/patients/{ehr_id}/allergies", response_model=AllergyOut, status_code=status.HTTP_201_CREATED)
def add_allergy(
    ehr_id: str,
    payload: AllergyCreate,
    user: User = Depends(require_role("hospital")),
    db: Session = Depends(get_db),
):
    patient = _get_patient_or_404(ehr_id, db)

    allergy = Allergy(
        patient_id=patient.id,
        allergen=payload.allergen,
        hospital_id=user.hospital_id,
        hospital_name=user.hospital.name,
        recorded_by_id=user.id,
        notes=payload.notes,
    )
    db.add(allergy)
    db.add(
        Notification(
            user_id=patient.id,
            message=f"{user.hospital.name} recorded a new allergy: {payload.allergen}",
        )
    )
    db.commit()
    db.refresh(allergy)
    log_access(db, patient.id, user, f"Recorded a new allergy: {payload.allergen}")

    return AllergyOut(allergen=allergy.allergen, hospital=allergy.hospital_name, recordedAt=allergy.recorded_at)


@router.post("/patients/{ehr_id}/ask", response_model=RagAnswerOut)
def ask_about_patient(
    ehr_id: str,
    payload: AskQuestionRequest,
    user: User = Depends(require_role("hospital")),
    db: Session = Depends(get_db),
):
    patient = _get_patient_or_404(ehr_id, db)

    api_key = get_gemini_api_key(db)
    if not api_key:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "AI question-answering isn't configured yet. Ask an admin to add a Gemini API key in Admin > Settings.",
        )

    log_access(db, patient.id, user, f'Asked: "{payload.question}"')
    return serialize_rag_answer(answer_patient_question(patient.id, payload.question, db, api_key, requesting_hospital_id=user.hospital_id))


@router.get("/patients/{ehr_id}/trends", response_model=list[MetricSeriesOut])
def get_patient_trends(ehr_id: str, user: User = Depends(require_role("hospital")), db: Session = Depends(get_db)):
    patient = _get_patient_or_404(ehr_id, db)
    return serialize_trend_series(extract_trend_series(patient.id, db, requesting_hospital_id=user.hospital_id))


@router.get("/patients/{ehr_id}/graph", response_model=PatientGraphOut)
def get_patient_graph(ehr_id: str, user: User = Depends(require_role("hospital")), db: Session = Depends(get_db)):
    patient = _get_patient_or_404(ehr_id, db)
    return serialize_graph(build_patient_graph(patient.id, db, requesting_hospital_id=user.hospital_id))


@router.get("/patients/{ehr_id}/knowledge-graph", response_model=KnowledgeGraphOut)
def get_patient_knowledge_graph(ehr_id: str, user: User = Depends(require_role("hospital")), db: Session = Depends(get_db)):
    patient = _get_patient_or_404(ehr_id, db)
    log_access(db, patient.id, user, "Viewed Health Knowledge Graph")
    return serialize_knowledge_graph(build_knowledge_graph(patient.id, db, requesting_hospital_id=user.hospital_id))


@router.get("/patients/{ehr_id}/graph/first-occurrence", response_model=GraphOccurrenceOut)
def get_first_occurrence(
    ehr_id: str, term: str, user: User = Depends(require_role("hospital")), db: Session = Depends(get_db)
):
    patient = _get_patient_or_404(ehr_id, db)
    graph = build_patient_graph(patient.id, db, requesting_hospital_id=user.hospital_id)
    result = find_first_occurrence(graph, term)
    if result is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f'No diagnosis, medication, or allergy matching "{term}" was found in this patient\'s records.')
    return GraphOccurrenceOut(**result)


@router.get("/patients/{ehr_id}/graph/between", response_model=list[GraphBetweenEventOut])
def get_events_between(
    ehr_id: str, start: date, end: date, user: User = Depends(require_role("hospital")), db: Session = Depends(get_db)
):
    patient = _get_patient_or_404(ehr_id, db)
    graph = build_patient_graph(patient.id, db, requesting_hospital_id=user.hospital_id)
    return [GraphBetweenEventOut(**r) for r in find_events_between(graph, start, end)]


def _appointment_out(appt: Appointment, patient: User) -> AppointmentOut:
    return AppointmentOut(
        id=appt.id,
        patientName=patient.full_name,
        ehrId=patient.ehr_id,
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


@router.post("/appointments", response_model=AppointmentOut, status_code=status.HTTP_201_CREATED)
def create_appointment(
    payload: AppointmentCreate, user: User = Depends(require_role("hospital")), db: Session = Depends(get_db)
):
    patient = _get_patient_or_404(payload.ehrId, db)

    double_booked = (
        db.query(Appointment)
        .filter(
            Appointment.hospital_id == user.hospital_id,
            Appointment.doctor_name == payload.doctorName,
            Appointment.scheduled_date == payload.scheduledDate,
            Appointment.scheduled_time == payload.scheduledTime,
            Appointment.status == "scheduled",
        )
        .first()
    )
    if double_booked is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"{payload.doctorName} already has an appointment at {payload.scheduledTime.strftime('%H:%M')} on {payload.scheduledDate.isoformat()}.",
        )

    appt = Appointment(
        patient_id=patient.id,
        hospital_id=user.hospital_id,
        hospital_name=user.hospital.name,
        created_by_id=user.id,
        doctor_name=payload.doctorName,
        doctor_id=resolve_doctor_id(payload.doctorName, user.hospital_id, db),
        department=payload.department,
        reason=payload.reason,
        scheduled_date=payload.scheduledDate,
        scheduled_time=payload.scheduledTime,
    )
    db.add(appt)
    db.add(
        Notification(
            user_id=patient.id,
            message=(
                f"{user.hospital.name} booked an appointment with {payload.doctorName} "
                f"on {payload.scheduledDate.isoformat()} at {payload.scheduledTime.strftime('%H:%M')}."
            ),
        )
    )
    db.commit()
    db.refresh(appt)
    return _appointment_out(appt, patient)


@router.get("/appointments", response_model=list[AppointmentOut])
def list_hospital_appointments(
    appt_date: date | None = None, user: User = Depends(require_role("hospital")), db: Session = Depends(get_db)
):
    query = db.query(Appointment).filter(Appointment.hospital_id == user.hospital_id)
    if appt_date is not None:
        query = query.filter(Appointment.scheduled_date == appt_date)
    else:
        query = query.filter(Appointment.scheduled_date >= date.today())
    appointments = query.order_by(Appointment.scheduled_date, Appointment.scheduled_time).all()

    results = []
    for appt in appointments:
        patient = db.get(User, appt.patient_id)
        if patient is None:
            continue
        results.append(_appointment_out(appt, patient))
    return results


def _get_hospital_appointment_or_404(appointment_id: int, hospital_id: int, db: Session) -> Appointment:
    appt = (
        db.query(Appointment)
        .filter(Appointment.id == appointment_id, Appointment.hospital_id == hospital_id)
        .first()
    )
    if appt is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Appointment not found")
    return appt


@router.patch("/appointments/{appointment_id}/status", response_model=AppointmentOut)
def update_appointment_status(
    appointment_id: int,
    payload: AppointmentStatusUpdate,
    user: User = Depends(require_role("hospital")),
    db: Session = Depends(get_db),
):
    appt = _get_hospital_appointment_or_404(appointment_id, user.hospital_id, db)
    if appt.status != "scheduled":
        raise HTTPException(status.HTTP_409_CONFLICT, f"Appointment is already {appt.status}.")

    appt.status = payload.status
    if payload.notes:
        appt.notes = payload.notes
    db.commit()
    db.refresh(appt)

    patient = db.get(User, appt.patient_id)
    return _appointment_out(appt, patient)


@router.patch("/appointments/{appointment_id}/reschedule", response_model=AppointmentOut)
def reschedule_appointment(
    appointment_id: int,
    payload: AppointmentReschedule,
    user: User = Depends(require_role("hospital")),
    db: Session = Depends(get_db),
):
    appt = _get_hospital_appointment_or_404(appointment_id, user.hospital_id, db)
    if appt.status != "scheduled":
        raise HTTPException(status.HTTP_409_CONFLICT, f"Cannot reschedule an appointment that is already {appt.status}.")

    appt.scheduled_date = payload.scheduledDate
    appt.scheduled_time = payload.scheduledTime
    db.commit()
    db.refresh(appt)

    patient = db.get(User, appt.patient_id)
    db.add(
        Notification(
            user_id=patient.id,
            message=(
                f"{user.hospital.name} rescheduled your appointment with {appt.doctor_name} to "
                f"{payload.scheduledDate.isoformat()} at {payload.scheduledTime.strftime('%H:%M')}."
            ),
        )
    )
    db.commit()
    return _appointment_out(appt, patient)
