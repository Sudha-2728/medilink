from datetime import date, datetime, timezone

from app.services.timeline import _RawEvent
from app.services.trends import extract_trend_series_from_events


def event(visit_date, details=None, lab_values=None, hospital="Sunrise Diagnostics"):
    return _RawEvent(
        id="report-1",
        visit_date=visit_date,
        recorded_at=datetime.combine(visit_date, datetime.min.time(), tzinfo=timezone.utc),
        hospital=hospital,
        hospital_id=1,
        doctor_name="Self-uploaded",
        department="Lab Report",
        diagnosis=None,
        details=details,
        medications_raw=None,
        source="report",
        lab_values=lab_values,
    )


def test_structured_lab_values_produce_a_series():
    events = [event(date(2026, 1, 1), lab_values=[{"name": "Total Cholesterol", "value": 246.0, "value2": None, "unit": "mg/dL"}])]
    series = extract_trend_series_from_events(events)
    assert len(series) == 1
    assert series[0].metric == "cholesterol"
    assert series[0].points[0].value == 246.0


def test_narrative_summary_without_numbers_produces_nothing():
    events = [event(date(2026, 1, 1), details="Elevated total cholesterol and triglycerides were noted.")]
    assert extract_trend_series_from_events(events) == []


def test_legacy_regex_path_still_works_when_no_structured_values():
    events = [event(date(2026, 1, 1), details="Total Cholesterol: 250 mg/dL (high)")]
    series = extract_trend_series_from_events(events)
    assert len(series) == 1
    assert series[0].points[0].value == 250.0


def test_blood_pressure_structured_value_carries_both_numbers():
    events = [event(date(2026, 1, 1), lab_values=[{"name": "Blood Pressure", "value": 150.0, "value2": 95.0, "unit": "mmHg"}])]
    series = extract_trend_series_from_events(events)
    assert series[0].metric == "blood_pressure"
    assert series[0].points[0].value == 150.0
    assert series[0].points[0].value2 == 95.0


def test_unrecognized_lab_name_in_structured_values_is_ignored():
    events = [event(date(2026, 1, 1), lab_values=[{"name": "LDL Cholesterol", "value": 165.0, "value2": None, "unit": "mg/dL"}])]
    assert extract_trend_series_from_events(events) == []
