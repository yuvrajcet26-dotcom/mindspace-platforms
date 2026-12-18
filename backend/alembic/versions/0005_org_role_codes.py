"""Add role-specific affiliation codes JSON column to organizations.

Revision ID: 0005_org_role_codes
Revises: 0004_app_admin_ops_and_duties
Create Date: 2026-12-17
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0005_org_role_codes"
down_revision = "0004_app_admin_ops_and_duties"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    existing = {c["name"] for c in insp.get_columns("organizations")}
    if "role_codes_json" not in existing:
        op.add_column("organizations", sa.Column("role_codes_json", sa.JSON(), nullable=False, server_default=sa.text("'{}'")))


def downgrade() -> None:
    pass
