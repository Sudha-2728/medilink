"""A lightweight, in-memory patient knowledge graph, built on request from
data that already lives in the relational database.

This is NOT a graph database. A single patient's MediLink record has, at
most, a few dozen nodes - visits, diagnoses, medications, allergies, reports.
Standing up Neo4j (or any graph engine) for that would be the kind of
technology-for-its-own-sake this project's rules explicitly warn against:
"the graph should complement the relational database, not unnecessarily
replace it."

What this buys you that Phase 4's RAG chat doesn't: exact, deterministic
answers to *relational* questions - "which hospital recorded this condition
first," "what happened between two dates" - without an LLM call, an API key,
or any risk of the model paraphrasing a date wrong. RAG stays the tool for
open-ended natural-language questions; the graph is for structured lookups a
clinician (or the UI) wants answered instantly and exactly.
"""

from dataclasses import dataclass, field
from datetime import date as date_type

from sqlalchemy.orm import Session

from app.models import Allergy, Report
from app.services.timeline import raw_events
from app.utils import parse_medications


@dataclass
class GraphNode:
    id: str
    type: str  # "hospital" | "visit" | "diagnosis" | "medication" | "allergy" | "report"
    label: str
    date: str | None = None


@dataclass
class GraphEdge:
    source: str
    target: str
    relation: str  # e.g. "AT_HOSPITAL", "HAS_DIAGNOSIS", "HAS_MEDICATION", "HAS_ALLERGY"


@dataclass
class PatientGraph:
    nodes: list[GraphNode] = field(default_factory=list)
    edges: list[GraphEdge] = field(default_factory=list)


def build_patient_graph(patient_id: int, db: Session, requesting_hospital_id: int | None = None) -> PatientGraph:
    graph = PatientGraph()
    hospital_node_ids: dict[str, str] = {}

    def hospital_node(name: str) -> str:
        if name not in hospital_node_ids:
            node_id = f"hospital-{len(hospital_node_ids)}"
            hospital_node_ids[name] = node_id
            graph.nodes.append(GraphNode(id=node_id, type="hospital", label=name))
        return hospital_node_ids[name]

    allergies = db.query(Allergy).filter(Allergy.patient_id == patient_id).all()
    if requesting_hospital_id is not None:
        from app.services.consent import filter_allergies, get_effective_scope

        scope = get_effective_scope(patient_id, requesting_hospital_id, db)
        allergies = filter_allergies(allergies, requesting_hospital_id, scope)

    for e in raw_events(patient_id, db, requesting_hospital_id):
        visit_id = e.id  # already unique, e.g. "visit-3" or "report-2"
        visit_label = f"{'Visit' if e.source == 'hospital' else 'Uploaded report'} at {e.hospital} on {e.visit_date.isoformat()}"
        graph.nodes.append(GraphNode(id=visit_id, type="visit", label=visit_label, date=e.visit_date.isoformat()))
        graph.edges.append(GraphEdge(source=visit_id, target=hospital_node(e.hospital), relation="AT_HOSPITAL"))

        if e.diagnosis:
            diag_id = f"{visit_id}-diagnosis"
            graph.nodes.append(GraphNode(id=diag_id, type="diagnosis", label=e.diagnosis, date=e.visit_date.isoformat()))
            graph.edges.append(GraphEdge(source=visit_id, target=diag_id, relation="HAS_DIAGNOSIS"))

        for i, med in enumerate(parse_medications(e.medications_raw)):
            if not med["name"]:
                continue
            med_id = f"{visit_id}-medication-{i}"
            label = med["name"] + (f" ({med['dose']})" if med["dose"] else "")
            graph.nodes.append(GraphNode(id=med_id, type="medication", label=label, date=e.visit_date.isoformat()))
            graph.edges.append(GraphEdge(source=visit_id, target=med_id, relation="HAS_MEDICATION"))

    for a in allergies:
        allergy_id = f"allergy-{a.id}"
        graph.nodes.append(GraphNode(id=allergy_id, type="allergy", label=a.allergen, date=a.recorded_at.date().isoformat()))
        graph.edges.append(GraphEdge(source=allergy_id, target=hospital_node(a.hospital_name), relation="RECORDED_AT"))

    return graph


def find_first_occurrence(graph: PatientGraph, term: str) -> dict | None:
    """Deterministic lookup: the earliest diagnosis or medication node whose
    label contains `term` (case-insensitive substring match - no fuzzy
    matching, no LLM). Returns None rather than guessing if nothing matches."""
    term_lower = term.strip().lower()
    if not term_lower:
        return None

    candidates = [
        n for n in graph.nodes
        if n.type in ("diagnosis", "medication", "allergy") and term_lower in n.label.lower() and n.date
    ]
    if not candidates:
        return None

    earliest = min(candidates, key=lambda n: n.date)
    hospital = _hospital_for_node(graph, earliest)
    return {"label": earliest.label, "type": earliest.type, "date": earliest.date, "hospital": hospital}


def find_events_between(graph: PatientGraph, start: date_type, end: date_type) -> list[dict]:
    """All diagnosis/medication/allergy nodes recorded within [start, end], in
    date order - a direct, non-generative answer to "what happened between X
    and Y"."""
    results = []
    for n in graph.nodes:
        if n.type not in ("diagnosis", "medication", "allergy") or not n.date:
            continue
        node_date = date_type.fromisoformat(n.date)
        if start <= node_date <= end:
            results.append({"label": n.label, "type": n.type, "date": n.date, "hospital": _hospital_for_node(graph, n)})
    results.sort(key=lambda r: r["date"])
    return results


def _hospital_for_node(graph: PatientGraph, node: GraphNode) -> str | None:
    """Walks the edges backward from a diagnosis/medication/allergy node to
    find which hospital it's ultimately attached to."""
    # diagnosis/medication nodes are children of a visit node (edge: visit -> node)
    parent_visit_id = next((e.source for e in graph.edges if e.target == node.id), None)
    if parent_visit_id:
        hospital_id = next((e.target for e in graph.edges if e.source == parent_visit_id and e.relation == "AT_HOSPITAL"), None)
    else:
        # allergy nodes point directly at their hospital
        hospital_id = next((e.target for e in graph.edges if e.source == node.id and e.relation == "RECORDED_AT"), None)
    if not hospital_id:
        return None
    hospital_node_obj = next((n for n in graph.nodes if n.id == hospital_id), None)
    return hospital_node_obj.label if hospital_node_obj else None


def serialize_graph(graph: PatientGraph):
    from app.schemas import PatientGraphOut

    return PatientGraphOut(
        nodes=[{"id": n.id, "type": n.type, "label": n.label, "date": n.date} for n in graph.nodes],
        edges=[{"source": e.source, "target": e.target, "relation": e.relation} for e in graph.edges],
    )
