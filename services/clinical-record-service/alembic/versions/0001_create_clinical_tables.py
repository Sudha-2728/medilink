"""create patients, encounters, conditions, medication_statements, observations
with row-level security on every tenant-scoped table

Revision ID: 0001
Revises:
Create Date: 2026-08-23
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _enable_rls(table: str, policy: str) -> None:
    op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
    op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
    op.execute(
        f"""
        CREATE POLICY {policy} ON {table}
        USING (tenant_id::text = current_setting('app.current_tenant_id', true))
        WITH CHECK (tenant_id::text = current_setting('app.current_tenant_id', true))
        """
    )


def upgrade() -> None:
    op.create_table(
        "patients",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("identity_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("given_name", sa.String(), nullable=False),
        sa.Column("family_name", sa.String(), nullable=False),
        sa.Column("birth_date", sa.Date(), nullable=True),
        sa.Column("gender", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_patients_tenant_id", "patients", ["tenant_id"])
    op.create_index("ix_patients_identity_user_id", "patients", ["identity_user_id"])

    op.create_table(
        "encounters",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("patient_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(), nullable=False, server_default="finished"),
        sa.Column("encounter_class", sa.String(), nullable=False),
        sa.Column("period_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("period_end", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_encounters_tenant_id", "encounters", ["tenant_id"])
    op.create_index("ix_encounters_patient_id", "encounters", ["patient_id"])

    def provenance_columns():
        return [
            sa.Column("source", sa.String(), nullable=False),
            sa.Column("confidence_score", sa.Float(), nullable=True),
            sa.Column("extracted_by_model", sa.String(), nullable=True),
            sa.Column("verified_by", postgresql.UUID(as_uuid=True), nullable=True),
            sa.Column("hospital_id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        ]

    op.create_table(
        "conditions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("patient_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("encounter_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("code", sa.String(), nullable=False),
        sa.Column("display", sa.String(), nullable=False),
        sa.Column("clinical_status", sa.String(), nullable=False, server_default="active"),
        *provenance_columns(),
        sa.CheckConstraint("source IN ('ai-extracted', 'clinician-verified')", name="ck_conditions_source"),
    )
    op.create_index("ix_conditions_tenant_id", "conditions", ["tenant_id"])
    op.create_index("ix_conditions_patient_id", "conditions", ["patient_id"])

    op.create_table(
        "medication_statements",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("patient_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("encounter_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("code", sa.String(), nullable=False),
        sa.Column("display", sa.String(), nullable=False),
        sa.Column("dosage_text", sa.String(), nullable=True),
        sa.Column("status", sa.String(), nullable=False, server_default="active"),
        *provenance_columns(),
        sa.CheckConstraint("source IN ('ai-extracted', 'clinician-verified')", name="ck_medication_statements_source"),
    )
    op.create_index("ix_medication_statements_tenant_id", "medication_statements", ["tenant_id"])
    op.create_index("ix_medication_statements_patient_id", "medication_statements", ["patient_id"])

    op.create_table(
        "observations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("patient_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("encounter_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("code", sa.String(), nullable=False),
        sa.Column("display", sa.String(), nullable=False),
        sa.Column("value_quantity", sa.Float(), nullable=True),
        sa.Column("value_unit", sa.String(), nullable=True),
        sa.Column("value_string", sa.String(), nullable=True),
        *provenance_columns(),
        sa.CheckConstraint("source IN ('ai-extracted', 'clinician-verified')", name="ck_observations_source"),
    )
    op.create_index("ix_observations_tenant_id", "observations", ["tenant_id"])
    op.create_index("ix_observations_patient_id", "observations", ["patient_id"])

    # --- RLS on every tenant-scoped table, no exceptions. ---
    _enable_rls("patients", "tenant_isolation_patients")
    _enable_rls("encounters", "tenant_isolation_encounters")
    _enable_rls("conditions", "tenant_isolation_conditions")
    _enable_rls("medication_statements", "tenant_isolation_medication_statements")
    _enable_rls("observations", "tenant_isolation_observations")


def downgrade() -> None:
    for table, policy in [
        ("observations", "tenant_isolation_observations"),
        ("medication_statements", "tenant_isolation_medication_statements"),
        ("conditions", "tenant_isolation_conditions"),
        ("encounters", "tenant_isolation_encounters"),
        ("patients", "tenant_isolation_patients"),
    ]:
        op.execute(f"DROP POLICY IF EXISTS {policy} ON {table}")

    op.drop_table("observations")
    op.drop_table("medication_statements")
    op.drop_table("conditions")
    op.drop_table("encounters")
    op.drop_table("patients")
