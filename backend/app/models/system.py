"""Notifications, consent records, audit logs, announcements, and email outbox models."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.security import utcnow


def _uuid() -> str:
    return str(uuid.uuid4())


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(40), default="wellbeing", nullable=False)
    action_url: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ConsentRecord(Base):
    __tablename__ = "consent_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    consent_type: Mapped[str] = mapped_column(String(80), nullable=False)
    version: Mapped[str] = mapped_column(String(30), default="1.0", nullable=False)
    accepted: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    actor_user_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True
    )
    organization_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="SET NULL"), index=True, nullable=True
    )
    action: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    resource_type: Mapped[str] = mapped_column(String(80), nullable=False)
    resource_id: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    details: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class AnnouncementEvent(Base):
    __tablename__ = "announcements_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    organization_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=True
    )
    author_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    event_type: Mapped[str] = mapped_column(String(40), default="announcement", nullable=False)
    event_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    location_or_link: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class EmailOutbox(Base):
    __tablename__ = "email_outbox"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    recipient_email: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    sender_email: Mapped[str] = mapped_column(String(255), nullable=False)
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    body_text: Mapped[str] = mapped_column(Text, nullable=False)
    body_html: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(40), default="transactional", nullable=False)
    delivery_mode: Mapped[str] = mapped_column(String(30), default="local_outbox", nullable=False)
    delivery_status: Mapped[str] = mapped_column(String(40), default="stored_in_local_outbox", nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class LandingSiteConfig(Base):
    """Public landing page, About Us, Contact Us, and official phone/email editable by App Admins."""

    __tablename__ = "landing_site_config"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default="default")
    hero_badge: Mapped[str] = mapped_column(
        String(200), default="MINDSPACE • Where Technology Meets Emotional Support", nullable=False
    )
    hero_title: Mapped[str] = mapped_column(
        String(255), default="Your Mind Matters. Your Wellbeing Comes First.", nullable=False
    )
    hero_tagline: Mapped[str] = mapped_column(
        String(255), default="Proactive, Stigma-Free Student Mental Wellbeing Ecosystem.", nullable=False
    )
    hero_subtitle: Mapped[str] = mapped_column(
        Text,
        default="A supportive digital space designed to help students understand their emotions, build healthy habits and connect with the right support.",
        nullable=False,
    )
    about_title: Mapped[str] = mapped_column(String(200), default="What is MINDSPACE?", nullable=False)
    about_description: Mapped[str] = mapped_column(
        Text,
        default="College students often navigate exam pressure, sleep disruption, and isolation silently due to stigma or limited counseling availability. MINDSPACE bridges early self-reflection, AI emotional first aid, peer solidarity, and campus counseling in one supportive space.",
        nullable=False,
    )
    about_email: Mapped[str] = mapped_column(String(255), default="work64994@gmail.com", nullable=False)
    about_highlights_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    contact_title: Mapped[str] = mapped_column(String(200), default="Contact MindSpace", nullable=False)
    contact_description: Mapped[str] = mapped_column(
        Text,
        default="Questions about campus onboarding, counselor integration, or accessibility? Send us a note.",
        nullable=False,
    )
    contact_email: Mapped[str] = mapped_column(String(255), default="work64994@gmail.com", nullable=False)
    contact_phone: Mapped[str] = mapped_column(String(50), default="+91 7262039577", nullable=False)
    helpline_text: Mapped[str] = mapped_column(
        String(255), default="24/7 India Helpline: Tele-MANAS 14416", nullable=False
    )
    updated_by_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class PublicNotice(Base):
    """Official MindSpace Notice Board items published by Application Admins for the landing page."""

    __tablename__ = "public_notices"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(40), default="Announcement", nullable=False)
    author_name: Mapped[str] = mapped_column(String(150), default="Yuvraj Patil", nullable=False)
    is_pinned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
