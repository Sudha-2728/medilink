"""Consent enforcement and access auditing.

Default access model: this network runs on a continuity-of-care baseline - a
hospital a patient has never configured gets full access, the same as every
phase before this one assumed. A `Consent` row only exists once a patient has
actively customized or restricted a specific hospital, and an *expired*
consent row means that hospital's access has lapsed to nothing (it doesn't
fall back to the default - the patient would need to explicitly renew it).

This is the single enforcement point: every hospital-facing read of patient
data (timeline, brief, trends, graph, RAG) funnels through
`timeline.raw_events(..., requesting_hospital_id=...)`, which calls
`filter_events` here. A patient viewing their own record never passes a
`requesting_hospital_id`, so they always see everything - consent restricts
what a *hospital* sees, never what a patient sees about themselves.
"""

from dataclasses import dataclass, replace
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models import AuditLog, Consent, Hospital, User


def _is_expired(expires_at: datetime | None) -> bool:
    """SQLite doesn't reliably round-trip timezone-aware datetimes - a value
    written as UTC can come back naive. Normalize before comparing so this
    never raises instead of just answering the question."""
    if expires_at is None:
        return False
    now = datetime.now(timezone.utc)
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    return expires_at < now


@dataclass
class ConsentScope:
    diagnoses: bool = True
    medications: bool = True
    allergies: bool = True
    reports: bool = True
    full_history: bool = True
    expired: bool = False


def get_effective_scope(patient_id: int, hospital_id: int, db: Session) -> ConsentScope:
    consent = db.query(Consent).filter(Consent.patient_id == patient_id, Consent.hospital_id == hospital_id).first()
    if consent is None:
        return ConsentScope()  # no customization on file - default full access

    if _is_expired(consent.expires_at):
        # Lapsed, not reverted to default - the patient must actively renew it.
        return ConsentScope(diagnoses=False, medications=False, allergies=False, reports=False, full_history=False, expired=True)

    return ConsentScope(
        diagnoses=consent.share_diagnoses,
        medications=consent.share_medications,
        allergies=consent.share_allergies,
        reports=consent.share_reports,
        full_history=consent.share_full_history,
    )


def filter_events(events: list, requesting_hospital_id: int, scope: ConsentScope) -> list:
    """Applied inside timeline.raw_events. `events` are _RawEvent instances -
    kept generic here (duck-typed) to avoid a circular import with timeline.py."""
    result = []
    for e in events:
        is_own_record = e.hospital_id == requesting_hospital_id
        if not is_own_record and not scope.full_history:
            continue  # this hospital only sees what it recorded itself
        if e.source == "report" and not scope.reports:
            continue

        diagnosis = e.diagnosis if scope.diagnoses else None
        medications_raw = e.medications_raw if scope.medications else None
        if diagnosis != e.diagnosis or medications_raw != e.medications_raw:
            e = replace(e, diagnosis=diagnosis, medications_raw=medications_raw)
        result.append(e)
    return result


def filter_allergies(allergies: list, requesting_hospital_id: int, scope: ConsentScope) -> list:
    if not scope.allergies:
        return []
    if scope.full_history:
        return allergies
    return [a for a in allergies if a.hospital_id == requesting_hospital_id]


def log_access(db: Session, patient_id: int, actor: User, action: str) -> None:
    actor_label = f"{actor.hospital.name} staff" if actor.role == "hospital" and actor.hospital else actor.full_name
    db.add(AuditLog(patient_id=patient_id, actor_user_id=actor.id, actor_label=actor_label, action=action))
    db.commit()


def list_consents_for_patient(patient_id: int, db: Session) -> list[dict]:
    """One row per hospital in the network, whether or not the patient has
    customized it - the UI needs to show every hospital as configurable, not
    just the ones already restricted."""
    hospitals = db.query(Hospital).order_by(Hospital.name).all()
    consents_by_hospital = {
        c.hospital_id: c for c in db.query(Consent).filter(Consent.patient_id == patient_id).all()
    }

    result = []
    for h in hospitals:
        c = consents_by_hospital.get(h.id)
        if c is None:
            result.append(
                {
                    "hospitalId": h.id,
                    "hospitalName": h.name,
                    "shareDiagnoses": True,
                    "shareMedications": True,
                    "shareAllergies": True,
                    "shareReports": True,
                    "shareFullHistory": True,
                    "expiresAt": None,
                    "isCustomized": False,
                    "isExpired": False,
                }
            )
        else:
            expired = _is_expired(c.expires_at)
            result.append(
                {
                    "hospitalId": h.id,
                    "hospitalName": h.name,
                    "shareDiagnoses": c.share_diagnoses,
                    "shareMedications": c.share_medications,
                    "shareAllergies": c.share_allergies,
                    "shareReports": c.share_reports,
                    "shareFullHistory": c.share_full_history,
                    "expiresAt": c.expires_at.isoformat() if c.expires_at else None,
                    "isCustomized": True,
                    "isExpired": expired,
                }
            )
    return result
