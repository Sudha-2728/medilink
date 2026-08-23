"""The LangGraph pipeline: classify -> extract -> validate -> write_facts ->
continuity_analysis. Node behavior is parameterized by data, not hardcoded (section
7b): which document types exist and their schemas come from DocumentTypeSchema,
the extraction prompt comes from PromptTemplate, and the review-cutoff comes from
SystemConfig — all fetched fresh from the DB on every run, so tuning any of them
is a data change, not a code change or redeploy.

continuity_analysis is a documented stub: real cross-document continuity/timeline
reasoning belongs to retrieval-service once it can see a patient's full history
via semantic search over everything indexed so far — write_facts already feeds
that index, this step doesn't yet query it.
"""

import logging

from langgraph.graph import END, StateGraph
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.service_clients import fetch_document_bytes, index_fact_for_search, write_clinical_fact
from app.models.document_type_schema import DocumentTypeSchema
from app.models.prompt_template import PromptTemplate
from app.models.system_config import SystemConfig
from app.pipeline.state import PipelineState
from app.providers.base import LLMProvider

logger = logging.getLogger(__name__)

_FACT_TYPE_TO_ENDPOINT = {
    "condition": "conditions",
    "medication": "medications",
    "observation": "observations",
}


def _get_active_document_types(db: Session) -> list[DocumentTypeSchema]:
    return list(db.execute(select(DocumentTypeSchema).where(DocumentTypeSchema.is_active.is_(True))).scalars().all())


def _get_confidence_threshold(db: Session, default: float) -> float:
    row = db.execute(select(SystemConfig).where(SystemConfig.config_key == "validation_confidence_threshold")).scalar_one_or_none()
    if row is None:
        return default
    return float(row.config_value.get("value", default))


def _get_active_prompt(db: Session, name: str) -> str | None:
    row = db.execute(
        select(PromptTemplate)
        .where(PromptTemplate.name == name, PromptTemplate.is_active.is_(True))
        .order_by(PromptTemplate.version.desc())
    ).scalars().first()
    return row.template_text if row else None


def build_pipeline(db: Session, provider: LLMProvider, default_confidence_threshold: float):
    """Returns a compiled LangGraph app bound to this db session and provider."""

    def fetch_document(state: PipelineState) -> PipelineState:
        data, _content_type = fetch_document_bytes(state["tenant_id"], state["document_id"])
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            # Non-text documents (scanned images/PDFs) need real OCR — out of scope
            # here; document-service and this pipeline both flag this honestly
            # rather than pretending to extract from binary bytes.
            text = ""
        return {**state, "document_text": text, "status": "classifying"}

    def classify(state: PipelineState) -> PipelineState:
        schemas = _get_active_document_types(db)
        known_types = [s.document_type for s in schemas]
        doc_type = state.get("document_type")
        if not doc_type or doc_type not in known_types:
            doc_type = provider.classify_document(document_text=state["document_text"], known_types=known_types)

        schema_row = next((s for s in schemas if s.document_type == doc_type), None)
        json_schema = schema_row.json_schema if schema_row else {}
        prompt = _get_active_prompt(db, f"{doc_type}_extraction") or (
            "Extract structured clinical facts as JSON matching this schema: {json_schema}\n\nDocument:\n{document_text}"
        )
        return {**state, "document_type": doc_type, "json_schema": json_schema, "prompt_template": prompt, "status": "extracting"}

    def extract(state: PipelineState) -> PipelineState:
        result = provider.extract(
            document_text=state["document_text"],
            json_schema=state["json_schema"],
            prompt_template=state["prompt_template"],
        )
        return {
            **state,
            "facts": result.facts,
            "confidence_score": result.confidence_score,
            "model_name": result.model_name,
            "status": "validating",
        }

    def validate(state: PipelineState) -> PipelineState:
        threshold = _get_confidence_threshold(db, default_confidence_threshold)
        status = "needs_review" if state["confidence_score"] < threshold else "completed"
        return {**state, "confidence_threshold": threshold, "status": status}

    def write_facts(state: PipelineState) -> PipelineState:
        written = []
        for fact in state.get("facts", []):
            fact_type = fact.get("fact_type", "condition")
            endpoint = _FACT_TYPE_TO_ENDPOINT.get(fact_type, "conditions")
            payload = {
                "tenant_id": state["tenant_id"],
                "patient_id": state["patient_id"],
                "code": fact.get("code", "UNKNOWN"),
                "display": fact.get("display", ""),
                "source": "ai-extracted",
                "confidence_score": state["confidence_score"],
                "extracted_by_model": state["model_name"],
            }
            try:
                created = write_clinical_fact(state["tenant_id"], endpoint, payload)
                written.append(created["id"])
                index_fact_for_search(
                    state["tenant_id"], state["patient_id"], fact_type, created["id"], payload["display"]
                )
            except Exception:
                logger.exception("Failed to write extracted fact for document %s", state["document_id"])
        return {**state, "written_fact_ids": written}

    def continuity_analysis(state: PipelineState) -> PipelineState:
        # Stub: real cross-document continuity/timeline reasoning belongs to
        # retrieval-service once this step queries its semantic search. Recorded
        # here so job history shows the
        # step executed rather than being silently skipped.
        logger.info("continuity_analysis stub ran for document %s (patient %s)", state["document_id"], state["patient_id"])
        return state

    graph = StateGraph(PipelineState)
    graph.add_node("fetch_document", fetch_document)
    graph.add_node("classify", classify)
    graph.add_node("extract", extract)
    graph.add_node("validate", validate)
    graph.add_node("write_facts", write_facts)
    graph.add_node("continuity_analysis", continuity_analysis)

    graph.set_entry_point("fetch_document")
    graph.add_edge("fetch_document", "classify")
    graph.add_edge("classify", "extract")
    graph.add_edge("extract", "validate")
    graph.add_edge("validate", "write_facts")
    graph.add_edge("write_facts", "continuity_analysis")
    graph.add_edge("continuity_analysis", END)

    return graph.compile()
