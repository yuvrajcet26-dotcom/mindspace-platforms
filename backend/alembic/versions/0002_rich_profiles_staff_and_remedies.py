"""Add rich user profiles, counselor/doctor details, and remedy progress ratings.

Revision ID: 0002_rich_profiles_staff
Revises: 0001_initial_schema
Create Date: 2026-12-17
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0002_rich_profiles_staff"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def _add_column_if_missing(table: str, col: sa.Column) -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    existing = {c["name"] for c in insp.get_columns(table)}
    if col.name not in existing:
        op.add_column(table, col)


def upgrade() -> None:
    _add_column_if_missing("users", sa.Column("date_of_birth", sa.Date(), nullable=True))
    _add_column_if_missing("users", sa.Column("mobile_number", sa.String(40), nullable=True))
    _add_column_if_missing("users", sa.Column("profile_photo_url", sa.Text(), nullable=True))

    _add_column_if_missing(
        "counselor_profiles",
        sa.Column("role_category", sa.String(40), nullable=False, server_default="counselor"),
    )
    _add_column_if_missing(
        "counselor_profiles",
        sa.Column("photo_url", sa.Text(), nullable=False, server_default="/assets/team/counselor_meera.png"),
    )
    _add_column_if_missing(
        "counselor_profiles",
        sa.Column("experience_years", sa.Integer(), nullable=False, server_default="5"),
    )
    _add_column_if_missing(
        "counselor_profiles",
        sa.Column("qualifications", sa.String(255), nullable=False, server_default="M.Phil Counseling Psychology"),
    )
    _add_column_if_missing("counselor_profiles", sa.Column("hospital_or_clinic", sa.String(200), nullable=True))
    _add_column_if_missing(
        "counselor_profiles",
        sa.Column("phone_number", sa.String(40), nullable=False, server_default="+91-9820011223"),
    )
    _add_column_if_missing(
        "counselor_profiles",
        sa.Column("email", sa.String(255), nullable=False, server_default="care@mindspace.edu.example"),
    )
    _add_column_if_missing(
        "counselor_profiles",
        sa.Column("is_platform_team", sa.Boolean(), nullable=False, server_default=sa.text("1")),
    )

    _add_column_if_missing("resource_interactions", sa.Column("mood_feeling_after", sa.String(80), nullable=True))
    _add_column_if_missing("resource_interactions", sa.Column("energy_or_relief_level", sa.String(80), nullable=True))
    _add_column_if_missing("resource_interactions", sa.Column("calmness_percentage", sa.Integer(), nullable=True))

    _add_column_if_missing("organization_memberships", sa.Column("mentoring_class", sa.String(150), nullable=True))
    _add_column_if_missing("organization_memberships", sa.Column("org_subrole", sa.String(100), nullable=True))
    _add_column_if_missing(
        "organization_memberships",
        sa.Column("availability_status", sa.String(30), nullable=False, server_default="available"),
    )
    _add_column_if_missing(
        "counselor_profiles",
        sa.Column("availability_status", sa.String(30), nullable=False, server_default="available"),
    )
    _add_column_if_missing("appointments", sa.Column("external_meet_link", sa.String(512), nullable=True))
    _add_column_if_missing("appointments", sa.Column("meet_link_shared_at", sa.DateTime(timezone=True), nullable=True))

    from app.core.database import Base
    import app.models  # noqa: F401
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    pass
