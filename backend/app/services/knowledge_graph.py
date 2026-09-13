"""Builds a patient-centered knowledge graph for the interactive Health Graph
UI - a richer, normalized view than services/graph.py's flat visit-by-visit
structure (which stays untouched; find_first_occurrence/find_events_between
and the existing "Patient Journey Lookup" panel still use it unchanged).

Design choice: like graph.py, this is computed on demand from the existing
relational tables rather than materialized into separate graph tables. At
MediLink's actual data volume (a few dozen facts per patient) a persisted
graph store would be synchronization risk for no real benefit - the same
"technology for its own sake" concern graph.py's docstring already raises.
Every node/edge still carries real provenance (hospital, date, source
record), which is the part that actually matters for clinical trust.

No LLM involvement anywhere in this file - every node, edge, and insight is
a deterministic fact or aggregation over facts already in the database.
"""

from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.models import Allergy
from app.services.timeline import raw_events
from app.utils import parse_medications


@dataclass
class KGNode:
    id: str
    type: str  # "patient" | "hospital" | "diagnosis" | "medication" | "allergy" | "encounter" | "report"
    label: str
    date: str | None = None
    meta: dict = field(default_factory=dict)


@dataclass
class KGEdge:
    source: str
    target: str
    relation: str


@dataclass
class KnowledgeGraph:
    nodes: list[KGNode] = field(default_factory=list)
    edges: list[KGEdge] = field(default_factory=list)
    insights: list[str] = field(default_factory=list)


def build_knowledge_graph(patient_id: int, db: Session, requesting_hospital_id: int | None = None) -> KnowledgeGraph:
    graph = KnowledgeGraph()
    graph.nodes.append(KGNode(id="patient", type="patient", label="Patient"))

    hospital_ids: dict[str, str] = {}

    def hospital_node(name: str) -> str:
        if name not in hospital_ids:
            node_id = f"hospital-{len(hospital_ids)}"
            hospital_ids[name] = node_id
            graph.nodes.append(KGNode(id=node_id, type="hospital", label=name))
            graph.edges.append(KGEdge(source="patient", target=node_id, relation="VISITED"))
        return hospital_ids[name]

    events = raw_events(patient_id, db, requesting_hospital_id)

    allergies = db.query(Allergy).filter(Allergy.patient_id == patient_id).all()
    if requesting_hospital_id is not None:
        from app.services.consent import filter_allergies, get_effective_scope

        scope = get_effective_scope(patient_id, requesting_hospital_id, db)
        allergies = filter_allergies(allergies, requesting_hospital_id, scope)

    # --- Diagnoses: one node per normalized diagnosis text, regardless of
    # how many visits/hospitals documented it - the graph should show "seen
    # at 3 hospitals," not 3 separate identical diagnosis nodes.
    diagnosis_nodes: dict[str, str] = {}
    diagnosis_records: dict[str, list[dict]] = {}
    for e in events:
        if not e.diagnosis:
            continue
        key = e.diagnosis.strip().lower()
        if key not in diagnosis_nodes:
            node_id = f"diagnosis-{len(diagnosis_nodes)}"
            diagnosis_nodes[key] = node_id
            diagnosis_records[key] = []
            graph.nodes.append(KGNode(id=node_id, type="diagnosis", label=e.diagnosis, date=e.visit_date.isoformat()))
            graph.edges.append(KGEdge(source="patient", target=node_id, relation="HAS_CONDITION"))
        diagnosis_records[key].append(
            {"label": e.diagnosis, "hospital": e.hospital, "date": e.visit_date.isoformat(), "source": e.source, "verified": e.verified}
        )
        graph.edges.append(KGEdge(source=diagnosis_nodes[key], target=hospital_node(e.hospital), relation="DOCUMENTED_AT"))

    for key, node_id in diagnosis_nodes.items():
        node = next(n for n in graph.nodes if n.id == node_id)
        records = sorted(diagnosis_records[key], key=lambda r: r["date"])
        node.meta = {"records": records, "hospitalCount": len({r["hospital"] for r in records})}

    # --- Medications: one node per normalized drug name, with the full
    # dose/frequency history attached as metadata (rather than a separate
    # visualized node per reading) - matches how the UI is meant to show
    # "Current: 10mg" + a history list on click, not a cluttered node chain.
    med_nodes: dict[str, str] = {}
    med_history: dict[str, list[dict]] = {}
    for e in events:
        for med in parse_medications(e.medications_raw):
            name = (med["name"] or "").strip()
            if not name:
                continue
            key = name.lower()
            if key not in med_nodes:
                node_id = f"medication-{len(med_nodes)}"
                med_nodes[key] = node_id
                med_history[key] = []
                graph.nodes.append(KGNode(id=node_id, type="medication", label=name))
                graph.edges.append(KGEdge(source="patient", target=node_id, relation="PRESCRIBED"))
            med_history[key].append(
                {
                    "dose": med["dose"],
                    "frequency": med["frequency"],
                    "hospital": e.hospital,
                    "date": e.visit_date.isoformat(),
                    "displayName": name,
                }
            )
            graph.edges.append(KGEdge(source=med_nodes[key], target=hospital_node(e.hospital), relation="PRESCRIBED_AT"))

    for key, node_id in med_nodes.items():
        node = next(n for n in graph.nodes if n.id == node_id)
        history = sorted(med_history[key], key=lambda h: h["date"])
        distinct_doses = {h["dose"] for h in history if h["dose"]}
        node.date = history[-1]["date"] if history else None
        node.label = history[-1]["displayName"] if history else node.label
        node.meta = {
            "current": {"dose": history[-1]["dose"], "frequency": history[-1]["frequency"]} if history else None,
            "history": history,
            "doseChanged": len(distinct_doses) > 1,
        }

    # --- Allergies: one node per allergen, patient -> ALLERGIC_TO -> allergy
    for a in allergies:
        allergy_id = f"allergy-{a.id}"
        graph.nodes.append(
            KGNode(
                id=allergy_id,
                type="allergy",
                label=a.allergen,
                date=a.recorded_at.date().isoformat(),
                meta={"hospital": a.hospital_name, "notes": a.notes},
            )
        )
        graph.edges.append(KGEdge(source="patient", target=allergy_id, relation="ALLERGIC_TO"))
        graph.edges.append(KGEdge(source=allergy_id, target=hospital_node(a.hospital_name), relation="DOCUMENTED_AT"))

    # --- Encounters and reports: one node per event, so a clinician can see
    # the actual visit/report list, not just the extracted facts.
    for e in events:
        if e.source == "hospital":
            node = KGNode(
                id=e.id,
                type="encounter",
                label=f"Visit at {e.hospital}",
                date=e.visit_date.isoformat(),
                meta={"hospital": e.hospital, "doctor": e.doctor_name, "department": e.department, "diagnosis": e.diagnosis},
            )
            relation = "HAD_ENCOUNTER"
        else:
            node = KGNode(
                id=e.id,
                type="report",
                label=f"Report from {e.hospital}",
                date=e.visit_date.isoformat(),
                meta={
                    "hospital": e.hospital,
                    "diagnosis": e.diagnosis,
                    "verified": e.verified,
                    "reportId": e.id.removeprefix("report-"),
                },
            )
            relation = "HAS_REPORT"
        graph.nodes.append(node)
        graph.edges.append(KGEdge(source="patient", target=node.id, relation=relation))
        graph.edges.append(KGEdge(source=node.id, target=hospital_node(e.hospital), relation="AT_HOSPITAL"))

    graph.insights = _build_insights(diagnosis_nodes, diagnosis_records, med_nodes, med_history)
    return graph


def _build_insights(diagnosis_nodes, diagnosis_records, med_nodes, med_history) -> list[str]:
    """Purely deterministic, aggregation-only statements - no LLM, and never
    a claim the graph data doesn't directly support."""
    insights: list[str] = []

    for key, node_id in diagnosis_nodes.items():
        records = diagnosis_records[key]
        hospitals = sorted({r["hospital"] for r in records})
        if len(hospitals) > 1:
            label = records[0]["label"]
            insights.append(f'"{label}" has been documented across {len(hospitals)} hospitals: {", ".join(hospitals)}.')

    for key, node_id in med_nodes.items():
        history = sorted(med_history[key], key=lambda h: h["date"])
        distinct_doses = {h["dose"] for h in history if h["dose"]}
        if len(distinct_doses) > 1:
            name = history[-1]["displayName"]
            first, last = history[0], history[-1]
            insights.append(
                f"{name} dose changed from {first['dose'] or 'unspecified'} ({first['hospital']}, {first['date']}) "
                f"to {last['dose'] or 'unspecified'} ({last['hospital']}, {last['date']})."
            )

    return insights


def serialize_knowledge_graph(graph: KnowledgeGraph):
    from app.schemas import KnowledgeGraphEdgeOut, KnowledgeGraphNodeOut, KnowledgeGraphOut

    return KnowledgeGraphOut(
        nodes=[KnowledgeGraphNodeOut(id=n.id, type=n.type, label=n.label, date=n.date, meta=n.meta) for n in graph.nodes],
        edges=[KnowledgeGraphEdgeOut(source=e.source, target=e.target, relation=e.relation) for e in graph.edges],
        insights=graph.insights,
    )
