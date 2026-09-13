from datetime import date, time

from fastapi import HTTPException

from app.models import User
from app.routers.hospital import create_appointment
from app.routers.patients import cancel_own_appointment, list_own_appointments
from app.schemas import AppointmentCreate


def make_staff(db, hospital):
    staff = User(email="staff@a.com", password_hash="x", full_name="Staff A", role="hospital", hospital_id=hospital.id)
    db.add(staff)
    db.commit()
    db.refresh(staff)
    db.refresh(staff.hospital)  # populate relationship for .hospital.name access
    return staff


def test_create_appointment_succeeds(db, hospital_a, patient):
    staff = make_staff(db, hospital_a)
    payload = AppointmentCreate(
        ehrId=patient.ehr_id, doctorName="Dr. X", department="Cardiology",
        scheduledDate=date(2026, 10, 1), scheduledTime=time(10, 0),
    )
    appt = create_appointment(payload, user=staff, db=db)
    assert appt.status == "scheduled"
    assert appt.doctorName == "Dr. X"


def test_double_booking_same_doctor_slot_rejected(db, hospital_a, patient):
    staff = make_staff(db, hospital_a)
    payload = AppointmentCreate(
        ehrId=patient.ehr_id, doctorName="Dr. X", department="Cardiology",
        scheduledDate=date(2026, 10, 1), scheduledTime=time(10, 0),
    )
    create_appointment(payload, user=staff, db=db)
    try:
        create_appointment(payload, user=staff, db=db)
        assert False, "expected a conflict"
    except HTTPException as e:
        assert e.status_code == 409


def test_different_time_same_doctor_is_allowed(db, hospital_a, patient):
    staff = make_staff(db, hospital_a)
    create_appointment(
        AppointmentCreate(ehrId=patient.ehr_id, doctorName="Dr. X", department="Cardiology",
                          scheduledDate=date(2026, 10, 1), scheduledTime=time(10, 0)),
        user=staff, db=db,
    )
    appt2 = create_appointment(
        AppointmentCreate(ehrId=patient.ehr_id, doctorName="Dr. X", department="Cardiology",
                          scheduledDate=date(2026, 10, 1), scheduledTime=time(11, 0)),
        user=staff, db=db,
    )
    assert appt2.status == "scheduled"


def test_patient_can_cancel_own_scheduled_appointment(db, hospital_a, patient):
    staff = make_staff(db, hospital_a)
    appt = create_appointment(
        AppointmentCreate(ehrId=patient.ehr_id, doctorName="Dr. X", department="Cardiology",
                          scheduledDate=date(2026, 10, 1), scheduledTime=time(10, 0)),
        user=staff, db=db,
    )
    cancelled = cancel_own_appointment(appt.id, user=patient, db=db)
    assert cancelled.status == "cancelled"

    remaining = list_own_appointments(user=patient, db=db)
    assert remaining[0].status == "cancelled"


def test_cannot_cancel_already_cancelled_appointment(db, hospital_a, patient):
    staff = make_staff(db, hospital_a)
    appt = create_appointment(
        AppointmentCreate(ehrId=patient.ehr_id, doctorName="Dr. X", department="Cardiology",
                          scheduledDate=date(2026, 10, 1), scheduledTime=time(10, 0)),
        user=staff, db=db,
    )
    cancel_own_appointment(appt.id, user=patient, db=db)
    try:
        cancel_own_appointment(appt.id, user=patient, db=db)
        assert False, "expected a conflict"
    except HTTPException as e:
        assert e.status_code == 409
