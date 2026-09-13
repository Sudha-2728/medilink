from datetime import date, time

from fastapi import HTTPException

from app.models import Appointment, Doctor, User
from app.routers.hospital import (
    create_appointment,
    create_department,
    create_doctor,
    delete_department,
    delete_doctor,
    list_departments,
    list_doctors,
    update_doctor,
)
from app.schemas import AppointmentCreate, DepartmentCreate, DoctorCreate, DoctorUpdate


def make_staff(db, hospital):
    staff = User(email="staff@dept.com", password_hash="x", full_name="Staff", role="hospital", hospital_id=hospital.id)
    db.add(staff)
    db.commit()
    db.refresh(staff)
    db.refresh(staff.hospital)
    return staff


def test_create_department(db, hospital_a):
    staff = make_staff(db, hospital_a)
    dept = create_department(DepartmentCreate(name="Cardiology"), user=staff, db=db)
    assert dept.name == "Cardiology"
    assert dept.doctorCount == 0


def test_duplicate_department_rejected(db, hospital_a):
    staff = make_staff(db, hospital_a)
    create_department(DepartmentCreate(name="Cardiology"), user=staff, db=db)
    try:
        create_department(DepartmentCreate(name="Cardiology"), user=staff, db=db)
        assert False, "expected a conflict"
    except HTTPException as e:
        assert e.status_code == 409


def test_create_doctor_with_department(db, hospital_a):
    staff = make_staff(db, hospital_a)
    dept = create_department(DepartmentCreate(name="Cardiology"), user=staff, db=db)
    doc = create_doctor(DoctorCreate(fullName="Dr. X", specialization="Cardiologist", departmentId=dept.id), user=staff, db=db)
    assert doc.departmentName == "Cardiology"
    assert doc.isActive is True

    depts = list_departments(user=staff, db=db)
    assert depts[0].doctorCount == 1


def test_doctor_appointment_counts(db, hospital_a, patient):
    staff = make_staff(db, hospital_a)
    doc = create_doctor(DoctorCreate(fullName="Dr. X", specialization="Cardiologist"), user=staff, db=db)

    create_appointment(
        AppointmentCreate(ehrId=patient.ehr_id, doctorName="Dr. X", department="Cardiology",
                          scheduledDate=date.today(), scheduledTime=time(10, 0)),
        user=staff, db=db,
    )

    doctors = list_doctors(user=staff, db=db)
    assert doctors[0].appointmentsToday == 1
    assert doctors[0].appointmentsUpcoming == 1


def test_deactivate_doctor(db, hospital_a):
    staff = make_staff(db, hospital_a)
    doc = create_doctor(DoctorCreate(fullName="Dr. X"), user=staff, db=db)
    updated = update_doctor(doc.id, DoctorUpdate(isActive=False), user=staff, db=db)
    assert updated.isActive is False


def test_cannot_assign_doctor_to_another_hospitals_department(db, hospital_a, hospital_b):
    staff_a = make_staff(db, hospital_a)
    staff_b = User(email="staff@b.com", password_hash="x", full_name="Staff B", role="hospital", hospital_id=hospital_b.id)
    db.add(staff_b)
    db.commit()
    db.refresh(staff_b)
    db.refresh(staff_b.hospital)

    dept_a = create_department(DepartmentCreate(name="Cardiology"), user=staff_a, db=db)
    try:
        create_doctor(DoctorCreate(fullName="Dr. Y", departmentId=dept_a.id), user=staff_b, db=db)
        assert False, "expected a 404"
    except HTTPException as e:
        assert e.status_code == 404


def test_delete_doctor_clears_appointment_link_but_keeps_appointment(db, hospital_a, patient):
    staff = make_staff(db, hospital_a)
    doc = create_doctor(DoctorCreate(fullName="Dr. X"), user=staff, db=db)
    appt = create_appointment(
        AppointmentCreate(ehrId=patient.ehr_id, doctorName="Dr. X", department="Cardiology",
                          scheduledDate=date(2026, 10, 1), scheduledTime=time(10, 0)),
        user=staff, db=db,
    )

    delete_doctor(doc.id, user=staff, db=db)

    assert db.get(Doctor, doc.id) is None
    row = db.get(Appointment, appt.id)
    assert row is not None
    assert row.doctor_id is None
    assert row.doctor_name == "Dr. X"


def test_delete_doctor_not_found_for_other_hospital(db, hospital_a, hospital_b):
    staff_a = make_staff(db, hospital_a)
    staff_b = User(email="staff@delb.com", password_hash="x", full_name="Staff B", role="hospital", hospital_id=hospital_b.id)
    db.add(staff_b)
    db.commit()
    db.refresh(staff_b)

    doc = create_doctor(DoctorCreate(fullName="Dr. X"), user=staff_a, db=db)
    try:
        delete_doctor(doc.id, user=staff_b, db=db)
        assert False, "expected a 404"
    except HTTPException as e:
        assert e.status_code == 404


def test_delete_department_clears_doctor_link_but_keeps_doctor(db, hospital_a):
    staff = make_staff(db, hospital_a)
    dept = create_department(DepartmentCreate(name="Cardiology"), user=staff, db=db)
    doc = create_doctor(DoctorCreate(fullName="Dr. X", departmentId=dept.id), user=staff, db=db)

    delete_department(dept.id, user=staff, db=db)

    assert not any(d.id == dept.id for d in list_departments(user=staff, db=db))
    row = db.get(Doctor, doc.id)
    assert row is not None
    assert row.department_id is None
