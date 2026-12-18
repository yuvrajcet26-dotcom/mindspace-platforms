"""Root API v1 router aggregating all MindSpace modules."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.api.v1 import (
    analytics,
    assessments,
    auth,
    calmi,
    community,
    counseling,
    institutional,
    ml,
    organizations,
    site_content,
    users,
)
from app.core.config import get_settings
from app.core.database import get_db
from app.core.email import get_brand_contact, send_email
from app.core.email_templates import build_session_notice_email_html
from app.services.decision_engine import CRISIS_RESOURCES_INDIA_AND_GLOBAL

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(organizations.router)
api_router.include_router(assessments.router)
api_router.include_router(ml.router)
api_router.include_router(calmi.router)
api_router.include_router(analytics.router)
api_router.include_router(counseling.router)
api_router.include_router(community.router)
api_router.include_router(institutional.router)
api_router.include_router(site_content.router)


class ContactSupportRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    topic: str = Field(..., min_length=2, max_length=120)
    message: str = Field(..., min_length=10, max_length=2000)


@api_router.get("/health", tags=["System"])
def health_check():
    settings = get_settings()
    return {
        "status": "ok",
        "app": settings.app_name,
        "environment": settings.environment,
        "database_dialect": "postgresql" if "postgresql" in settings.database_url else "sqlite",
        "calmi_backend": settings.llm_status(),
        "mail_backend": settings.mail_status(),
        "oauth_providers": settings.oauth_provider_status(),
        "all_api_keys_active": settings.all_api_keys_active(),
    }


@api_router.get("/crisis-support", tags=["System"])
def get_crisis_support():
    return CRISIS_RESOURCES_INDIA_AND_GLOBAL


@api_router.post("/contact", tags=["System"], status_code=201)
def submit_contact_inquiry(payload: ContactSupportRequest, db: Session = Depends(get_db)):
    settings = get_settings()
    cfg = site_content.ensure_landing_site_defaults(db)
    recipient = cfg.contact_email or settings.from_email
    brand_sender, brand_phone = get_brand_contact(db)
    contact_html = build_session_notice_email_html(
        heading="📬 New MindSpace Contact Inquiry",
        greeting_name="MindSpace Support Team",
        summary_text=f"A visitor submitted an inquiry via the public Contact form.",
        details=[
            ("From Name", payload.name, False),
            ("Sender Email", str(payload.email), False),
            ("Topic", payload.topic, False),
            ("Message", payload.message, False),
        ],
        sender_email=brand_sender,
        support_phone=brand_phone,
    )
    delivery = send_email(
        db=db,
        to_email=recipient,
        subject=f"📬 [MindSpace Contact] {payload.topic} — {payload.name}",
        body_text=f"From: {payload.name} <{payload.email}>\nTopic: {payload.topic}\n\n{payload.message}",
        body_html=contact_html,
        category="contact_inquiry",
    )
    return {
        "received": True,
        "message": "Thank you for contacting MindSpace. Our support team will follow up shortly.",
        "delivery": delivery,
    }
