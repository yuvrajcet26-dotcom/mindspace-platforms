"""Transactional email dispatch (HTTPS Gmail Bridge, Brevo API, Resend API, SMTP, or Local Outbox)."""

from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage
from typing import Dict, Optional, Tuple

import httpx
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings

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


def _send_via_webhook(
    settings: Settings,
    to_email: str,
    from_addr: str,
    subject: str,
    body_text: str,
    html_body: str,
) -> Tuple[str, Optional[str]]:
    """Dispatch email via HTTPS Google Apps Script Gmail Bridge (follow_redirects=True)."""
    try:
        resp = httpx.post(
            settings.mail_webhook_url.strip(),
            json={
                "secret": settings.mail_webhook_secret,
                "to": to_email,
                "reply_to": from_addr,
                "sender_name": settings.from_name,
                "subject": subject,
                "body_text": body_text,
                "body_html": html_body,
            },
            follow_redirects=True,
            timeout=15.0,
        )
        if resp.status_code not in (200, 201):
            return ("failed", f"Mail bridge HTTP {resp.status_code}")
        try:
            data = resp.json()
            if isinstance(data, dict) and data.get("ok") is False:
                return ("failed", str(data.get("error") or "Mail bridge rejected request"))
        except Exception:
            pass
        return ("sent", None)
    except Exception as exc:  # pragma: no cover - network path
        return ("failed", str(exc))


def _send_via_brevo(
    settings: Settings,
    to_email: str,
    from_addr: str,
    subject: str,
    body_text: str,
    html_body: str,
) -> Tuple[str, Optional[str]]:
    """Dispatch email via Brevo HTTPS transactional API (port 443)."""
    try:
        resp = httpx.post(
            "https://api.brevo.com/v3/smtp/email",
            headers={
                "api-key": settings.brevo_api_key.strip(),
                "Content-Type": "application/json",
            },
            json={
                "sender": {"name": settings.from_name, "email": settings.from_email},
                "replyTo": {"email": from_addr},
                "to": [{"email": to_email}],
                "subject": subject,
                "textContent": body_text,
                "htmlContent": html_body,
            },
            timeout=10.0,
        )
        if resp.status_code in (200, 201, 202):
            return ("sent", None)
        return ("failed", f"Brevo status {resp.status_code}")
    except Exception as exc:  # pragma: no cover - network path
        return ("failed", str(exc))


def _send_via_resend(
    settings: Settings,
    to_email: str,
    from_addr: str,
    subject: str,
    body_text: str,
    html_body: str,
) -> Tuple[str, Optional[str]]:
    """Dispatch email via Resend HTTPS API (port 443)."""
    try:
        resp = httpx.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {settings.resend_api_key.strip()}"},
            json={
                "from": f"{settings.from_name} <{from_addr}>",
                "to": [to_email],
                "subject": subject,
                "text": body_text,
                "html": html_body,
            },
            timeout=10.0,
        )
        if resp.status_code in (200, 201):
            return ("sent", None)
        return ("failed", f"Resend status {resp.status_code}")
    except Exception as exc:  # pragma: no cover - network path
        return ("failed", str(exc))


def _send_via_smtp(
    settings: Settings,
    to_email: str,
    from_addr: str,
    subject: str,
    body_text: str,
    body_html: Optional[str],
) -> Tuple[str, Optional[str]]:
    """Dispatch email via SMTP STARTTLS (port 587)."""
    smtp_from = (
        settings.smtp_user
        if ("@" in settings.smtp_user and ".example" in settings.from_email)
        else (settings.smtp_user or from_addr)
    )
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
        return ("sent", None)
    except Exception as exc:  # pragma: no cover - network path
        return ("failed", str(exc))


def send_email(
    db: Session,
    to_email: str,
    subject: str,
    body_text: str,
    body_html: Optional[str] = None,
    category: str = "transactional",
    sender_override: Optional[str] = None,
) -> Dict[str, Optional[str]]:
    """Send an email over HTTPS (Gmail Bridge / Brevo / Resend), SMTP, or local_outbox."""
    from app.models.system import EmailOutbox

    settings = get_settings()
    from_addr = sender_override or settings.from_email
    html_payload = body_html or f"<pre>{body_text}</pre>"
    mode = "local_outbox"
    status_label = "stored_in_local_outbox"
    error_message: Optional[str] = None

    if settings.mail_webhook_url:
        mode = "gmail_https_bridge"
        status_label, error_message = _send_via_webhook(
            settings, to_email, from_addr, subject, body_text, html_payload
        )
    elif settings.brevo_api_key:
        mode = "brevo"
        status_label, error_message = _send_via_brevo(
            settings, to_email, from_addr, subject, body_text, html_payload
        )
    elif settings.resend_api_key:
        mode = "resend"
        status_label, error_message = _send_via_resend(
            settings, to_email, from_addr, subject, body_text, html_payload
        )
    elif settings.smtp_host and settings.smtp_user and settings.smtp_password:
        mode = "smtp"
        status_label, error_message = _send_via_smtp(
            settings, to_email, from_addr, subject, body_text, body_html
        )
    else:
        logger.info("Mail stored in local outbox for %s (%s)", to_email, subject)

    if status_label == "failed":
        logger.error("Email delivery via %s to %s failed: %s", mode, to_email, error_message)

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
        "error": error_message,
    }
