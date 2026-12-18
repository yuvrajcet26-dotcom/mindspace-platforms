"""Counselor profiles, appointment scheduling, and online counseling chat."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.security import utcnow


def _uuid() -> str:
    return str(uuid.uuid4())


class CounselorProfile(Base):
    __tablename__ = "counselor_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True
    )
    organization_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="SET NULL"), index=True, nullable=True
    )
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    role_category: Mapped[str] = mapped_column(String(40), default="counselor", nullable=False)  # counselor | doctor | desk_mentor
    photo_url: Mapped[str] = mapped_column(Text, default="/assets/team/counselor_meera.png", nullable=False)
    experience_years: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    qualifications: Mapped[str] = mapped_column(String(255), default="M.Phil Counseling Psychology", nullable=False)
    hospital_or_clinic: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    phone_number: Mapped[str] = mapped_column(String(40), default="+91-9820011223", nullable=False)
    email: Mapped[str] = mapped_column(String(255), default="care@mindspace.edu.example", nullable=False)
    is_platform_team: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    bio: Mapped[str] = mapped_column(Text, nullable=False)
    specializations_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    languages_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    appointment_types_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    availability_slots_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    rating: Mapped[float] = mapped_column(Float, default=4.8, nullable=False)
    is_accepting: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    availability_status: Mapped[str] = mapped_column(String(30), default="available", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Appointment(Base):
    __tablename__ = "appointments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    student_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    counselor_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("counselor_profiles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    organization_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="SET NULL"), index=True, nullable=True
    )
    appointment_type: Mapped[str] = mapped_column(String(30), default="video", nullable=False)
    scheduled_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    scheduled_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(30), index=True, default="confirmed", nullable=False)
    meeting_link: Mapped[str] = mapped_column(String(255), nullable=False)
    external_meet_link: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    meet_link_shared_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    encrypted_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    urgency_level: Mapped[str] = mapped_column(String(30), default="standard", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class CounselingSessionMessage(Base):
    __tablename__ = "counseling_session_messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    appointment_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("appointments.id", ondelete="CASCADE"), index=True, nullable=False
    )
    sender_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    encrypted_message: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class UrgentRequest(Base):
    """5-minute SLA urgent care request routing across campus and platform counselors/doctors."""

    __tablename__ = "urgent_requests"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    student_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    organization_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="SET NULL"), index=True, nullable=True
    )
    requested_role: Mapped[str] = mapped_column(String(40), default="counselor", nullable=False)  # doctor | counselor | desk_mentor
    target_counselor_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    assigned_counselor_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    escalated_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="dispatched", nullable=False)
    response_sla_minutes: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    due_by: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    attended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
