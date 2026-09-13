from app.utils import parse_medications


def test_parse_medications_empty():
    assert parse_medications(None) == []
    assert parse_medications("") == []


def test_parse_medications_full_line():
    result = parse_medications("Metformin | 500mg | Twice daily")
    assert result == [{"name": "Metformin", "dose": "500mg", "frequency": "Twice daily"}]


def test_parse_medications_partial_fields():
    result = parse_medications("Aspirin")
    assert result == [{"name": "Aspirin", "dose": "", "frequency": ""}]


def test_parse_medications_multiple_lines_skips_blank():
    raw = "Metformin | 500mg | Twice daily\n\nAspirin | 75mg | Once daily"
    result = parse_medications(raw)
    assert len(result) == 2
    assert result[0]["name"] == "Metformin"
    assert result[1]["name"] == "Aspirin"
