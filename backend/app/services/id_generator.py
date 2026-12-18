"""Structured MindSpace Application ID, User ID, and Default Password generators."""

from __future__ import annotations

import re
import secrets
from typing import Optional, Tuple

from sqlalchemy.orm import Session

from app.models.organization import Organization, OrganizationMembership
from app.models.user import User


def build_college_slug(org_name: Optional[str]) -> str:
    if not org_name:
        return "MINDSPACE"
    cleaned = re.sub(r"[^A-Za-z0-9]+", "", org_name).upper()
    return (cleaned[:10] or "CAMPUS")


def resolve_mentor_code(db: Session, org: Optional[Organization], department: Optional[str] = None) -> Tuple[str, Optional[str]]:
    """Find an assigned campus mentor/professor in the org and return (mentor_tag, professor_user_id)."""
    if not org:
        return ("M01", None)
    q = (
        db.query(OrganizationMembership, User)
        .join(User, User.id == OrganizationMembership.user_id)
        .filter(
            OrganizationMembership.organization_id == org.id,
            OrganizationMembership.role_in_org.in_(["professor", "counselor", "doctor"]),
            OrganizationMembership.status == "approved",
            User.is_deleted.is_(False),
        )
    )
    rows = q.all()
    if department:
        dept_rows = [(m, u) for m, u in rows if (m.department or "").lower() == department.lower()]
        if dept_rows:
            rows = dept_rows
    if not rows:
        return ("M01", None)
    _m, mentor_user = rows[0]
    first_token = re.sub(r"[^A-Za-z0-9]+", "", mentor_user.full_name.replace("Prof.", "").replace("Dr.", "").strip()).upper()
    tag = (first_token[:6] or "M01")
    return (tag, mentor_user.id)


APP_TEAM_USERNAME_TAGS = {
    "app_admin": "mindspace_admin",
    "doctor": "mindspace_doctor",
    "counselor": "mindspace_counselor",
    "professor": "mindspace_professor",
    "mentor": "mindspace_mentor",
}


def generate_mindspace_credentials(
    db: Session,
    role: str,
    org: Optional[Organization],
    mentor_code: Optional[str] = None,
    custom_username: Optional[str] = None,
    custom_password: Optional[str] = None,
    member_name: Optional[str] = None,
) -> Tuple[str, str, str]:
    """Generate unique (application_id, username, plain_default_password).

    - Application Team (`org is None`): username `<name><seq>@mindspace_<role>` (e.g. `rohan008@mindspace_counselor`)
    - Students under an org: MindSpace_<CollegeSlug>_<MentorID>_<Number>
    - Faculty/Professor/Doctor/Counselor/HOD/Principal: MindSpace_<ROLE>_<CollegeSlug>_<Number>
    """
    college_slug = build_college_slug(org.name if org else None)
    seq = db.query(User).count() + 1

    clean_first = re.sub(r"[^a-zA-Z0-9]+", "", (member_name or "").replace("Prof.", "").replace("Dr.", "").split()[0] if (member_name or "").strip() else "").lower()[:14]

    while True:
        if role == "student" and org is not None:
            m_tag = re.sub(r"[^A-Za-z0-9]+", "", (mentor_code or "M01")).upper()[:8] or "M01"
            app_id = f"MindSpace_{college_slug}_{m_tag}_{seq:03d}"
            default_un = app_id.lower()
        elif org is None:
            role_tag = re.sub(r"[^A-Za-z0-9]+", "", role).upper()
            app_id = f"MindSpace_APP_{role_tag}_{seq:03d}"
            suffix = APP_TEAM_USERNAME_TAGS.get(role, f"mindspace_{role.lower()}")
            prefix = clean_first or role.lower()
            default_un = f"{prefix}{seq:03d}@{suffix}"
        else:
            role_tag = re.sub(r"[^A-Za-z0-9]+", "", role).upper()
            app_id = f"MindSpace_{role_tag}_{college_slug}_{seq:03d}"
            default_un = app_id.lower()

        uname = custom_username.strip().lower() if custom_username and custom_username.strip() else default_un
        conflict = (
            db.query(User)
            .filter((User.application_id == app_id) | (User.username == uname))
            .first()
        )
        if not conflict:
            break
        seq += 1
        custom_username = None

    default_pw = (
        custom_password
        if custom_password and len(custom_password) >= 8
        else f"MindSpace@{secrets.randbelow(9000) + 1000}"
    )
    return (app_id, uname, default_pw)


ROLE_CODE_SUFFIXES = {
    "student": "STU",
    "professor": "PROF",
    "mentor": "MNT",
    "counselor": "COUN",
    "doctor": "DOC",
    "hod": "HOD",
    "principal": "PRIN",
    "org_admin": "ADM",
}


def generate_role_codes(org_code: str) -> dict[str, str]:
    """Generate distinct non-guessable role affiliation codes for an organization."""
    base = (org_code or "MS-ORG").strip().upper()
    return {role: f"{base}-{suffix}-{secrets.token_hex(2).upper()}" for role, suffix in ROLE_CODE_SUFFIXES.items()}


def ensure_org_role_codes(db: Session, org: Organization) -> dict[str, str]:
    """Ensure every affiliated role has a dedicated college code on the organization."""
    current = dict(org.role_codes_json or {})
    changed = False
    base = (org.organization_code or "MS-ORG").strip().upper()
    for role, suffix in ROLE_CODE_SUFFIXES.items():
        if not current.get(role):
            current[role] = f"{base}-{suffix}-{secrets.token_hex(2).upper()}"
            changed = True
    if changed:
        org.role_codes_json = current
        db.flush()
    return current

