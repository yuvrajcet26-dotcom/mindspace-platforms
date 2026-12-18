"""Assessment, 3-session check-in, and separate custom survey ORM models."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.security import utcnow


def _uuid() -> str:
    return str(uuid.uuid4())


class Assessment(Base):
    """Tracks an assessment cycle (MindSpace PHQ/GAD-informed, Custom Survey, or Standard Ref)."""

    __tablename__ = "assessments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    organization_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="SET NULL"), index=True, nullable=True
    )
    track: Mapped[str] = mapped_column(String(50), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="in_progress", nullable=False)
    current_session_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    current_question_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    semester_phase: Mapped[str] = mapped_column(String(30), default="mid", nullable=False)

    # Operational routing level (LOW | MODERATE | HIGH_SAFETY_CONCERN) - never a clinical diagnosis
    support_level: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    safety_flagged: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class AssessmentSession(Base):
    """Tracks the three short check-in sessions so students can pause and resume safely."""

    __tablename__ = "assessment_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    assessment_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("assessments.id", ondelete="CASCADE"), index=True, nullable=False
    )
    session_number: Mapped[int] = mapped_column(Integer, nullable=False)
    session_title: Mapped[str] = mapped_column(String(150), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="not_started", nullable=False)
    current_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class AssessmentQuestion(Base):
    """Question bank storing separate tracks without conflating custom survey with PHQ/GAD."""

    __tablename__ = "assessment_questions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    track: Mapped[str] = mapped_column(String(50), index=True, nullable=False)
    instrument: Mapped[str] = mapped_column(String(50), nullable=False)
    session_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    domain: Mapped[str] = mapped_column(String(80), nullable=False)
    scenario_en: Mapped[str] = mapped_column(Text, default="", nullable=False)
    scenario_hi: Mapped[str] = mapped_column(Text, default="", nullable=False)
    prompt_en: Mapped[str] = mapped_column(Text, nullable=False)
    prompt_hi: Mapped[str] = mapped_column(Text, default="", nullable=False)
    choices_json: Mapped[list] = mapped_column(JSON, nullable=False)
    is_safety_question: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    recall_period: Mapped[str] = mapped_column(String(80), default="The past two weeks", nullable=False)


class AssessmentResponse(Base):
    """Private individual question responses for PHQ-9/GAD-7-informed and standard reference checks."""

    __tablename__ = "assessment_responses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    assessment_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("assessments.id", ondelete="CASCADE"), index=True, nullable=False
    )
    session_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("assessment_sessions.id", ondelete="CASCADE"), nullable=True
    )
    question_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("assessment_questions.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    choice_value: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    choice_label: Mapped[str] = mapped_column(String(120), default="Skipped", nullable=False)
    skipped: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    safety_triggered: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    encrypted_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    answered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class CustomSurveyResponse(Base):
    """Strictly separate storage for the Original Google Form ('Let's Talk Mental Health') answers."""

    __tablename__ = "custom_survey_responses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    organization_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="SET NULL"), index=True, nullable=True
    )
    cycle_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    survey_title: Mapped[str] = mapped_column(
        String(200), default="Let's Talk Mental Health: MindSpace Custom Wellbeing Survey", nullable=False
    )
    question_id: Mapped[str] = mapped_column(String(64), nullable=False)
    question_number: Mapped[int] = mapped_column(Integer, nullable=False)
    choice_value: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    choice_label: Mapped[str] = mapped_column(String(120), default="Skipped", nullable=False)
    skipped: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    safety_triggered: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    encrypted_reflection: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    consent_accepted: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    answered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
