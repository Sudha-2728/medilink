"""Patient Intelligence Brief - the flagship feature.

This is deliberately rule-based, not another LLM call: allergy/medication
conflict checking uses a small structured cross-reactivity table, and change
detection is a straightforward diff over the patient's existing timeline. Per
the project's AI-safety rules, this module never diagnoses, prescribes, or
decides anything - it only surfaces observations with evidence attached, and
every finding is labeled as requiring clinician review.

Everything here is computed from data that already exists (Encounter, Report,
Allergy) - no new AI calls, no new external dependencies.
"""

from dataclasses import dataclass, field
from datetime import date, datetime, timezone

from sqlalchemy.orm import Session

from app.models import Allergy, Report, User
from app.services.timeline import raw_events

# Small, explicitly non-exhaustive cross-reactivity table for common allergy
# classes. This is a structured safety net, not a diagnosis - every hit is
# surfaced as "requires clinician verification," never as a fact.
ALLERGY_CROSS_REACTIVITY: dict[str, list[str]] = {
    "penicillin": ["penicillin", "amoxicillin", "ampicillin", "amoxyclav", "augmentin", "piperacillin"],
    "sulfa": ["sulfamethoxazole", "bactrim", "sulfasalazine", "sulfadiazine"],
    "sulfonamide": ["sulfamethoxazole", "bactrim", "sulfasalazine", "sulfadiazine"],
    "aspirin": ["aspirin", "acetylsalicylic"],
    "nsaid": ["ibuprofen", "naproxen", "diclofenac", "aspirin"],
    "cephalosporin": ["cephalexin", "ceftriaxone", "cefuroxime", "cefixime"],
    "statin": ["atorvastatin", "simvastatin", "rosuvastatin"],
}

STALE_RECORD_DAYS = 180  # flagged as a gap, not a diagnosis - just "nothing recent on file"

# Small, explicitly non-exhaustive brand/generic synonym groups, used only to
# catch the same active drug being recorded twice under different names (e.g.
# one hospital charts "Amoxicillin", another charts "Amoxil"). Like the
# allergy table above, this is a structured aid, not authoritative pharmacy
# data - every hit still requires clinician verification.
DRUG_SYNONYM_GROUPS: list[set[str]] = [
    {"paracetamol", "acetaminophen", "tylenol", "crocin", "calpol"},
    {"amoxicillin", "amoxil", "moxatag"},
    {"ibuprofen", "brufen", "advil", "motrin"},
    {"metformin", "glucophage", "fortamet"},
    {"atorvastatin", "lipitor"},
    {"aspirin", "acetylsalicylic acid", "disprin", "ecosprin"},
    {"omeprazole", "prilosec", "losec"},
]


@dataclass
class EvidenceRef:
    label: str
    hospital: str
    date: str
    timelineEventId: str | None = None


@dataclass
class RecentChange:
    type: str  # "new_medication" | "dose_change" | "new_diagnosis"
    description: str
    evidence: list[EvidenceRef] = field(default_factory=list)


@dataclass
class PotentialConcern:
    type: str  # "allergy_conflict"
    description: str
    evidence: list[EvidenceRef] = field(default_factory=list)
    status: str = "Requires clinician verification"


@dataclass
class InformationGap:
    description: str


@dataclass
class PatientBrief:
    diagnoses: list[str]
    currentMedications: list[dict]
    allergies: list[dict]
    recentVisitsCount: int
    hospitalsInvolved: list[str]
    recentChanges: list[RecentChange]
    potentialConcerns: list[PotentialConcern]
    informationGaps: list[InformationGap]
    generatedAt: str


def _evidence_from_event(e, label: str) -> EvidenceRef:
    return EvidenceRef(label=label, hospital=e.hospital, date=e.visit_date.isoformat(), timelineEventId=e.id)


def _detect_medication_changes(events) -> list[RecentChange]:
    """For each drug, look at how its dose/frequency changed across events
    (oldest -> newest) and report only the most recent transition - that's
    what "what changed" means to a clinician, not the full history."""
    from app.utils import parse_medications

    history: dict[str, list[tuple]] = {}  # drug name -> [(event, dose, frequency)]
    for e in events:
        for med in parse_medications(e.medications_raw):
            if not med["name"]:
                continue
            key = med["name"].lower()
            history.setdefault(key, []).append((e, med["dose"], med["frequency"], med["name"]))

    changes: list[RecentChange] = []
    for key, occurrences in history.items():
        if len(occurrences) == 1:
            e, dose, freq, name = occurrences[0]
            changes.append(
                RecentChange(
                    type="new_medication",
                    description=f"{name}{f' ({dose})' if dose else ''} recorded.",
                    evidence=[_evidence_from_event(e, f"{name} prescribed")],
                )
            )
            continue

        first, last = occurrences[0], occurrences[-1]
        if (first[1], first[2]) != (last[1], last[2]):
            name = last[3]
            old_desc = f"{first[1]}" + (f" {first[2]}" if first[2] else "") or "unspecified dose"
            new_desc = f"{last[1]}" + (f" {last[2]}" if last[2] else "") or "unspecified dose"
            changes.append(
                RecentChange(
                    type="dose_change",
                    description=f"{name}: {old_desc} → {new_desc}",
                    evidence=[
                        _evidence_from_event(first[0], f"{name} — earlier dose"),
                        _evidence_from_event(last[0], f"{name} — latest dose"),
                    ],
                )
            )
    return changes


def _detect_new_diagnoses(events, window: int = 2) -> list[RecentChange]:
    """Surfaces the most recently recorded diagnoses (not a full history dump -
    that's what the Timeline tab is for)."""
    diagnosed_events = [e for e in events if e.diagnosis]
    changes = []
    for e in diagnosed_events[-window:]:
        changes.append(
            RecentChange(
                type="new_diagnosis",
                description=f"{e.diagnosis} documented.",
                evidence=[_evidence_from_event(e, e.diagnosis)],
            )
        )
    return changes


def _detect_allergy_conflicts(allergies: list[Allergy], events) -> list[PotentialConcern]:
    from app.utils import parse_medications

    concerns = []
    for allergy in allergies:
        allergen = allergy.allergen.strip().lower()
        watch_terms = {allergen} | set(ALLERGY_CROSS_REACTIVITY.get(allergen, []))

        for e in events:
            for med in parse_medications(e.medications_raw):
                med_name = (med["name"] or "").lower()
                if not med_name:
                    continue
                if any(term in med_name or med_name in term for term in watch_terms):
                    concerns.append(
                        PotentialConcern(
                            type="allergy_conflict",
                            description=(
                                f"Potential conflict: {allergy.allergen} allergy on file, "
                                f"and {med['name']} appears in a medication record."
                            ),
                            evidence=[
                                EvidenceRef(
                                    label=f"{allergy.allergen} allergy",
                                    hospital=allergy.hospital_name,
                                    date=allergy.recorded_at.date().isoformat(),
                                ),
                                _evidence_from_event(e, f"{med['name']} prescribed"),
                            ],
                        )
                    )
    return concerns


def _detect_cross_hospital_dose_contradictions(events) -> list[PotentialConcern]:
    """Different from a "dose change" in Recent Changes: that's a single
    source's chart evolving over time, which is normal. This looks for a
    *disagreement between hospitals* - two different hospitals each have a
    record for the same drug, but the doses don't match. That's a genuine
    reconciliation problem, not just a titration history, so it's surfaced as
    a concern rather than a neutral change."""
    from app.utils import parse_medications

    by_drug: dict[str, list[tuple]] = {}  # drug name -> [(event, dose, freq, display_name)]
    for e in events:
        for med in parse_medications(e.medications_raw):
            if not med["name"]:
                continue
            by_drug.setdefault(med["name"].lower(), []).append((e, med["dose"], med["frequency"], med["name"]))

    concerns = []
    for key, occurrences in by_drug.items():
        by_hospital: dict[str, tuple] = {}
        for e, dose, freq, name in occurrences:
            # keep only this hospital's most recent record of the drug for the comparison
            existing = by_hospital.get(e.hospital)
            if existing is None or e.visit_date >= existing[0].visit_date:
                by_hospital[e.hospital] = (e, dose, freq, name)

        if len(by_hospital) < 2:
            continue
        distinct_doses = {v[1] for v in by_hospital.values() if v[1]}
        if len(distinct_doses) <= 1:
            continue  # all hospitals agree

        name = next(iter(by_hospital.values()))[3]
        evidence = [
            _evidence_from_event(e, f"{name} — {dose or 'dose unspecified'}")
            for hospital, (e, dose, freq, _) in by_hospital.items()
        ]
        concerns.append(
            PotentialConcern(
                type="medication_contradiction",
                description=(
                    f"Conflicting information for {name}: hospitals report different doses "
                    f"({', '.join(sorted(d for d in distinct_doses if d))})."
                ),
                evidence=evidence,
            )
        )
    return concerns


def _detect_duplicate_medications(events) -> list[PotentialConcern]:
    """Flags the same active drug appearing under two different brand/generic
    names in current records - a classic source of accidental double-dosing
    when hospitals don't share a formulary."""
    from app.utils import parse_medications

    seen: dict[str, list[tuple]] = {}  # canonical name -> [(event, recorded_name)]
    for e in events:
        for med in parse_medications(e.medications_raw):
            name = (med["name"] or "").strip().lower()
            if not name:
                continue
            seen.setdefault(name, []).append((e, med["name"]))

    concerns = []
    for group in DRUG_SYNONYM_GROUPS:
        present = {name: occ for name, occ in seen.items() if name in group}
        if len(present) < 2:
            continue
        latest_per_name = {name: max(occ, key=lambda o: o[0].visit_date) for name, occ in present.items()}
        display_names = sorted({o[1] for o in latest_per_name.values()})
        concerns.append(
            PotentialConcern(
                type="duplicate_medication",
                description=(
                    f"Possible duplicate medication: {' and '.join(display_names)} both appear in current "
                    f"records and may be the same active drug under different names."
                ),
                evidence=[_evidence_from_event(e, f"{recorded_name} prescribed") for e, recorded_name in latest_per_name.values()],
            )
        )
    return concerns


def _detect_information_gaps(events, reports_count: int, diagnoses: list[str]) -> list[InformationGap]:
    gaps = []
    if diagnoses and reports_count == 0:
        gaps.append(InformationGap("No uploaded reports have been analyzed for this patient in MediLink records."))

    if events:
        latest = max(e.visit_date for e in events)
        days_since = (date.today() - latest).days
        if days_since > STALE_RECORD_DAYS:
            gaps.append(
                InformationGap(
                    f"No visit or report found in MediLink records for {days_since} days "
                    f"(last recorded activity: {latest.isoformat()})."
                )
            )
    else:
        gaps.append(InformationGap("No hospital visits or analyzed reports found in MediLink records."))

    return gaps


def serialize_patient_brief(brief: PatientBrief):
    from app.schemas import (
        AllergyOut,
        EvidenceRefOut,
        InformationGapOut,
        PatientBriefOut,
        PotentialConcernOut,
        RecentChangeOut,
    )

    def evidence(items):
        return [EvidenceRefOut(label=e.label, hospital=e.hospital, date=e.date, timelineEventId=e.timelineEventId) for e in items]

    return PatientBriefOut(
        diagnoses=brief.diagnoses,
        currentMedications=brief.currentMedications,
        allergies=[AllergyOut(**a) for a in brief.allergies],
        recentVisitsCount=brief.recentVisitsCount,
        hospitalsInvolved=brief.hospitalsInvolved,
        recentChanges=[
            RecentChangeOut(type=c.type, description=c.description, evidence=evidence(c.evidence)) for c in brief.recentChanges
        ],
        potentialConcerns=[
            PotentialConcernOut(type=c.type, description=c.description, evidence=evidence(c.evidence), status=c.status)
            for c in brief.potentialConcerns
        ],
        informationGaps=[InformationGapOut(description=g.description) for g in brief.informationGaps],
        generatedAt=brief.generatedAt,
    )


def build_patient_brief(patient_id: int, db: Session, requesting_hospital_id: int | None = None) -> PatientBrief:
    events = raw_events(patient_id, db, requesting_hospital_id)
    allergies = db.query(Allergy).filter(Allergy.patient_id == patient_id).all()
    if requesting_hospital_id is not None:
        from app.services.consent import filter_allergies, get_effective_scope

        scope = get_effective_scope(patient_id, requesting_hospital_id, db)
        allergies = filter_allergies(allergies, requesting_hospital_id, scope)
        reports_count = len({e.id for e in events if e.source == "report"})
    else:
        reports_count = db.query(Report).filter(Report.patient_id == patient_id, Report.analysis_status == "done").count()

    from app.services.timeline import collect_diagnoses_and_current_medications

    diagnoses, medications = collect_diagnoses_and_current_medications(patient_id, db, requesting_hospital_id)

    recent_changes = _detect_medication_changes(events) + _detect_new_diagnoses(events)
    potential_concerns = (
        _detect_allergy_conflicts(allergies, events)
        + _detect_cross_hospital_dose_contradictions(events)
        + _detect_duplicate_medications(events)
    )
    information_gaps = _detect_information_gaps(events, reports_count, diagnoses)

    hospitals_involved = sorted({e.hospital for e in events})

    return PatientBrief(
        diagnoses=diagnoses,
        currentMedications=medications,
        allergies=[{"allergen": a.allergen, "hospital": a.hospital_name, "recordedAt": a.recorded_at.isoformat()} for a in allergies],
        recentVisitsCount=len(events),
        hospitalsInvolved=hospitals_involved,
        recentChanges=recent_changes,
        potentialConcerns=potential_concerns,
        informationGaps=information_gaps,
        generatedAt=datetime.now(timezone.utc).isoformat(),
    )
