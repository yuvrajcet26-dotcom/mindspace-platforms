"""Public Landing Page content, About Us, Contact Us & Notice Board CMS endpoints managed by App Admins."""

from __future__ import annotations

from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.database import get_db
from app.core.security import get_current_user, require_roles, utcnow
from app.models.system import LandingSiteConfig, PublicNotice
from app.models.user import User

router = APIRouter(prefix="/site", tags=["Landing CMS & Notice Board"])

DEFAULT_HIGHLIGHTS = [
    "One-question-at-a-time gentle check-ins",
    "Bilingual English & हिन्दी CALMI guidance",
    "Separate Original Custom Survey tracking",
    "MINDMATES pseudonymous peer support",
    "Private counselor video & chat booking",
    "Strict non-diagnostic, privacy-first design",
]


def ensure_landing_site_defaults(db: Session) -> LandingSiteConfig:
    """Guarantee default LandingSiteConfig row exists with up-to-date contact info."""
    cfg = db.query(LandingSiteConfig).filter(LandingSiteConfig.id == "default").first()
    if not cfg:
        cfg = LandingSiteConfig(
            id="default",
            about_highlights_json=list(DEFAULT_HIGHLIGHTS),
            contact_email="work64994@gmail.com",
            about_email="work64994@gmail.com",
            contact_phone="+91 7262039577",
        )
        db.add(cfg)
        db.commit()
        db.refresh(cfg)
    elif not cfg.about_highlights_json:
        cfg.about_highlights_json = list(DEFAULT_HIGHLIGHTS)
        db.commit()
        db.refresh(cfg)
    return cfg


def _serialize_config(cfg: LandingSiteConfig) -> dict:
    return {
        "hero_badge": cfg.hero_badge,
        "hero_title": cfg.hero_title,
        "hero_tagline": cfg.hero_tagline,
        "hero_subtitle": cfg.hero_subtitle,
        "about_title": cfg.about_title,
        "about_description": cfg.about_description,
        "about_email": cfg.about_email,
        "about_highlights": list(cfg.about_highlights_json or DEFAULT_HIGHLIGHTS),
        "contact_title": cfg.contact_title,
        "contact_description": cfg.contact_description,
        "contact_email": cfg.contact_email,
        "contact_phone": cfg.contact_phone,
        "helpline_text": cfg.helpline_text,
        "updated_by_name": cfg.updated_by_name,
        "updated_at": cfg.updated_at,
    }


def _serialize_notice(n: PublicNotice) -> dict:
    return {
        "id": n.id,
        "title": n.title,
        "message": n.message,
        "category": n.category,
        "author_name": n.author_name,
        "is_pinned": bool(n.is_pinned),
        "is_active": bool(n.is_active),
        "created_at": n.created_at,
    }


class SiteConfigUpdateRequest(BaseModel):
    hero_badge: Optional[str] = Field(default=None, min_length=2, max_length=200)
    hero_title: Optional[str] = Field(default=None, min_length=3, max_length=255)
    hero_tagline: Optional[str] = Field(default=None, min_length=3, max_length=255)
    hero_subtitle: Optional[str] = Field(default=None, min_length=5, max_length=1500)
    about_title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    about_description: Optional[str] = Field(default=None, min_length=10, max_length=3000)
    about_email: Optional[EmailStr] = None
    about_highlights: Optional[List[str]] = None
    contact_title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    contact_description: Optional[str] = Field(default=None, min_length=5, max_length=1500)
    contact_email: Optional[EmailStr] = None
    contact_phone: Optional[str] = Field(default=None, min_length=7, max_length=50)
    helpline_text: Optional[str] = Field(default=None, min_length=5, max_length=255)


class NoticeCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    message: str = Field(..., min_length=5, max_length=2000)
    category: Literal["Announcement", "Event", "Notice", "Urgent"] = "Announcement"
    is_pinned: bool = False
    is_active: bool = True


class NoticeUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=200)
    message: Optional[str] = Field(default=None, min_length=5, max_length=2000)
    category: Optional[Literal["Announcement", "Event", "Notice", "Urgent"]] = None
    is_pinned: Optional[bool] = None
    is_active: Optional[bool] = None


@router.get("/public")
def get_public_site_bundle(db: Session = Depends(get_db)):
    """Public landing page CMS content (Overall/Hero, About Us, Contact Info) & active Notice Board."""
    cfg = ensure_landing_site_defaults(db)
    notices = (
        db.query(PublicNotice)
        .filter(PublicNotice.is_active.is_(True))
        .order_by(PublicNotice.is_pinned.desc(), PublicNotice.created_at.desc())
        .limit(12)
        .all()
    )
    return {
        "config": _serialize_config(cfg),
        "notices": [_serialize_notice(n) for n in notices],
    }


@router.patch("/admin/config")
def update_public_site_config(
    payload: SiteConfigUpdateRequest,
    current_user: User = Depends(require_roles(["app_admin"])),
    db: Session = Depends(get_db),
):
    """Allow Application Admins to edit Overall Landing Page, About Us, Contact Us & Official Email/Phone."""
    cfg = ensure_landing_site_defaults(db)
    for field in (
        "hero_badge",
        "hero_title",
        "hero_tagline",
        "hero_subtitle",
        "about_title",
        "about_description",
        "contact_title",
        "contact_description",
        "contact_phone",
        "helpline_text",
    ):
        val = getattr(payload, field)
        if val is not None:
            setattr(cfg, field, val.strip())

    if payload.about_email is not None:
        cfg.about_email = str(payload.about_email).lower().strip()
    if payload.contact_email is not None:
        cfg.contact_email = str(payload.contact_email).lower().strip()
    if payload.about_highlights is not None:
        cfg.about_highlights_json = [h.strip() for h in payload.about_highlights if h and h.strip()]

    cfg.updated_by_name = current_user.full_name
    cfg.updated_at = utcnow()
    db.commit()
    db.refresh(cfg)
    record_audit(db, "update_landing_site_config", "landing_site_config", actor_user_id=current_user.id, resource_id="default")
    return _serialize_config(cfg)


@router.get("/admin/notices")
def list_all_admin_notices(
    current_user: User = Depends(require_roles(["app_admin"])),
    db: Session = Depends(get_db),
):
    """List all active & draft Notice Board posts for Application Admins."""
    rows = (
        db.query(PublicNotice)
        .order_by(PublicNotice.is_pinned.desc(), PublicNotice.created_at.desc())
        .all()
    )
    return [_serialize_notice(n) for n in rows]


@router.post("/admin/notices", status_code=201)
def create_admin_notice(
    payload: NoticeCreateRequest,
    current_user: User = Depends(require_roles(["app_admin"])),
    db: Session = Depends(get_db),
):
    """Publish a new Notice Board announcement to the Landing Page."""
    notice = PublicNotice(
        title=payload.title.strip(),
        message=payload.message.strip(),
        category=payload.category,
        author_name=current_user.full_name,
        is_pinned=payload.is_pinned,
        is_active=payload.is_active,
    )
    db.add(notice)
    db.commit()
    db.refresh(notice)
    record_audit(db, "publish_public_notice", "public_notice", actor_user_id=current_user.id, resource_id=notice.id)
    return _serialize_notice(notice)


@router.patch("/admin/notices/{notice_id}")
def update_admin_notice(
    notice_id: str,
    payload: NoticeUpdateRequest,
    current_user: User = Depends(require_roles(["app_admin"])),
    db: Session = Depends(get_db),
):
    """Edit or toggle active/pinned status of a Notice Board item."""
    notice = db.query(PublicNotice).filter(PublicNotice.id == notice_id).first()
    if not notice:
        raise HTTPException(status_code=404, detail="Notice not found.")
    if payload.title is not None:
        notice.title = payload.title.strip()
    if payload.message is not None:
        notice.message = payload.message.strip()
    if payload.category is not None:
        notice.category = payload.category
    if payload.is_pinned is not None:
        notice.is_pinned = payload.is_pinned
    if payload.is_active is not None:
        notice.is_active = payload.is_active
    db.commit()
    db.refresh(notice)
    return _serialize_notice(notice)


@router.delete("/admin/notices/{notice_id}")
def delete_admin_notice(
    notice_id: str,
    current_user: User = Depends(require_roles(["app_admin"])),
    db: Session = Depends(get_db),
):
    """Remove a notice permanently from the Landing Page Notice Board."""
    notice = db.query(PublicNotice).filter(PublicNotice.id == notice_id).first()
    if not notice:
        raise HTTPException(status_code=404, detail="Notice not found.")
    db.delete(notice)
    db.commit()
    record_audit(db, "delete_public_notice", "public_notice", actor_user_id=current_user.id, resource_id=notice_id)
    return {"deleted": True, "id": notice_id}
