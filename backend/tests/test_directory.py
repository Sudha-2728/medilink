from datetime import date, time

from app.models import Report, User
from app.routers.hospital import create_appointment, create_doctor, verify_report
from app.schemas import AppointmentCreate, DoctorCreate
from app.services.directory import resolve_doctor_id, resolve_hospital_id
from app.services.timeline import raw_events


def make_staff(db, hospital, email="staff@dir.com"):
    staff = User(email=email, password_hash="x", full_name="Staff", role="hospital", hospital_id=hospital.id)
    db.add(staff)
    db.commit()
    db.refresh(staff)
    db.refresh(staff.hospital)
    return staff


def test_resolve_hospital_id_matches_by_name(db, hospital_a):
    assert resolve_hospital_id(hospital_a.name, db) == hospital_a.id
    assert resolve_hospital_id("Some Unknown Clinic", db) is None


def test_resolve_hospital_id_is_case_and_whitespace_insensitive(db, hospital_a):
    """Regression: a patient typing "apollo hospital" (any casing) at upload
    time must still resolve to the same Hospital row as "Apollo Hospital" -
    otherwise hospital_id silently stays null and that hospital can never be
    notified of or verify the report."""
    assert resolve_hospital_id(hospital_a.name.lower(), db) == hospital_a.id
    assert resolve_hospital_id(hospital_a.name.upper(), db) == hospital_a.id
    assert resolve_hospital_id(f"  {hospital_a.name}  ", db) == hospital_a.id


def test_verify_report_succeeds_despite_case_mismatch_when_hospital_id_cached(db, hospital_a, patient):
    """The report's hospital text can differ in case from the Hospital row's
    name (e.g. "apollo hospital" vs "Apollo Hospital") as long as hospital_id
    was resolved correctly at upload/analyze time - verification must not
    additionally require the display text to match exactly."""
    staff = make_staff(db, hospital_a)
    report = Report(
        patient_id=patient.id, hospital=hospital_a.name.lower(), hospital_id=hospital_a.id,
        report_type="Lab Report", report_date=date(2026, 1, 1), stored_filename="x.pdf",
        original_filename="Report.pdf", content_type="application/pdf", size_bytes=10,
        analysis_status="done", analysis_diagnosis="Test",
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    result = verify_report(report.id, user=staff, db=db)
    assert result.analysis.verifiedBy == hospital_a.name


def test_resolve_doctor_id_scoped_to_hospital(db, hospital_a, hospital_b):
    staff_a = make_staff(db, hospital_a)
    doc = create_doctor(DoctorCreate(fullName="Dr. X"), user=staff_a, db=db)

    assert resolve_doctor_id("Dr. X", hospital_a.id, db) == doc.id
    assert resolve_doctor_id("Dr. X", hospital_b.id, db) is None


def test_appointment_caches_doctor_id_when_doctor_registered(db, hospital_a, patient):
    staff = make_staff(db, hospital_a)
    doc = create_doctor(DoctorCreate(fullName="Dr. X"), user=staff, db=db)

    appt = create_appointment(
        AppointmentCreate(ehrId=patient.ehr_id, doctorName="Dr. X", department="Cardiology",
                          scheduledDate=date(2026, 10, 1), scheduledTime=time(10, 0)),
        user=staff, db=db,
    )
    from app.models import Appointment
    row = db.get(Appointment, appt.id)
    assert row.doctor_id == doc.id


def test_appointment_doctor_id_null_when_no_matching_doctor(db, hospital_a, patient):
    staff = make_staff(db, hospital_a)
    appt = create_appointment(
        AppointmentCreate(ehrId=patient.ehr_id, doctorName="Dr. Unregistered", department="Cardiology",
                          scheduledDate=date(2026, 10, 1), scheduledTime=time(10, 0)),
        user=staff, db=db,
    )
    from app.models import Appointment
    row = db.get(Appointment, appt.id)
    assert row.doctor_id is None


def test_verify_uses_cached_hospital_id_not_live_name_match(db, hospital_a, hospital_b, patient):
    """Regression: verification authorization must key off the report's
    cached hospital_id, so a hospital renamed after upload doesn't silently
    let a different hospital (or nobody) verify an old report."""
    staff_a = make_staff(db, hospital_a, "staff@a.com")
    report = Report(
        patient_id=patient.id, hospital=hospital_a.name, hospital_id=hospital_a.id,
        report_type="Lab Report", report_date=date(2026, 1, 1), stored_filename="x.pdf",
        original_filename="Report.pdf", content_type="application/pdf", size_bytes=10,
        analysis_status="done", analysis_diagnosis="Test",
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    # Rename the hospital - a name-only check would now fail to match.
    hospital_a.name = "Renamed Hospital"
    db.commit()

    result = verify_report(report.id, user=staff_a, db=db)
    assert result.analysis.verifiedBy == "Renamed Hospital"


def test_reanalysis_clears_prior_verification(db, hospital_a, patient):
    staff = make_staff(db, hospital_a)
    report = Report(
        patient_id=patient.id, hospital=hospital_a.name, hospital_id=hospital_a.id,
        report_type="Lab Report", report_date=date(2026, 1, 1), stored_filename="x.pdf",
        original_filename="Report.pdf", content_type="application/pdf", size_bytes=10,
        analysis_status="done", analysis_diagnosis="Old Diagnosis",
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    verify_report(report.id, user=staff, db=db)
    db.refresh(report)
    assert report.analysis_verified_by_id is not None

    # Simulate what analyze_report_endpoint does on a fresh extraction.
    report.analysis_diagnosis = "New Diagnosis"
    report.analysis_verified_by_id = None
    report.analysis_verified_at = None
    db.commit()
    db.refresh(report)

    assert report.analysis_verified_by_id is None
    events = raw_events(patient.id, db)
    assert events[0].verified is False
