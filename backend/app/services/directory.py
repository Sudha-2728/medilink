"""Best-effort name resolution for the free-text hospital/doctor fields that
Report and Appointment carry for display and backward compatibility.

Reports are entered by patients typing a hospital name that may or may not
correspond to a MediLink-provisioned Hospital (an outside clinic/lab is still
a valid value). Appointments are booked by hospital staff typing a doctor
name that may or may not match a registered Doctor. In both cases we resolve
the ID once, at write time, and callers store it on the row - see
Report.hospital_id and Appointment.doctor_id for why this is cached rather
than re-matched by name on every read.
"""

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Doctor, Hospital


def resolve_hospital_id(name: str, db: Session) -> int | None:
    """Case/whitespace-insensitive match - a patient typing "apollo hospital"
    must resolve to the same Hospital row as "Apollo Hospital", or this silently
    never links a report to its hospital (no verification notification, no way
    for that hospital's staff to verify it)."""
    if not name:
        return None
    hospital = db.query(Hospital).filter(func.lower(Hospital.name) == name.strip().lower()).first()
    return hospital.id if hospital else None


def resolve_doctor_id(name: str, hospital_id: int, db: Session) -> int | None:
    if not name:
        return None
    doctor = (
        db.query(Doctor)
        .filter(Doctor.hospital_id == hospital_id, func.lower(Doctor.full_name) == name.strip().lower())
        .first()
    )
    return doctor.id if doctor else None
