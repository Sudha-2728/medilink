"""enable pgvector, create clinical_chunks with row-level security

Revision ID: 0001
Revises:
Create Date: 2026-08-23
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

EMBEDDING_DIMENSIONS = 384


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "clinical_chunks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("patient_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_service", sa.String(), nullable=False),
        sa.Column("resource_type", sa.String(), nullable=False),
        sa.Column("resource_id", sa.String(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("embedding", Vector(EMBEDDING_DIMENSIONS), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_clinical_chunks_tenant_id", "clinical_chunks", ["tenant_id"])
    op.create_index("ix_clinical_chunks_patient_id", "clinical_chunks", ["patient_id"])

    # Cosine-distance ANN index. ivfflat requires at least a few rows to train
    # well in production; harmless (just an unoptimized index) on an empty/small
    # dev table.
    op.execute(
        "CREATE INDEX ix_clinical_chunks_embedding_cosine ON clinical_chunks "
        "USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)"
    )

    # --- RLS, no exceptions — semantic search must be exactly as tenant-isolated
    # as a direct structured read. ---
    op.execute("ALTER TABLE clinical_chunks ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE clinical_chunks FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY tenant_isolation_clinical_chunks ON clinical_chunks
        USING (tenant_id::text = current_setting('app.current_tenant_id', true))
        WITH CHECK (tenant_id::text = current_setting('app.current_tenant_id', true))
        """
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS tenant_isolation_clinical_chunks ON clinical_chunks")
    op.drop_table("clinical_chunks")
