"""Organization, membership, and invitation ORM models."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Optional

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.security import utcnow


def _uuid() -> str:
    return str(uuid.uuid4())


class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    org_type: Mapped[str] = mapped_column(String(80), nullable=False)
    institution_email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    contact_person: Mapped[str] = mapped_column(String(150), nullable=False)
    designation: Mapped[str] = mapped_column(String(120), nullable=False)
    official_contact_number: Mapped[str] = mapped_column(String(40), nullable=False)
    address: Mapped[str] = mapped_column(Text, nullable=False)
    country: Mapped[str] = mapped_column(String(100), nullable=False)
    state: Mapped[str] = mapped_column(String(100), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    website: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    logo_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    organization_code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    role_codes_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    sender_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    official_email_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    auto_approve_domain: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    subscription_plan: Mapped[str] = mapped_column(String(60), default="Campus Pro", nullable=False)
    monthly_fee_inr: Mapped[int] = mapped_column(Integer, default=15000, nullable=False)
    payment_status: Mapped[str] = mapped_column(String(30), default="paid", nullable=False)  # paid | pending | trial | overdue
    is_live: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    enabled_modules_json: Mapped[list] = mapped_column(
        JSON,
        default=lambda: ["calmi", "assessments", "mindmates", "counseling", "urgent_care", "surveys"],
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    memberships = relationship("OrganizationMembership", back_populates="organization", cascade="all, delete-orphan")


class OrganizationMembership(Base):
    __tablename__ = "organization_memberships"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    organization_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    role_in_org: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(String(30), index=True, default="pending", nullable=False)
    department: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    mentoring_class: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    org_subrole: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    availability_status: Mapped[str] = mapped_column(String(30), default="available", nullable=False)
    semester_phase: Mapped[str] = mapped_column(String(30), default="start", nullable=False)
    verified_via: Mapped[str] = mapped_column(String(40), default="org_code", nullable=False)
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    organization = relationship("Organization", back_populates="memberships")
    user = relationship("User", back_populates="memberships")


class Invitation(Base):
    __tablename__ = "invitations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    organization_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    invited_by_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    email: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    intended_role: Mapped[str] = mapped_column(String(40), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class LeaveRequest(Base):
    """Leave applications submitted by counselors, doctors, professors, or admins."""

    __tablename__ = "leave_requests"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    organization_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=True
    )
    leave_type: Mapped[str] = mapped_column(String(50), default="Casual Leave", nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), index=True, default="pending", nullable=False)
    target_authority: Mapped[str] = mapped_column(String(30), index=True, default="org_admin", nullable=False)
    is_emergency: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reassigned_to_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    reviewed_by_user_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    reviewer_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class TemporaryDutyAssignment(Base):
    """Temporary organization coverage & daily team planning assignments for App Team counselors & doctors."""

    __tablename__ = "temporary_duty_assignments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    organization_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    assigned_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    assigned_role: Mapped[str] = mapped_column(String(40), default="counselor", nullable=False)
    assigned_by_user_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    reassigned_from_user_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    reason: Mapped[str] = mapped_column(Text, default="No campus counselor available — temporary coverage", nullable=False)
    duty_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    status: Mapped[str] = mapped_column(
        String(40), index=True, default="active", nullable=False
    )  # active | transferred_on_emergency | completed
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
