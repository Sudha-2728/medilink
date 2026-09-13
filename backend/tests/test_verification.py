from datetime import date

from fastapi import HTTPException

from app.models import Notification, Report, User
from app.routers.hospital import verify_report
from app.routers.patients import _notify_hospital_of_pending_verification
from app.services.timeline import raw_events


def make_staff(db, hospital, email="staff@a.com"):
    staff = User(email=email, password_hash="x", full_name="Staff", role="hospital", hospital_id=hospital.id)
    db.add(staff)
    db.commit()
    db.refresh(staff)
    db.refresh(staff.hospital)
    return staff


def make_analyzed_report(db, patient, hospital_name):
    report = Report(
        patient_id=patient.id, hospital=hospital_name, report_type="Lab Report",
        report_date=date(2026, 1, 1), stored_filename="x.pdf", original_filename="Report.pdf",
        content_type="application/pdf", size_bytes=10,
        analysis_status="done", analysis_diagnosis="Test Diagnosis",
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def test_notifies_only_matching_hospitals_staff(db, hospital_a, hospital_b, patient):
    staff_a = make_staff(db, hospital_a, "staff@a.com")
    make_staff(db, hospital_b, "staff@b.com")
    report = make_analyzed_report(db, patient, hospital_a.name)

    _notify_hospital_of_pending_verification(db, report, patient)
    db.commit()

    notif = db.query(Notification).filter(Notification.user_id == staff_a.id).first()
    assert notif is not None
    assert "needs" in notif.message and "clinician verification" in notif.message

    staff_b = db.query(User).filter(User.email == "staff@b.com").first()
    assert db.query(Notification).filter(Notification.user_id == staff_b.id).first() is None


def test_no_matching_hospital_notifies_nobody(db, patient):
    report = make_analyzed_report(db, patient, "Some Clinic With No Account")
    _notify_hospital_of_pending_verification(db, report, patient)
    db.commit()
    assert db.query(Notification).count() == 0


def test_own_hospital_can_verify(db, hospital_a, patient):
    staff = make_staff(db, hospital_a)
    report = make_analyzed_report(db, patient, hospital_a.name)

    result = verify_report(report.id, user=staff, db=db)
    assert result.analysis.verifiedBy == hospital_a.name
    assert result.analysis.verifiedAt is not None


def test_other_hospital_cannot_verify(db, hospital_a, hospital_b, patient):
    make_staff(db, hospital_a, "staff@a.com")
    staff_b = make_staff(db, hospital_b, "staff@b.com")
    report = make_analyzed_report(db, patient, hospital_a.name)

    try:
        verify_report(report.id, user=staff_b, db=db)
        assert False, "expected a 403"
    except HTTPException as e:
        assert e.status_code == 403


def test_timeline_reflects_verification_state(db, hospital_a, patient):
    staff = make_staff(db, hospital_a)
    report = make_analyzed_report(db, patient, hospital_a.name)

    events = raw_events(patient.id, db)
    assert events[0].verified is False

    verify_report(report.id, user=staff, db=db)

    events = raw_events(patient.id, db)
    assert events[0].verified is True
