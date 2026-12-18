"""Add designation column to users table.

Revision ID: 0006_user_designation
Revises: 0005_org_role_codes
Create Date: 2026-12-18
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0006_user_designation"
down_revision = "0005_org_role_codes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    existing = {c["name"] for c in insp.get_columns("users")}
    if "designation" not in existing:
        op.add_column("users", sa.Column("designation", sa.String(120), nullable=True))


def downgrade() -> None:
    pass
