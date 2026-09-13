from datetime import date, datetime, timezone

from app.models import Allergy
from app.services.knowledge_graph import build_knowledge_graph
from app.services.timeline import _RawEvent


def event(id, visit_date, hospital, diagnosis=None, medications_raw=None, source="hospital", verified=True):
    return _RawEvent(
        id=id,
        visit_date=visit_date,
        recorded_at=datetime.combine(visit_date, datetime.min.time(), tzinfo=timezone.utc),
        hospital=hospital,
        hospital_id=None,
        doctor_name="Dr. Test",
        department="General",
        diagnosis=diagnosis,
        details=None,
        medications_raw=medications_raw,
        source=source,
        verified=verified,
    )


def test_patient_node_is_graph_root(db, patient, monkeypatch):
    monkeypatch.setattr("app.services.knowledge_graph.raw_events", lambda *a, **k: [])
    graph = build_knowledge_graph(patient.id, db)
    assert any(n.id == "patient" and n.type == "patient" for n in graph.nodes)


def test_same_diagnosis_across_hospitals_dedupes_to_one_node_and_flags_insight(db, patient, monkeypatch):
    events = [
        event("e1", date(2023, 1, 1), "KIMS Hospital", diagnosis="Hypertension"),
        event("e2", date(2024, 1, 1), "Yashoda Hospital", diagnosis="Hypertension"),
    ]
    monkeypatch.setattr("app.services.knowledge_graph.raw_events", lambda *a, **k: events)
    graph = build_knowledge_graph(patient.id, db)

    diagnosis_nodes = [n for n in graph.nodes if n.type == "diagnosis"]
    assert len(diagnosis_nodes) == 1
    assert diagnosis_nodes[0].meta["hospitalCount"] == 2
    assert any("Hypertension" in i and "2 hospitals" in i for i in graph.insights)


def test_medication_dose_change_detected_and_flagged(db, patient, monkeypatch):
    events = [
        event("e1", date(2023, 1, 1), "KIMS Hospital", medications_raw="Amlodipine | 5mg | Once daily"),
        event("e2", date(2024, 1, 1), "Yashoda Hospital", medications_raw="Amlodipine | 10mg | Once daily"),
    ]
    monkeypatch.setattr("app.services.knowledge_graph.raw_events", lambda *a, **k: events)
    graph = build_knowledge_graph(patient.id, db)

    med_nodes = [n for n in graph.nodes if n.type == "medication"]
    assert len(med_nodes) == 1
    assert med_nodes[0].meta["doseChanged"] is True
    assert med_nodes[0].meta["current"]["dose"] == "10mg"
    assert len(med_nodes[0].meta["history"]) == 2
    assert any("Amlodipine" in i and "5mg" in i and "10mg" in i for i in graph.insights)


def test_unchanged_dose_is_not_flagged(db, patient, monkeypatch):
    events = [
        event("e1", date(2023, 1, 1), "KIMS Hospital", medications_raw="Metformin | 500mg | Twice daily"),
        event("e2", date(2024, 1, 1), "KIMS Hospital", medications_raw="Metformin | 500mg | Twice daily"),
    ]
    monkeypatch.setattr("app.services.knowledge_graph.raw_events", lambda *a, **k: events)
    graph = build_knowledge_graph(patient.id, db)

    med_node = next(n for n in graph.nodes if n.type == "medication")
    assert med_node.meta["doseChanged"] is False
    assert graph.insights == []


def test_allergy_node_carries_hospital_and_date(db, patient, monkeypatch):
    monkeypatch.setattr("app.services.knowledge_graph.raw_events", lambda *a, **k: [])
    allergy = Allergy(
        id=1, patient_id=patient.id, allergen="Penicillin", hospital_id=1, hospital_name="KIMS Hospital",
        recorded_by_id=1, recorded_at=datetime(2023, 1, 1, tzinfo=timezone.utc),
    )
    db.add(allergy)
    db.commit()

    graph = build_knowledge_graph(patient.id, db)
    allergy_node = next(n for n in graph.nodes if n.type == "allergy")
    assert allergy_node.label == "Penicillin"
    assert allergy_node.meta["hospital"] == "KIMS Hospital"
    assert any(e.source == "patient" and e.target == allergy_node.id and e.relation == "ALLERGIC_TO" for e in graph.edges)


def test_no_fabricated_insight_for_single_reading(db, patient, monkeypatch):
    events = [event("e1", date(2023, 1, 1), "KIMS Hospital", diagnosis="Migraine", medications_raw="Ibuprofen | 400mg | As needed")]
    monkeypatch.setattr("app.services.knowledge_graph.raw_events", lambda *a, **k: events)
    graph = build_knowledge_graph(patient.id, db)
    assert graph.insights == []
