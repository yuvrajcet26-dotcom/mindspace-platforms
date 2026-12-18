"""Transactional email dispatch (SMTP, Resend API, or transparent Local Outbox)."""

from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage
from typing import Dict, Optional

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings

logger = logging.getLogger("mindspace.mail")


def get_brand_contact(db: Session) -> tuple[str, str]:
    """Return configured official email and support phone from LandingSiteConfig or settings."""
    from app.models.system import LandingSiteConfig

    settings = get_settings()
    try:
        cfg = db.query(LandingSiteConfig).filter(LandingSiteConfig.id == "default").first()
        if cfg:
            return (cfg.contact_email or settings.from_email, cfg.contact_phone or "+91 7262039577")
    except Exception:
        pass
    return (settings.from_email, "+91 7262039577")


def send_email(
    db: Session,
    to_email: str,
    subject: str,
    body_text: str,
    body_html: Optional[str] = None,
    category: str = "transactional",
    sender_override: Optional[str] = None,
) -> Dict[str, str]:
    """Send an email via Resend or SMTP, or store in local_outbox when unconfigured."""
    from app.models.system import EmailOutbox

    settings = get_settings()
    from_addr = sender_override or settings.from_email
    status_label = "queued"
    mode = "local_outbox"
    error_message = None

    if settings.resend_api_key:
        mode = "resend"
        try:
            resp = httpx.post(
                "https://api.resend.com/emails",
                headers={"Authorization": f"Bearer {settings.resend_api_key}"},
                json={
                    "from": f"{settings.from_name} <{from_addr}>",
                    "to": [to_email],
                    "subject": subject,
                    "text": body_text,
                    "html": body_html or f"<pre>{body_text}</pre>",
                },
                timeout=10.0,
            )
            if resp.status_code in (200, 201):
                status_label = "sent"
            else:
                status_label = "failed"
                error_message = f"Resend status {resp.status_code}"
        except Exception as exc:  # pragma: no cover - network path
            status_label = "failed"
            error_message = str(exc)
    elif settings.smtp_host and settings.smtp_user and settings.smtp_password:
        mode = "smtp"
        smtp_from = settings.smtp_user if ("@" in settings.smtp_user and ".example" in settings.from_email) else (settings.smtp_user or from_addr)
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = f"{settings.from_name} <{smtp_from}>"
        if from_addr and from_addr.lower() != smtp_from.lower():
            msg["Reply-To"] = from_addr
        msg["To"] = to_email
        msg.set_content(body_text)
        if body_html:
            msg.add_alternative(body_html, subtype="html")
        try:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
                if settings.smtp_use_tls:
                    server.starttls()
                server.login(settings.smtp_user, settings.smtp_password)
                server.send_message(msg)
            status_label = "sent"
        except Exception as exc:  # pragma: no cover - network path
            status_label = "failed"
            error_message = str(exc)
    else:
        status_label = "stored_in_local_outbox"
        logger.info("Mail stored in local outbox for %s (%s)", to_email, subject)

    record = EmailOutbox(
        recipient_email=to_email,
        sender_email=from_addr,
        subject=subject,
        body_text=body_text,
        body_html=body_html,
        category=category,
        delivery_mode=mode,
        delivery_status=status_label,
        error_message=error_message,
    )
    db.add(record)
    db.commit()
    return {
        "mode": mode,
        "status": status_label,
        "outbox_id": record.id,
    }
