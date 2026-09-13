"""Builds a patient's combined medical timeline: official hospital-recorded
visits (Encounter rows) plus AI-read uploaded reports (Report rows with a
completed analysis). Both patient and hospital views use this so they always
agree on what's shown.

Report-derived entries are clearly tagged `source="report"` in the response -
they're the patient's own upload + an AI reading of it, not a hospital's
official record, and the UI must not present them as equivalent.

Every entry's `visitDate` is a calendar date (that's all a clinical event or a
lab report date really has), but ordering by date alone is ambiguous when two
entries land on the same day - so we break ties using `recordedAt`, the exact
timestamp the entry was actually saved into the system (an Encounter's
`created_at`, a Report's `uploaded_at`). `recordedAt` is also returned to the
frontend so it can show a time, not just a date, wherever one is meaningful.

`requesting_hospital_id`: when a hospital is asking (not the patient viewing
their own record), pass the requesting hospital's id here - it is the single
enforcement point for consent (see services/consent.py). Leave it None for a
patient viewing their own data, which is never restricted.
"""

import json
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy.orm import Session

from app.models import Encounter, Hospital, Report
from app.schemas import TimelineEvent
from app.utils import parse_medications


@dataclass
class _RawEvent:
    id: str
    visit_date: date
    recorded_at: datetime
    hospital: str
    hospital_id: int | None
    doctor_name: str
    department: str
    diagnosis: str | None
    details: str | None
    medications_raw: str | None
    source: str
    verified: bool = True
    lab_values: list[dict] | None = None


def raw_events(patient_id: int, db: Session, requesting_hospital_id: int | None = None) -> list[_RawEvent]:
    encounters = db.query(Encounter).filter(Encounter.patient_id == patient_id).all()
    reports = (
        db.query(Report)
        .filter(Report.patient_id == patient_id, Report.analysis_status == "done")
        .all()
    )

    # Report.hospital_id is resolved and cached at upload/analyze time (see
    # services/directory.py) - only fall back to a fresh name match for older
    # rows uploaded before that column existed, and only build this dict if
    # such a row is actually present.
    hospital_ids_by_name = None
    if any(r.hospital_id is None for r in reports):
        hospital_ids_by_name = {h.name.strip().lower(): h.id for h in db.query(Hospital).all()}

    events = [
        _RawEvent(
            id=f"visit-{e.id}",
            visit_date=e.visit_date,
            recorded_at=e.created_at,
            hospital=e.hospital_name,
            hospital_id=e.hospital_id,
            doctor_name=e.doctor_name,
            department=e.department,
            diagnosis=e.diagnosis,
            details=e.clinical_notes,
            medications_raw=e.medications,
            source="hospital",
        )
        for e in encounters
    ]
    events += [
        _RawEvent(
            id=f"report-{r.id}",
            visit_date=r.report_date,
            recorded_at=r.uploaded_at,
            hospital=r.hospital,
            hospital_id=r.hospital_id if r.hospital_id is not None else hospital_ids_by_name.get(r.hospital.strip().lower()),
            doctor_name="Self-uploaded",
            department=r.report_type,
            diagnosis=r.analysis_diagnosis,
            details=r.analysis_summary,
            medications_raw=r.analysis_medications,
            source="report",
            verified=r.analysis_verified_at is not None,
            lab_values=json.loads(r.analysis_lab_values) if r.analysis_lab_values else None,
        )
        for r in reports
    ]

    events.sort(key=lambda e: (e.visit_date, e.recorded_at))

    if requesting_hospital_id is not None:
        from app.services.consent import filter_events, get_effective_scope

        scope = get_effective_scope(patient_id, requesting_hospital_id, db)
        events = filter_events(events, requesting_hospital_id, scope)

    return events


def build_timeline(
    patient_id: int, db: Session, ascending: bool = True, requesting_hospital_id: int | None = None
) -> list[TimelineEvent]:
    """Timeline entries shown to patient/hospital - only ones with a diagnosis
    are worth a card here (a report with meds but no diagnosis still counts
    towards "current medications" below, just doesn't get its own card)."""
    events = [e for e in raw_events(patient_id, db, requesting_hospital_id) if e.diagnosis]
    if not ascending:
        events.reverse()
    return [
        TimelineEvent(
            id=e.id,
            year=e.visit_date.year,
            hospital=e.hospital,
            doctorName=e.doctor_name,
            department=e.department,
            diagnosis=e.diagnosis,
            details=e.details,
            visitDate=e.visit_date,
            recordedAt=e.recorded_at,
            source=e.source,
            origin="AI-extracted from uploaded PDF" if e.source == "report" else "Hospital-entered record",
            verified=e.verified,
        )
        for e in events
    ]


def collect_diagnoses_and_current_medications(
    patient_id: int, db: Session, requesting_hospital_id: int | None = None
) -> tuple[list[str], list[dict]]:
    """Used by the Overview tab.

    Diagnoses: every distinct condition ever recorded (hospital visits + AI-read
    reports), oldest to newest - this is a history, so nothing is dropped.

    Medications: only the *current* prescription for each drug. If a later visit
    or report changes the dose/frequency for the same drug name, that replaces
    the earlier one instead of showing both side by side as if a patient were
    on two conflicting doses of the same medication at once.
    """
    diagnoses: list[str] = []
    current_medications: dict[str, dict] = {}  # keyed by lowercased drug name, last write (oldest->newest) wins

    for event in raw_events(patient_id, db, requesting_hospital_id):
        if event.diagnosis and event.diagnosis not in diagnoses:
            diagnoses.append(event.diagnosis)
        for med in parse_medications(event.medications_raw):
            if med["name"]:
                current_medications[med["name"].lower()] = med

    return diagnoses, list(current_medications.values())
