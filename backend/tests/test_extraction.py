from app.services.extraction import _clean_confidence, _clean_lab_values


def test_clean_confidence_passes_through_valid_values():
    result = _clean_confidence({"diagnosis": "High", "medications": "Medium", "dates": "Low"})
    assert result == {"diagnosis": "High", "medications": "Medium", "dates": "Low"}


def test_clean_confidence_defaults_missing_field_to_low():
    result = _clean_confidence({"diagnosis": "High"})
    assert result["medications"] == "Low"
    assert result["dates"] == "Low"


def test_clean_confidence_rejects_invalid_value():
    result = _clean_confidence({"diagnosis": "Certain", "medications": "High", "dates": "Low"})
    assert result["diagnosis"] == "Low"
    assert result["medications"] == "High"


def test_clean_confidence_handles_none_input():
    result = _clean_confidence(None)
    assert result == {"diagnosis": "Low", "medications": "Low", "dates": "Low"}


def test_clean_lab_values_keeps_recognized_numeric_entries():
    raw = [{"name": "Total Cholesterol", "value": 246, "value2": None, "unit": "mg/dL"}]
    result = _clean_lab_values(raw)
    assert result == [{"name": "Total Cholesterol", "value": 246.0, "value2": None, "unit": "mg/dL"}]


def test_clean_lab_values_drops_unrecognized_name():
    raw = [{"name": "LDL Cholesterol", "value": 165, "unit": "mg/dL"}]
    assert _clean_lab_values(raw) == []


def test_clean_lab_values_drops_non_numeric_value():
    raw = [{"name": "HbA1c", "value": "elevated", "unit": "%"}]
    assert _clean_lab_values(raw) == []


def test_clean_lab_values_blood_pressure_requires_both_numbers():
    raw = [{"name": "Blood Pressure", "value": 150, "value2": None, "unit": "mmHg"}]
    assert _clean_lab_values(raw) == []

    raw_ok = [{"name": "Blood Pressure", "value": 150, "value2": 95, "unit": "mmHg"}]
    assert _clean_lab_values(raw_ok) == [{"name": "Blood Pressure", "value": 150.0, "value2": 95.0, "unit": "mmHg"}]


def test_clean_lab_values_handles_none_and_non_list_items():
    assert _clean_lab_values(None) == []
    assert _clean_lab_values(["not a dict"]) == []
