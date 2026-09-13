from datetime import date, datetime, time, timezone

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Hospital(Base):
    __tablename__ = "hospitals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    location: Mapped[str] = mapped_column(String(200), nullable=False)
    hospital_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    staff: Mapped[list["User"]] = relationship(back_populates="hospital")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    # patient | hospital | admin
    role: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    # patient-only fields
    ehr_id: Mapped[str | None] = mapped_column(String(30), unique=True, nullable=True, index=True)
    age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    gender: Mapped[str | None] = mapped_column(String(20), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    blood_type: Mapped[str | None] = mapped_column(String(5), nullable=True, default="Unknown")

    # hospital-staff-only field
    hospital_id: Mapped[int | None] = mapped_column(ForeignKey("hospitals.id"), nullable=True)

    hospital: Mapped[Hospital | None] = relationship(back_populates="staff")


class Encounter(Base):
    """A hospital visit / timeline entry for a patient."""

    __tablename__ = "encounters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    hospital_id: Mapped[int] = mapped_column(ForeignKey("hospitals.id"), nullable=False, index=True)
    hospital_name: Mapped[str] = mapped_column(String(200), nullable=False)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)

    doctor_name: Mapped[str] = mapped_column(String(200), nullable=False)
    department: Mapped[str] = mapped_column(String(200), nullable=False)
    diagnosis: Mapped[str] = mapped_column(String(300), nullable=False)
    clinical_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    medications: Mapped[str | None] = mapped_column(Text, nullable=True)  # newline separated "name|dose|frequency"
    visit_date: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    hospital: Mapped[str] = mapped_column(String(200), nullable=False)
    # Best-effort resolved once at upload time and cached here, rather than
    # re-matched by name on every read - a hospital renamed later shouldn't
    # retroactively change what an old report resolves to. Null when the
    # named hospital isn't a provisioned MediLink hospital (e.g. an outside
    # clinic/lab) or wasn't provisioned yet at upload time.
    hospital_id: Mapped[int | None] = mapped_column(ForeignKey("hospitals.id"), nullable=True)
    report_type: Mapped[str] = mapped_column(String(100), nullable=False)
    report_date: Mapped[date] = mapped_column(Date, nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(300), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(300), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    # AI extraction (Gemini), filled in on demand via /reports/{id}/analyze
    # pending | done | failed | None (never analyzed)
    analysis_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    analysis_diagnosis: Mapped[str | None] = mapped_column(String(300), nullable=True)
    analysis_medications: Mapped[str | None] = mapped_column(Text, nullable=True)  # same "name|dose|frequency" format
    analysis_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    analysis_confidence: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON: {diagnosis, medications, dates}
    analysis_lab_values: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON: [{name, value, value2, unit}]
    analysis_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    analyzed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Clinician review of the AI extraction (Feature 19: human-in-the-loop) -
    # set only when staff at the report's own hospital explicitly verify it.
    analysis_verified_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    analysis_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Allergy(Base):
    """A recorded patient allergy. Hospital-entered only, for provenance
    integrity - the same "who said this, and when" discipline as an Encounter."""

    __tablename__ = "allergies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    allergen: Mapped[str] = mapped_column(String(200), nullable=False)
    hospital_id: Mapped[int] = mapped_column(ForeignKey("hospitals.id"), nullable=False)
    hospital_name: Mapped[str] = mapped_column(String(200), nullable=False)
    recorded_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Consent(Base):
    """A patient's explicit sharing rules for one hospital. Absence of a row
    for a (patient, hospital) pair means the default applies (full access,
    the continuity-of-care baseline this network runs on) - a row only exists
    once a patient has customized or restricted that hospital's access."""

    __tablename__ = "consents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    hospital_id: Mapped[int] = mapped_column(ForeignKey("hospitals.id"), nullable=False, index=True)

    share_diagnoses: Mapped[bool] = mapped_column(default=True)
    share_medications: Mapped[bool] = mapped_column(default=True)
    share_allergies: Mapped[bool] = mapped_column(default=True)
    share_reports: Mapped[bool] = mapped_column(default=True)
    # Whether this hospital can see history recorded by OTHER hospitals, or
    # only what it recorded itself.
    share_full_history: Mapped[bool] = mapped_column(default=True)

    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class AuditLog(Base):
    """Append-only (by application convention - nothing here is ever updated
    or deleted) record of who accessed or changed what for a patient."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    actor_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    actor_label: Mapped[str] = mapped_column(String(200), nullable=False)  # e.g. "KIMS Hospital staff"
    action: Mapped[str] = mapped_column(String(300), nullable=False)  # e.g. "Viewed patient record"
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Department(Base):
    """A hospital's clinical department (Cardiology, Neurology, ...). Kept
    deliberately simple - name plus which hospital it belongs to - since
    Doctor and the free-text `department` fields on Encounter/Appointment
    reference it only for management/dropdown purposes, not as a hard FK
    (those existing fields stay free text for backward compatibility)."""

    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    hospital_id: Mapped[int] = mapped_column(ForeignKey("hospitals.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Doctor(Base):
    """A hospital's registered doctor, for staff management and populating
    doctor pickers when booking appointments / recording visits. Encounter
    and Appointment still store doctor_name/department as free text (same
    reasoning as Report.hospital elsewhere in this codebase) so this can be
    added without a breaking migration of existing records."""

    __tablename__ = "doctors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    hospital_id: Mapped[int] = mapped_column(ForeignKey("hospitals.id"), nullable=False, index=True)
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id"), nullable=True)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    specialization: Mapped[str | None] = mapped_column(String(200), nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Appointment(Base):
    """A booked hospital visit slot, distinct from Encounter: an Appointment is
    the scheduling record (before the visit happens); an Encounter is the
    clinical record of what actually happened. A completed appointment does
    not automatically become an Encounter - hospital staff still record the
    clinical encounter separately, same as today's visit-recording flow."""

    __tablename__ = "appointments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    hospital_id: Mapped[int] = mapped_column(ForeignKey("hospitals.id"), nullable=False, index=True)
    hospital_name: Mapped[str] = mapped_column(String(200), nullable=False)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)

    doctor_name: Mapped[str] = mapped_column(String(200), nullable=False)
    # Resolved once at booking time against this hospital's Doctor roster, and
    # cached (same reasoning as Report.hospital_id) - null if the name doesn't
    # match a registered doctor (free-text booking is still allowed).
    doctor_id: Mapped[int | None] = mapped_column(ForeignKey("doctors.id"), nullable=True)
    department: Mapped[str] = mapped_column(String(200), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    scheduled_date: Mapped[date] = mapped_column(Date, nullable=False)
    scheduled_time: Mapped[time] = mapped_column(Time, nullable=False)

    # scheduled | completed | cancelled | no_show
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="scheduled")

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    message: Mapped[str] = mapped_column(String(500), nullable=False)
    is_read: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class SystemSetting(Base):
    """Small key-value store for admin-editable runtime config, e.g. the Gemini API key."""

    __tablename__ = "system_settings"

    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
