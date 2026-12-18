"""Add body_html column to email_outbox for rich transactional HTML email previews.

Revision ID: 0008_email_outbox_html
Revises: 0007_landing_site_and_notices
Create Date: 2026-12-18
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0008_email_outbox_html"
down_revision = "0007_landing_site_and_notices"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    if "email_outbox" in insp.get_table_names():
        cols = {c["name"] for c in insp.get_columns("email_outbox")}
        if "body_html" not in cols:
            op.add_column("email_outbox", sa.Column("body_html", sa.Text(), nullable=True))


def downgrade() -> None:
    pass
