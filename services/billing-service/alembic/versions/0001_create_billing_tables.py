"""create stripe_customers, usage_records (tenant_id + RLS) and
plan_definitions (global, no RLS — plan tiers are system-level config),
seeded with default plan limits.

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
        "stripe_customers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False, unique=True),
        sa.Column("stripe_customer_id", sa.String(), nullable=False),
        sa.Column("stripe_subscription_id", sa.String(), nullable=True),
        sa.Column("plan_tier", sa.String(), nullable=False, server_default="starter"),
        sa.Column("status", sa.String(), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_stripe_customers_tenant_id", "stripe_customers", ["tenant_id"])

    op.create_table(
        "usage_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("metric_type", sa.String(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("source_service", sa.String(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_usage_records_tenant_id", "usage_records", ["tenant_id"])
    op.create_index("ix_usage_records_metric_type", "usage_records", ["metric_type"])

    op.create_table(
        "plan_definitions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("plan_tier", sa.String(), nullable=False, unique=True),
        sa.Column("limits", postgresql.JSONB(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    _enable_rls("stripe_customers", "tenant_isolation_stripe_customers")
    _enable_rls("usage_records", "tenant_isolation_usage_records")

    # --- Seed default plan tiers so billing is usable without a code change. ---
    op.execute(
        sa.text(
            "INSERT INTO plan_definitions (id, plan_tier, limits, updated_at) "
            "VALUES (:id, 'starter', :limits, now())"
        ).bindparams(id=str(uuid.uuid4()), limits='{"reports_processed_per_month": 50, "requests_per_minute": 60}')
    )
    op.execute(
        sa.text(
            "INSERT INTO plan_definitions (id, plan_tier, limits, updated_at) "
            "VALUES (:id, 'pro', :limits, now())"
        ).bindparams(id=str(uuid.uuid4()), limits='{"reports_processed_per_month": 500, "requests_per_minute": 300}')
    )
    op.execute(
        sa.text(
            "INSERT INTO plan_definitions (id, plan_tier, limits, updated_at) "
            "VALUES (:id, 'enterprise', :limits, now())"
        ).bindparams(id=str(uuid.uuid4()), limits='{"reports_processed_per_month": 100000, "requests_per_minute": 6000}')
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS tenant_isolation_usage_records ON usage_records")
    op.execute("DROP POLICY IF EXISTS tenant_isolation_stripe_customers ON stripe_customers")
    op.drop_table("plan_definitions")
    op.drop_table("usage_records")
    op.drop_table("stripe_customers")
