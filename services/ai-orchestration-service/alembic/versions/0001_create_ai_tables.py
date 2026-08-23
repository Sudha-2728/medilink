"""create prompt_templates, document_type_schemas, system_config (global,
no RLS — system-level config) and extraction_jobs (tenant_id + RLS), seeded
with defaults so the pipeline is usable without any code change.

Revision ID: 0001
Revises:
Create Date: 2026-08-23
"""
import uuid
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "prompt_templates",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("template_text", sa.Text(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_prompt_templates_name", "prompt_templates", ["name"])

    op.create_table(
        "document_type_schemas",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("document_type", sa.String(), nullable=False, unique=True),
        sa.Column("json_schema", postgresql.JSONB(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "system_config",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("config_key", sa.String(), nullable=False, unique=True),
        sa.Column("config_value", postgresql.JSONB(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "extraction_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("patient_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_type", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False, server_default="pending"),
        sa.Column("confidence_threshold_used", sa.Float(), nullable=True),
        sa.Column("extracted_fact_ids", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_extraction_jobs_tenant_id", "extraction_jobs", ["tenant_id"])
    op.create_index("ix_extraction_jobs_document_id", "extraction_jobs", ["document_id"])
    op.create_index("ix_extraction_jobs_patient_id", "extraction_jobs", ["patient_id"])

    # --- RLS only on the tenant-scoped operational table. prompt_templates,
    # document_type_schemas, and system_config are global system-level config
    # shared by every tenant (section 7b) — intentionally not RLS-protected. ---
    op.execute("ALTER TABLE extraction_jobs ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE extraction_jobs FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY tenant_isolation_extraction_jobs ON extraction_jobs
        USING (tenant_id::text = current_setting('app.current_tenant_id', true))
        WITH CHECK (tenant_id::text = current_setting('app.current_tenant_id', true))
        """
    )

    # --- Seed data: the pipeline must be usable out of the box, with every
    # tunable value living in these rows rather than pipeline code. ---
    now = sa.func.now()

    op.execute(
        sa.text(
            "INSERT INTO system_config (id, config_key, config_value, updated_at) "
            "VALUES (:id, 'validation_confidence_threshold', :value, now())"
        ).bindparams(id=str(uuid.uuid4()), value='{"value": 0.75}')
    )

    clinical_note_schema = (
        '{"type": "object", "properties": {"facts": {"type": "array", "items": '
        '{"type": "object", "properties": {"fact_type": {"enum": ["condition", "medication", "observation"]}, '
        '"code": {"type": "string"}, "display": {"type": "string"}}}}, '
        '"confidence_score": {"type": "number"}}}'
    )
    lab_report_schema = (
        '{"type": "object", "properties": {"facts": {"type": "array", "items": '
        '{"type": "object", "properties": {"fact_type": {"const": "observation"}, '
        '"code": {"type": "string"}, "display": {"type": "string"}}}}, '
        '"confidence_score": {"type": "number"}}}'
    )

    op.execute(
        sa.text(
            "INSERT INTO document_type_schemas (id, document_type, json_schema, is_active, created_at) "
            "VALUES (:id, 'clinical_note', :schema, true, now())"
        ).bindparams(id=str(uuid.uuid4()), schema=clinical_note_schema)
    )
    op.execute(
        sa.text(
            "INSERT INTO document_type_schemas (id, document_type, json_schema, is_active, created_at) "
            "VALUES (:id, 'lab_report', :schema, true, now())"
        ).bindparams(id=str(uuid.uuid4()), schema=lab_report_schema)
    )

    default_prompt = (
        "You are a clinical data extraction assistant. Extract structured facts "
        "from the document below as JSON matching this schema: {json_schema}\n\n"
        "Document:\n{document_text}"
    )
    op.execute(
        sa.text(
            "INSERT INTO prompt_templates (id, name, version, template_text, is_active, created_at) "
            "VALUES (:id, 'clinical_note_extraction', 1, :template, true, now())"
        ).bindparams(id=str(uuid.uuid4()), template=default_prompt)
    )
    op.execute(
        sa.text(
            "INSERT INTO prompt_templates (id, name, version, template_text, is_active, created_at) "
            "VALUES (:id, 'lab_report_extraction', 1, :template, true, now())"
        ).bindparams(id=str(uuid.uuid4()), template=default_prompt)
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS tenant_isolation_extraction_jobs ON extraction_jobs")
    op.drop_table("extraction_jobs")
    op.drop_table("system_config")
    op.drop_table("document_type_schemas")
    op.drop_table("prompt_templates")
