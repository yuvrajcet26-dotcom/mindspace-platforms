"""Security audit logging helper."""

from __future__ import annotations

from typing import Any, Dict, Optional

from sqlalchemy.orm import Session


def record_audit(
    db: Session,
    action: str,
    resource_type: str,
    actor_user_id: Optional[str] = None,
    organization_id: Optional[str] = None,
    resource_id: Optional[str] = None,
    ip_address: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
) -> None:
    """Persist an immutable audit log entry without storing private wellbeing answers."""
    from app.models.system import AuditLog

    log = AuditLog(
        actor_user_id=actor_user_id,
        organization_id=organization_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        ip_address=ip_address,
        details=details or {},
    )
    db.add(log)
    db.commit()
