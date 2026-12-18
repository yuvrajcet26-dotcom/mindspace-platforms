"""Create landing_site_config and public_notices tables for App Admin CMS and Notice Board.

Revision ID: 0007_landing_site_and_notices
Revises: 0006_user_designation
Create Date: 2026-12-18
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0007_landing_site_and_notices"
down_revision = "0006_user_designation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    tables = set(insp.get_table_names())

    if "landing_site_config" not in tables:
        op.create_table(
            "landing_site_config",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("hero_badge", sa.String(200), nullable=False),
            sa.Column("hero_title", sa.String(255), nullable=False),
            sa.Column("hero_tagline", sa.String(255), nullable=False),
            sa.Column("hero_subtitle", sa.Text(), nullable=False),
            sa.Column("about_title", sa.String(200), nullable=False),
            sa.Column("about_description", sa.Text(), nullable=False),
            sa.Column("about_email", sa.String(255), nullable=False),
            sa.Column("about_highlights_json", sa.JSON(), nullable=False),
            sa.Column("contact_title", sa.String(200), nullable=False),
            sa.Column("contact_description", sa.Text(), nullable=False),
            sa.Column("contact_email", sa.String(255), nullable=False),
            sa.Column("contact_phone", sa.String(50), nullable=False),
            sa.Column("helpline_text", sa.String(255), nullable=False),
            sa.Column("updated_by_name", sa.String(150), nullable=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    if "public_notices" not in tables:
        op.create_table(
            "public_notices",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("title", sa.String(200), nullable=False),
            sa.Column("message", sa.Text(), nullable=False),
            sa.Column("category", sa.String(40), nullable=False),
            sa.Column("author_name", sa.String(150), nullable=False),
            sa.Column("is_pinned", sa.Boolean(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    pass
