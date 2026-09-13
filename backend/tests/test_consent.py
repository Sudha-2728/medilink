from datetime import datetime, timedelta, timezone

from app.services import consent as consent_service
from tests.conftest import make_consent


def test_default_scope_is_full_access(db, patient, hospital_a):
    scope = consent_service.get_effective_scope(patient.id, hospital_a.id, db)
    assert scope.diagnoses is True
    assert scope.medications is True
    assert scope.full_history is True
    assert scope.expired is False


def test_customized_scope_restricts_fields(db, patient, hospital_a):
    make_consent(db, patient, hospital_a, share_diagnoses=False, share_medications=True, share_full_history=False)
    scope = consent_service.get_effective_scope(patient.id, hospital_a.id, db)
    assert scope.diagnoses is False
    assert scope.medications is True
    assert scope.full_history is False


def test_expired_consent_denies_everything(db, patient, hospital_a):
    past = datetime.now(timezone.utc) - timedelta(days=1)
    make_consent(db, patient, hospital_a, expires_at=past)
    scope = consent_service.get_effective_scope(patient.id, hospital_a.id, db)
    assert scope.expired is True
    assert scope.diagnoses is False
    assert scope.medications is False
    assert scope.full_history is False


def test_expired_consent_naive_datetime_does_not_raise(db, patient, hospital_a):
    """Regression test: SQLite can round-trip a timezone-aware datetime as
    naive. _is_expired must normalize rather than raise a comparison error."""
    naive_past = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=1)
    assert consent_service._is_expired(naive_past) is True

    naive_future = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=1)
    assert consent_service._is_expired(naive_future) is False


def test_filter_events_strips_diagnosis_when_scope_denies(db, patient, hospital_a):
    from datetime import date

    from app.services.timeline import _RawEvent

    scope = consent_service.ConsentScope(diagnoses=False, medications=True, full_history=True)
    events = [
        _RawEvent(
            id="e1",
            visit_date=date(2026, 1, 1),
            recorded_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
            hospital="Hospital A",
            hospital_id=hospital_a.id,
            doctor_name="Dr. Test",
            department="General",
            diagnosis="Flu",
            details=None,
            medications_raw="Paracetamol | 500mg | Once daily",
            source="hospital",
        )
    ]
    result = consent_service.filter_events(events, hospital_a.id, scope)
    assert len(result) == 1
    assert result[0].diagnosis is None
    assert result[0].medications_raw == "Paracetamol | 500mg | Once daily"


def test_filter_events_own_hospital_bypasses_full_history_restriction(db, hospital_a, hospital_b):
    from datetime import date

    from app.services.timeline import _RawEvent

    scope = consent_service.ConsentScope(full_history=False)
    events = [
        _RawEvent(
            id="own",
            visit_date=date(2026, 1, 1),
            recorded_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
            hospital="Hospital A",
            hospital_id=hospital_a.id,
            doctor_name="Dr. Test",
            department="General",
            diagnosis="Flu",
            details=None,
            medications_raw=None,
            source="hospital",
        ),
        _RawEvent(
            id="other",
            visit_date=date(2026, 1, 2),
            recorded_at=datetime(2026, 1, 2, tzinfo=timezone.utc),
            hospital="Hospital B",
            hospital_id=hospital_b.id,
            doctor_name="Dr. Test",
            department="General",
            diagnosis="Cold",
            details=None,
            medications_raw=None,
            source="hospital",
        ),
    ]
    result = consent_service.filter_events(events, hospital_a.id, scope)
    assert [e.id for e in result] == ["own"]
