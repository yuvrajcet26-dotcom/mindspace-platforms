"""ML predictions, anonymized institutional analytics, and daily check-in models."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Optional

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.security import utcnow


def _uuid() -> str:
    return str(uuid.uuid4())


class ModelPrediction(Base):
    __tablename__ = "model_predictions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    assessment_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("assessments.id", ondelete="CASCADE"), index=True, nullable=True
    )
    model_name: Mapped[str] = mapped_column(String(80), nullable=False)
    model_version: Mapped[str] = mapped_column(String(40), default="1.0.0", nullable=False)
    task_type: Mapped[str] = mapped_column(String(40), default="support_routing", nullable=False)
    predicted_level: Mapped[str] = mapped_column(String(40), nullable=False)
    continuous_estimate: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    probabilities_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    xai_contributions_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    recommended_support_level: Mapped[str] = mapped_column(String(40), nullable=False)
    is_diagnostic: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class AggregatedAnalytics(Base):
    __tablename__ = "aggregated_analytics"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    organization_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=True
    )
    period_label: Mapped[str] = mapped_column(String(80), nullable=False)
    semester_phase: Mapped[str] = mapped_column(String(30), nullable=False)  # start | mid | end
    metric_name: Mapped[str] = mapped_column(String(80), nullable=False)
    cohort_size: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    suppressed_for_privacy: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    metrics_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    is_synthetic_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class DailyCheckin(Base):
    __tablename__ = "daily_checkins"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    mood_score: Mapped[int] = mapped_column(Integer, nullable=False)  # 1-5
    energy_score: Mapped[int] = mapped_column(Integer, nullable=False)  # 1-5
    sleep_hours: Mapped[float] = mapped_column(Float, nullable=False)
    study_balance_score: Mapped[int] = mapped_column(Integer, nullable=False)  # 1-5
    encrypted_reflection: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    checkin_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
