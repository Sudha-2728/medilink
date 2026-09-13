from datetime import date, datetime, timezone

from app.models import Allergy
from app.services.intelligence import (
    _detect_allergy_conflicts,
    _detect_cross_hospital_dose_contradictions,
    _detect_duplicate_medications,
    _detect_medication_changes,
    _detect_new_diagnoses,
)
from app.services.timeline import _RawEvent


def event(id, visit_date, hospital="Hospital A", diagnosis=None, medications_raw=None, source="hospital"):
    return _RawEvent(
        id=id,
        visit_date=visit_date,
        recorded_at=datetime.combine(visit_date, datetime.min.time(), tzinfo=timezone.utc),
        hospital=hospital,
        hospital_id=1 if hospital == "Hospital A" else 2,
        doctor_name="Dr. Test",
        department="General",
        diagnosis=diagnosis,
        details=None,
        medications_raw=medications_raw,
        source=source,
    )


def test_dose_change_detection_matches_spec_example():
    """The master spec's own worked example: Metformin increased from 500 mg
    to 1000 mg should surface as a dose_change, oldest -> newest."""
    events = [
        event("e1", date(2026, 1, 1), medications_raw="Metformin | 500 mg | Once daily"),
        event("e2", date(2026, 3, 1), medications_raw="Metformin | 1000 mg | Once daily"),
    ]
    changes = _detect_medication_changes(events)
    assert len(changes) == 1
    assert changes[0].type == "dose_change"
    assert "500 mg" in changes[0].description
    assert "1000 mg" in changes[0].description


def test_single_occurrence_medication_is_new_not_changed():
    events = [event("e1", date(2026, 1, 1), medications_raw="Aspirin | 75mg | Once daily")]
    changes = _detect_medication_changes(events)
    assert len(changes) == 1
    assert changes[0].type == "new_medication"


def test_unchanged_dose_across_visits_is_not_a_change():
    events = [
        event("e1", date(2026, 1, 1), medications_raw="Metformin | 500 mg | Once daily"),
        event("e2", date(2026, 3, 1), medications_raw="Metformin | 500 mg | Once daily"),
    ]
    assert _detect_medication_changes(events) == []


def test_new_diagnoses_returns_most_recent_window():
    events = [
        event("e1", date(2026, 1, 1), diagnosis="Flu"),
        event("e2", date(2026, 2, 1), diagnosis="Diabetes"),
        event("e3", date(2026, 3, 1), diagnosis="Hypertension"),
    ]
    changes = _detect_new_diagnoses(events, window=2)
    descriptions = [c.description for c in changes]
    assert "Hypertension documented." in descriptions
    assert "Diabetes documented." in descriptions
    assert "Flu documented." not in descriptions


def test_allergy_conflict_detects_cross_reactivity():
    allergy = Allergy(
        id=1,
        patient_id=1,
        allergen="Penicillin",
        hospital_id=1,
        hospital_name="Hospital A",
        recorded_by_id=1,
        recorded_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )
    events = [event("e1", date(2026, 2, 1), medications_raw="Amoxicillin | 500mg | Twice daily")]
    concerns = _detect_allergy_conflicts([allergy], events)
    assert len(concerns) == 1
    assert concerns[0].type == "allergy_conflict"
    assert "Amoxicillin" in concerns[0].description


def test_allergy_conflict_no_match_is_silent():
    allergy = Allergy(
        id=1,
        patient_id=1,
        allergen="Penicillin",
        hospital_id=1,
        hospital_name="Hospital A",
        recorded_by_id=1,
        recorded_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )
    events = [event("e1", date(2026, 2, 1), medications_raw="Paracetamol | 500mg | Twice daily")]
    assert _detect_allergy_conflicts([allergy], events) == []


def test_cross_hospital_dose_contradiction_detected():
    events = [
        event("e1", date(2026, 1, 1), hospital="Hospital A", medications_raw="Metformin | 500 mg | Once daily"),
        event("e2", date(2026, 1, 5), hospital="Hospital B", medications_raw="Metformin | 1000 mg | Once daily"),
    ]
    concerns = _detect_cross_hospital_dose_contradictions(events)
    assert len(concerns) == 1
    assert concerns[0].type == "medication_contradiction"


def test_cross_hospital_agreement_is_not_a_contradiction():
    events = [
        event("e1", date(2026, 1, 1), hospital="Hospital A", medications_raw="Metformin | 500 mg | Once daily"),
        event("e2", date(2026, 1, 5), hospital="Hospital B", medications_raw="Metformin | 500 mg | Once daily"),
    ]
    assert _detect_cross_hospital_dose_contradictions(events) == []


def test_duplicate_medication_detected_across_synonyms():
    events = [
        event("e1", date(2026, 1, 1), medications_raw="Paracetamol | 500mg | Once daily"),
        event("e2", date(2026, 1, 5), medications_raw="Crocin | 650mg | Once daily"),
    ]
    concerns = _detect_duplicate_medications(events)
    assert len(concerns) == 1
    assert concerns[0].type == "duplicate_medication"


def test_no_duplicate_when_only_one_synonym_present():
    events = [event("e1", date(2026, 1, 1), medications_raw="Paracetamol | 500mg | Once daily")]
    assert _detect_duplicate_medications(events) == []
