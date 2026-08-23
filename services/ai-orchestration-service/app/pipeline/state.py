from typing import TypedDict


class PipelineState(TypedDict, total=False):
    job_id: str
    tenant_id: str
    document_id: str
    patient_id: str
    document_type: str
    document_text: str
    json_schema: dict
    prompt_template: str
    confidence_threshold: float

    facts: list[dict]
    confidence_score: float
    model_name: str

    status: str  # pending | classifying | extracting | validating | needs_review | completed | failed
    error: str | None
    written_fact_ids: list[str]
