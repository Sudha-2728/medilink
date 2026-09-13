"""Evidence-grounded question answering over one patient's record.

This is deliberately NOT a vector database. A single patient's MediLink
history is a few dozen structured events at most - encounters, reports,
allergies - not a document corpus that needs approximate nearest-neighbor
search. Standing up embeddings/a vector store for that would be the kind of
technology-for-its-own-sake this project's rules explicitly warn against.

Instead this is "structured retrieval + grounded generation":
  1. Retrieve  - pull every event already in the patient's timeline (the same
                 data the Intelligence Brief uses) and number each one [E1..En].
  2. Generate  - ask Gemini to answer strictly from those numbered snippets,
                 citing evidence IDs, and to say so explicitly if it can't.
  3. Verify    - reject any citation ID the model invented that wasn't in the
                 evidence we actually sent it, and refuse to present an answer
                 as grounded unless it cited real evidence. This is the
                 hallucination-verification layer: cheap, structural, and
                 doesn't require a second LLM call to "fact-check" the first.

Like the rest of MediLink's AI features, this never writes to the medical
record and never issues a diagnosis or treatment instruction - it answers
questions about what's already on file.
"""

import json
import re
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models import Allergy
from app.services.extraction import call_gemini, parse_json_response
from app.services.timeline import raw_events

ANSWER_PROMPT = """You are answering a clinician's question about a single patient, \
using ONLY the numbered evidence snippets below. Each snippet is a real record \
already stored in the system.

Rules:
- Use ONLY information present in the snippets. Do not use outside medical knowledge.
- Do not diagnose, prescribe, or recommend treatment. You are summarizing records, not \
practicing medicine.
- Every factual sentence in your answer must cite the snippet(s) it came from, e.g. "[E2]".
- If the snippets don't contain enough information to answer, set "sufficientEvidence" \
to false and explain what's missing in "answer" - do not guess or fill gaps.

Evidence snippets:
{evidence_block}

Question: {question}

Respond as strict JSON, no other text:
{{
  "answer": "your answer, with [E#] citations inline",
  "citedEvidenceIds": ["E1", "E3"],
  "sufficientEvidence": true
}}"""


@dataclass
class EvidenceSnippet:
    id: str
    label: str
    hospital: str
    date: str
    timelineEventId: str | None


@dataclass
class RagAnswer:
    answer: str
    evidence: list[EvidenceSnippet]
    grounded: bool
    warning: str | None = None


def _build_evidence(patient_id: int, db: Session, requesting_hospital_id: int | None = None) -> list[EvidenceSnippet]:
    snippets: list[EvidenceSnippet] = []
    n = 1

    allergies = db.query(Allergy).filter(Allergy.patient_id == patient_id).all()
    if requesting_hospital_id is not None:
        from app.services.consent import filter_allergies, get_effective_scope

        scope = get_effective_scope(patient_id, requesting_hospital_id, db)
        allergies = filter_allergies(allergies, requesting_hospital_id, scope)

    for e in raw_events(patient_id, db, requesting_hospital_id):
        parts = [f"Hospital: {e.hospital}", f"Date: {e.visit_date.isoformat()}"]
        if e.diagnosis:
            parts.append(f"Diagnosis: {e.diagnosis}")
        if e.medications_raw:
            parts.append(f"Medications: {e.medications_raw.replace(chr(10), '; ')}")
        if e.details:
            parts.append(f"Notes: {e.details}")
        snippets.append(
            EvidenceSnippet(id=f"E{n}", label=" | ".join(parts), hospital=e.hospital, date=e.visit_date.isoformat(), timelineEventId=e.id)
        )
        n += 1

    for a in allergies:
        snippets.append(
            EvidenceSnippet(
                id=f"E{n}",
                label=f"Hospital: {a.hospital_name} | Date: {a.recorded_at.date().isoformat()} | Allergy: {a.allergen}",
                hospital=a.hospital_name,
                date=a.recorded_at.date().isoformat(),
                timelineEventId=None,
            )
        )
        n += 1

    return snippets


def answer_patient_question(
    patient_id: int, question: str, db: Session, api_key: str, requesting_hospital_id: int | None = None
) -> RagAnswer:
    evidence = _build_evidence(patient_id, db, requesting_hospital_id)

    if not evidence:
        return RagAnswer(
            answer="Insufficient evidence in the available patient records - no visits, reports, or allergies are on file yet.",
            evidence=[],
            grounded=False,
        )

    evidence_block = "\n".join(f"[{s.id}] {s.label}" for s in evidence)
    prompt = ANSWER_PROMPT.format(evidence_block=evidence_block, question=question.strip())

    response, error = call_gemini([prompt], api_key)
    if error:
        return RagAnswer(answer=f"Could not generate an answer: {error}", evidence=[], grounded=False, warning=error)

    try:
        data = parse_json_response(response.text)
    except json.JSONDecodeError:
        return RagAnswer(
            answer="The AI response could not be parsed. Please try rephrasing the question.",
            evidence=[],
            grounded=False,
            warning="Malformed AI response",
        )

    raw_answer = (data.get("answer") or "").strip()
    cited_ids = [c for c in (data.get("citedEvidenceIds") or []) if isinstance(c, str)]
    sufficient = bool(data.get("sufficientEvidence", False))

    valid_ids = {s.id for s in evidence}
    # Hallucination check: drop any citation the model invented that doesn't
    # correspond to evidence we actually sent it.
    verified_ids = [c for c in cited_ids if c in valid_ids]
    fabricated_ids = [c for c in cited_ids if c not in valid_ids]

    cited_in_text = set(re.findall(r"\[E\d+\]", raw_answer))
    text_cites_valid_evidence = any(cid.strip("[]") in valid_ids for cid in cited_in_text)

    if not sufficient:
        return RagAnswer(
            answer=raw_answer or "Insufficient evidence in the available patient records to answer this question.",
            evidence=[],
            grounded=False,
        )

    if not verified_ids and not text_cites_valid_evidence:
        # The model claimed sufficient evidence but cited nothing we can verify -
        # refuse to present this as a grounded answer rather than trust it blindly.
        return RagAnswer(
            answer="The AI produced an answer but it could not be verified against the patient's records, so it is not shown. Please try rephrasing the question.",
            evidence=[],
            grounded=False,
            warning="Answer claimed sufficient evidence but cited no verifiable records.",
        )

    cited_snippets = [s for s in evidence if s.id in verified_ids or f"[{s.id}]" in cited_in_text]
    warning = f"The AI cited {len(fabricated_ids)} evidence reference(s) that could not be verified and they were removed." if fabricated_ids else None

    return RagAnswer(answer=raw_answer, evidence=cited_snippets or evidence[: min(3, len(evidence))], grounded=True, warning=warning)


def serialize_rag_answer(result: RagAnswer):
    from app.schemas import RagAnswerOut, RagEvidenceOut

    return RagAnswerOut(
        answer=result.answer,
        evidence=[
            RagEvidenceOut(id=s.id, label=s.label, hospital=s.hospital, date=s.date, timelineEventId=s.timelineEventId)
            for s in result.evidence
        ],
        grounded=result.grounded,
        warning=result.warning,
    )
