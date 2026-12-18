"""Add organization billing/live status, enabled modules, emergency leave, and temporary duty roster.

Revision ID: 0004_app_admin_ops_and_duties
Revises: 0003_application_id
Create Date: 2026-12-17
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0004_app_admin_ops_and_duties"
down_revision = "0003_application_id"
branch_labels = None
depends_on = None


def _add_if_missing(table: str, col: sa.Column) -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    existing = {c["name"] for c in insp.get_columns(table)}
    if col.name not in existing:
        op.add_column(table, col)


def upgrade() -> None:
    _add_if_missing("organizations", sa.Column("subscription_plan", sa.String(60), nullable=False, server_default="Campus Pro"))
    _add_if_missing("organizations", sa.Column("monthly_fee_inr", sa.Integer(), nullable=False, server_default="15000"))
    _add_if_missing("organizations", sa.Column("payment_status", sa.String(30), nullable=False, server_default="paid"))
    _add_if_missing("organizations", sa.Column("is_live", sa.Boolean(), nullable=False, server_default=sa.text("1")))
    _add_if_missing(
        "organizations",
        sa.Column(
            "enabled_modules_json",
            sa.JSON(),
            nullable=False,
            server_default='["calmi","assessments","mindmates","counseling","urgent_care","surveys"]',
        ),
    )
    _add_if_missing("leave_requests", sa.Column("is_emergency", sa.Boolean(), nullable=False, server_default=sa.text("0")))
    _add_if_missing("leave_requests", sa.Column("reassigned_to_name", sa.String(150), nullable=True))

    bind = op.get_bind()
    insp = sa.inspect(bind)
    if "temporary_duty_assignments" not in insp.get_table_names():
        op.create_table(
            "temporary_duty_assignments",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("organization_id", sa.String(36), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
            sa.Column("assigned_user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("assigned_role", sa.String(40), nullable=False, server_default="counselor"),
            sa.Column("assigned_by_user_id", sa.String(36), nullable=True),
            sa.Column("reassigned_from_user_id", sa.String(36), nullable=True),
            sa.Column("reason", sa.Text(), nullable=False),
            sa.Column("duty_date", sa.Date(), nullable=False),
            sa.Column("status", sa.String(40), nullable=False, server_default="active"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    pass
