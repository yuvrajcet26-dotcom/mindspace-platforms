"""Add application_id to users table for MindSpace student and staff IDs.

Revision ID: 0003_application_id
Revises: 0002_rich_profiles_staff
Create Date: 2026-12-17
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0003_application_id"
down_revision = "0002_rich_profiles_staff"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    existing = {c["name"] for c in insp.get_columns("users")}
    if "application_id" not in existing:
        op.add_column("users", sa.Column("application_id", sa.String(120), nullable=True))
    if "is_app_team" not in existing:
        op.add_column("users", sa.Column("is_app_team", sa.Boolean(), nullable=False, server_default=sa.text("0")))
    if "availability_status" not in existing:
        op.add_column("users", sa.Column("availability_status", sa.String(30), nullable=False, server_default="available"))
    lr_cols = {c["name"] for c in insp.get_columns("leave_requests")}
    if "target_authority" not in lr_cols:
        op.add_column("leave_requests", sa.Column("target_authority", sa.String(30), nullable=False, server_default="org_admin"))
    if "reviewer_name" not in lr_cols:
        op.add_column("leave_requests", sa.Column("reviewer_name", sa.String(150), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    existing = {c["name"] for c in insp.get_columns("users")}
    if "application_id" in existing:
        op.drop_column("users", "application_id")
