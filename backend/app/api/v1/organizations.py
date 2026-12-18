"""Organization administration, invitations, approvals, role management, and settings."""

from __future__ import annotations

from datetime import date, timedelta
from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field, model_validator
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.config import get_settings
from app.core.database import get_db
from app.core.email import get_brand_contact, send_email
from app.core.email_templates import (
    build_action_link_email_html,
    build_org_registration_email_html,
    build_welcome_credentials_email_html,
)
from app.core.security import (
    generate_secure_token,
    get_current_user,
    hash_password,
    hash_token,
    require_roles,
    utcnow,
)
from app.models.assessment import Assessment
from app.models.chat import ChatMessage
from app.models.community import CommunityPost, ResourceInteraction
from app.models.counseling import Appointment, CounselorProfile, UrgentRequest
from app.models.organization import (
    Invitation,
    LeaveRequest,
    Organization,
    OrganizationMembership,
    TemporaryDutyAssignment,
)
from app.models.institutional import StudentAssignment
from app.models.system import AuditLog, Notification
from app.models.user import User
from app.services.id_generator import ensure_org_role_codes, generate_mindspace_credentials, resolve_mentor_code

router = APIRouter(prefix="/organizations", tags=["Organizations"])


def _get_admin_org(db: Session, user: User) -> Organization:
    membership = (
        db.query(OrganizationMembership)
        .filter(
            OrganizationMembership.user_id == user.id,
            OrganizationMembership.role_in_org == "org_admin",
            OrganizationMembership.status == "approved",
        )
        .first()
    )
    if not membership:
        raise HTTPException(status_code=403, detail="Approved organization administrator membership required.")
    org = db.query(Organization).filter(Organization.id == membership.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found.")
    return org


def _get_member_org(db: Session, user: User) -> Organization:
    membership = (
        db.query(OrganizationMembership)
        .filter(
            OrganizationMembership.user_id == user.id,
            OrganizationMembership.status == "approved",
        )
        .order_by(OrganizationMembership.joined_at.desc())
        .first()
    )
    if not membership:
        raise HTTPException(status_code=403, detail="Approved organization membership required.")
    org = db.query(Organization).filter(Organization.id == membership.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found.")
    return org


class InvitationCreateRequest(BaseModel):
    email: EmailStr
    intended_role: Literal["student", "professor", "mentor", "counselor", "doctor", "hod", "principal"]
    department: Optional[str] = Field(default="General", max_length=120)


class MembershipDecisionRequest(BaseModel):
    status: Literal["approved", "rejected", "suspended"]
    role_in_org: Optional[Literal["student", "professor", "mentor", "counselor", "doctor", "hod", "principal"]] = None


class OrgSettingsUpdateRequest(BaseModel):
    sender_email: Optional[EmailStr] = None
    website: Optional[str] = Field(default=None, max_length=255)
    logo_url: Optional[str] = Field(default=None, max_length=512)
    auto_approve_domain: Optional[bool] = None
    official_contact_number: Optional[str] = Field(default=None, max_length=40)


class OrgBroadcastRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=180)
    message: str = Field(..., min_length=5, max_length=1000)
    target_role: Literal["all", "student", "professor", "counselor", "doctor", "hod", "principal"] = "all"


class OrgStaffCreateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    username: Optional[str] = Field(default=None, min_length=3, max_length=60, pattern=r"^[a-zA-Z0-9_.-]+$")
    email: EmailStr
    password: Optional[str] = Field(default=None, min_length=8, max_length=128)
    role: Literal["professor", "mentor", "counselor", "doctor", "hod", "principal", "org_admin", "student"]
    photo_url: Optional[str] = Field(default=None, description="Mandatory for faculty, counselors, doctors, HODs, and principals; optional for students.")
    phone_number: str = Field(default="+91-98200-00001", min_length=5, max_length=40)
    department: str = Field(default="Computer Engineering", min_length=2, max_length=120)
    mentoring_class: Optional[str] = Field(default=None, max_length=150)
    org_subrole: Optional[str] = Field(default=None, max_length=100)
    experience_years: int = Field(default=5, ge=0, le=60)
    qualifications: str = Field(default="M.Phil / PhD / MD", max_length=255)
    bio: str = Field(default="Dedicated campus student support specialist.", max_length=1200)
    specializations: List[str] = Field(default_factory=lambda: ["Academic Stress", "Student Support"])
    languages: List[str] = Field(default_factory=lambda: ["English", "Hindi"])

    @model_validator(mode="before")
    @classmethod
    def _sanitize_staff_inputs(cls, raw):
        if isinstance(raw, dict):
            data = dict(raw)
            if isinstance(data.get("full_name"), str):
                data["full_name"] = data["full_name"].strip()
            if isinstance(data.get("email"), str):
                data["email"] = data["email"].strip().lower()
            raw_un = str(data.get("username") or "").strip()
            if not raw_un:
                data["username"] = None
            else:
                import re
                uname = raw_un.lower().replace(" ", "_")
                uname = re.sub(r"[^a-zA-Z0-9_.-]", "_", uname)
                data["username"] = uname
            raw_pw = str(data.get("password") or "")
            if not raw_pw.strip():
                data["password"] = None
            if not str(data.get("photo_url") or "").strip():
                data["photo_url"] = None
            if not str(data.get("phone_number") or "").strip():
                data["phone_number"] = "+91-98200-00001"
            else:
                data["phone_number"] = str(data["phone_number"]).strip()
            if not str(data.get("department") or "").strip():
                data["department"] = "Computer Engineering"
            if not str(data.get("qualifications") or "").strip():
                data["qualifications"] = "M.Phil / PhD / MD"
            if not str(data.get("bio") or "").strip():
                data["bio"] = "Dedicated campus student support specialist."
            if data.get("experience_years") in ("", None):
                data["experience_years"] = 5
            return data
        return raw

    @model_validator(mode="after")
    def _validate_photo_by_role(self) -> "OrgStaffCreateRequest":
        if self.role in {"professor", "counselor", "doctor", "hod", "principal"}:
            if not (self.photo_url and len(self.photo_url.strip()) >= 5):
                raise ValueError(f"Profile photo is mandatory when creating a {self.role}.")
        return self


class AvailabilityUpdateRequest(BaseModel):
    availability_status: Literal["available", "lunch_break", "tea_break", "on_leave", "not_available"]


class LeaveCreateRequest(BaseModel):
    leave_type: str = Field(default="Casual Leave", max_length=50)
    start_date: date
    end_date: date
    reason: str = Field(..., min_length=5, max_length=1000)
    is_emergency: bool = False


class LeaveDecisionRequest(BaseModel):
    status: Literal["approved", "rejected"]


class AppAdminOrgUpdateRequest(BaseModel):
    is_live: Optional[bool] = None
    payment_status: Optional[Literal["paid", "pending", "trial", "overdue"]] = None
    subscription_plan: Optional[str] = Field(default=None, max_length=60)
    monthly_fee_inr: Optional[int] = Field(default=None, ge=0, le=500000)
    enabled_modules: Optional[List[str]] = None


class DutyAssignRequest(BaseModel):
    organization_id: str
    assigned_user_id: Optional[str] = None
    reason: str = Field(
        default="Temporary Application Team coverage (no campus counselor currently available)",
        max_length=500,
    )
    duty_date: Optional[date] = None


class DutyReassignRequest(BaseModel):
    new_user_id: Optional[str] = None
    reason: Optional[str] = Field(default=None, max_length=500)


APP_TEAM_ROLES = Literal["app_admin", "counselor", "doctor", "professor", "mentor"]


class AppTeamMemberCreateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    designation: str = Field(default="Application Support Member", min_length=2, max_length=120)
    email: EmailStr
    role: APP_TEAM_ROLES = "counselor"
    mobile_number: Optional[str] = Field(default="+91-98200-00001", max_length=40)
    photo_url: Optional[str] = None
    password: Optional[str] = Field(default=None, min_length=8, max_length=128)
    username: Optional[str] = Field(default=None, min_length=3, max_length=80, pattern=r"^[a-zA-Z0-9_.@-]+$")

    @model_validator(mode="before")
    @classmethod
    def _clean_team_inputs(cls, raw):
        if isinstance(raw, dict):
            data = dict(raw)
            if isinstance(data.get("email"), str):
                data["email"] = data["email"].strip().lower()
            if isinstance(data.get("full_name"), str):
                data["full_name"] = data["full_name"].strip()
            if isinstance(data.get("designation"), str) and not data["designation"].strip():
                data["designation"] = "Application Support Member"
            if not str(data.get("password") or "").strip():
                data["password"] = None
            if not str(data.get("username") or "").strip():
                data["username"] = None
            if not str(data.get("photo_url") or "").strip():
                data["photo_url"] = None
            return data
        return raw


class AppTeamMemberUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    designation: Optional[str] = Field(default=None, min_length=2, max_length=120)
    username: Optional[str] = Field(default=None, min_length=3, max_length=80, pattern=r"^[a-zA-Z0-9_.@-]+$")
    email: Optional[EmailStr] = None
    role: Optional[APP_TEAM_ROLES] = None
    mobile_number: Optional[str] = Field(default=None, max_length=40)
    profile_photo_url: Optional[str] = None
    availability_status: Optional[Literal["available", "lunch_break", "tea_break", "on_leave", "not_available"]] = None
    is_active: Optional[bool] = None
    new_password: Optional[str] = Field(default=None, min_length=8, max_length=128)

    @model_validator(mode="before")
    @classmethod
    def _clean_team_update(cls, raw):
        if isinstance(raw, dict):
            data = dict(raw)
            if not str(data.get("new_password") or "").strip():
                data["new_password"] = None
            if isinstance(data.get("email"), str):
                data["email"] = data["email"].strip().lower()
            if isinstance(data.get("username"), str) and not data["username"].strip():
                data["username"] = None
            return data
        return raw


@router.get("/public")
def list_public_organizations(db: Session = Depends(get_db)):
    """Public directory of registered organizations so students can select their organization during signup."""
    orgs = (
        db.query(Organization)
        .filter(Organization.id != "org-platform-mindspace")
        .order_by(Organization.name.asc())
        .all()
    )
    return [
        {
            "id": o.id,
            "name": o.name,
            "org_type": o.org_type,
            "city": o.city,
            "state": o.state,
            "country": o.country,
            "logo_url": o.logo_url,
        }
        for o in orgs
    ]


@router.get("/public/team")
def list_public_application_team(db: Session = Depends(get_db)):
    """Live public directory of active MindSpace Application & Support Team members for the Landing Page."""
    members = (
        db.query(User)
        .filter(
            User.is_app_team.is_(True),
            User.is_active.is_(True),
            User.is_deleted.is_(False),
        )
        .order_by(User.created_at.asc())
        .all()
    )
    return [
        {
            "user_id": u.id,
            "full_name": u.full_name,
            "designation": u.designation
            or ("Primary Administration Owner" if u.id == "user-app-yuvraj" else u.role.replace("_", " ").title()),
            "role": u.role,
            "is_primary_owner": u.id == "user-app-yuvraj",
            "profile_photo_url": u.profile_photo_url or "/assets/team/counselor_meera.png",
            "availability_status": u.availability_status or "available",
        }
        for u in members
    ]


@router.get("/my")
def get_my_organization(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    membership = (
        db.query(OrganizationMembership)
        .filter(OrganizationMembership.user_id == current_user.id)
        .order_by(OrganizationMembership.joined_at.desc())
        .first()
    )
    if not membership:
        raise HTTPException(status_code=404, detail="No organization membership found.")
    org = db.query(Organization).filter(Organization.id == membership.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found.")
    role_codes = ensure_org_role_codes(db, org)
    db.commit()
    return {
        "id": org.id,
        "name": org.name,
        "org_type": org.org_type,
        "institution_email": org.institution_email,
        "contact_person": org.contact_person,
        "designation": org.designation,
        "official_contact_number": org.official_contact_number,
        "address": org.address,
        "country": org.country,
        "state": org.state,
        "city": org.city,
        "website": org.website,
        "logo_url": org.logo_url,
        "organization_code": org.organization_code,
        "role_codes": role_codes if current_user.role in {"org_admin", "app_admin"} else None,
        "my_role_code": role_codes.get(membership.role_in_org),
        "sender_email": org.sender_email,
        "official_email_verified": org.official_email_verified,
        "auto_approve_domain": org.auto_approve_domain,
        "my_role": membership.role_in_org,
        "my_status": membership.status,
    }


@router.post("/role-codes/email")
def email_organization_role_codes(
    current_user: User = Depends(require_roles(["org_admin"])),
    db: Session = Depends(get_db),
):
    """Email all role-specific college codes to the Organization Admin's official email."""
    org = _get_admin_org(db, current_user)
    role_codes = ensure_org_role_codes(db, org)
    db.commit()
    brand_sender, brand_phone = get_brand_contact(db)
    codes_html = build_org_registration_email_html(
        contact_person=org.contact_person,
        org_name=org.name,
        org_code=org.organization_code,
        role_codes=role_codes,
        include_congrats=False,
        sender_email=org.sender_email or brand_sender,
        support_phone=brand_phone,
    )
    delivery = send_email(
        db=db,
        to_email=org.institution_email,
        subject=f"🏫 {org.name} — MindSpace Role-Specific College Codes",
        body_text=(
            f"Hello {org.contact_person},\n\n"
            f"Here are the official MindSpace role-specific affiliation codes for {org.name}:\n"
            f"General Organization Code: {org.organization_code}\n"
            + "\n".join(f"- {r.replace('_', ' ').title()} Code ({r}): {code}" for r, code in role_codes.items())
            + "\n\nShare each role's code only with members authorized for that role."
        ),
        body_html=codes_html,
        category="organization_role_codes",
        sender_override=org.sender_email,
    )
    return {"sent": True, "institution_email": org.institution_email, "role_codes": role_codes, "delivery": delivery}


@router.patch("/settings")
def update_organization_settings(
    payload: OrgSettingsUpdateRequest,
    current_user: User = Depends(require_roles(["org_admin"])),
    db: Session = Depends(get_db),
):
    org = _get_admin_org(db, current_user)
    if payload.sender_email is not None:
        org.sender_email = str(payload.sender_email).lower()
    if payload.website is not None:
        org.website = payload.website
    if payload.logo_url is not None:
        org.logo_url = payload.logo_url
    if payload.auto_approve_domain is not None:
        org.auto_approve_domain = payload.auto_approve_domain
    if payload.official_contact_number is not None:
        org.official_contact_number = payload.official_contact_number
    db.commit()
    db.refresh(org)
    record_audit(db, "update_org_settings", "organization", actor_user_id=current_user.id, organization_id=org.id, resource_id=org.id)
    return {"message": "Organization settings saved.", "sender_email": org.sender_email, "auto_approve_domain": org.auto_approve_domain}


@router.get("/members")
def list_organization_members(
    current_user: User = Depends(require_roles(["org_admin"])),
    db: Session = Depends(get_db),
):
    """List member accounts metadata (strictly excluding private assessments or chat transcripts)."""
    org = _get_admin_org(db, current_user)
    rows = (
        db.query(OrganizationMembership, User)
        .join(User, User.id == OrganizationMembership.user_id)
        .filter(OrganizationMembership.organization_id == org.id, User.is_deleted.is_(False))
        .order_by(OrganizationMembership.joined_at.desc())
        .all()
    )
    return [
        {
            "membership_id": m.id,
            "user_id": u.id,
            "full_name": u.full_name,
            "email": u.email,
            "application_id": u.application_id or u.username,
            "role_in_org": m.role_in_org,
            "status": m.status,
            "department": m.department,
            "mentoring_class": m.mentoring_class,
            "org_subrole": m.org_subrole,
            "verified_via": m.verified_via,
            "email_verified": u.email_verified,
            "joined_at": m.joined_at,
        }
        for m, u in rows
    ]


@router.patch("/members/{membership_id}")
def update_membership(
    membership_id: str,
    payload: MembershipDecisionRequest,
    current_user: User = Depends(require_roles(["org_admin"])),
    db: Session = Depends(get_db),
):
    org = _get_admin_org(db, current_user)
    m = (
        db.query(OrganizationMembership)
        .filter(OrganizationMembership.id == membership_id, OrganizationMembership.organization_id == org.id)
        .first()
    )
    if not m:
        raise HTTPException(status_code=404, detail="Membership record not found.")
    if m.role_in_org == "org_admin" and m.user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot suspend or demote your own administrator seat.")

    m.status = payload.status
    user = db.query(User).filter(User.id == m.user_id).first()
    if user:
        user.is_active = payload.status == "approved"
        cp_row = db.query(CounselorProfile).filter(CounselorProfile.user_id == user.id).first()
        if cp_row:
            cp_row.is_accepting = payload.status == "approved"
        if payload.role_in_org and m.role_in_org != "org_admin":
            m.role_in_org = payload.role_in_org
            user.role = payload.role_in_org
            if payload.role_in_org in {"counselor", "doctor"}:
                has_cp = db.query(CounselorProfile).filter(CounselorProfile.user_id == user.id).first()
                if not has_cp:
                    from datetime import timedelta as td
                    now = utcnow().replace(minute=0, second=0, microsecond=0)
                    db.add(
                        CounselorProfile(
                            user_id=user.id,
                            organization_id=org.id,
                            full_name=user.full_name,
                            title=f"{payload.role_in_org.title()} — {org.name}",
                            role_category="doctor" if payload.role_in_org == "doctor" else "counselor",
                            photo_url=user.profile_photo_url or "/assets/team/counselor_meera.png",
                            experience_years=4,
                            qualifications="Certified Specialist",
                            hospital_or_clinic=org.name,
                            phone_number=user.mobile_number or "+91-9820011223",
                            email=user.email,
                            is_platform_team=False,
                            availability_status="available",
                            bio=f"Supporting students at {org.name}.",
                            specializations_json=["Academic Stress", "Wellbeing"],
                            languages_json=["English", "Hindi"],
                            appointment_types_json=["video", "chat", "in_person"],
                            availability_slots_json=[(now + td(days=1, hours=2)).isoformat()],
                        )
                    )
        db.add(
            Notification(
                user_id=user.id,
                title=f"Organization Membership {payload.status.title()}",
                message=f"Your membership at {org.name} is now {payload.status}.",
                category="organization",
                action_url="/dashboard",
            )
        )
    db.commit()
    record_audit(
        db,
        "update_membership",
        "organization_membership",
        actor_user_id=current_user.id,
        organization_id=org.id,
        resource_id=m.id,
        details={"status": m.status, "role_in_org": m.role_in_org},
    )
    return {"membership_id": m.id, "status": m.status, "role_in_org": m.role_in_org}


@router.delete("/members/{membership_id}")
def delete_organization_member(
    membership_id: str,
    current_user: User = Depends(require_roles(["org_admin"])),
    db: Session = Depends(get_db),
):
    """Permanently remove a member from the organization and hide their counselor/doctor listing."""
    org = _get_admin_org(db, current_user)
    m = (
        db.query(OrganizationMembership)
        .filter(OrganizationMembership.id == membership_id, OrganizationMembership.organization_id == org.id)
        .first()
    )
    if not m:
        raise HTTPException(status_code=404, detail="Membership record not found.")
    if m.user_id == current_user.id or m.role_in_org == "org_admin":
        raise HTTPException(status_code=400, detail="Cannot delete an Organization Admin seat here.")

    user = db.query(User).filter(User.id == m.user_id).first()
    if user:
        user.is_deleted = True
        user.is_active = False
        cp_row = db.query(CounselorProfile).filter(CounselorProfile.user_id == user.id).first()
        if cp_row:
            cp_row.is_accepting = False
    db.delete(m)
    db.commit()
    record_audit(
        db,
        "delete_organization_member",
        "organization_membership",
        actor_user_id=current_user.id,
        organization_id=org.id,
        resource_id=membership_id,
    )
    return {"deleted": True, "membership_id": membership_id}


@router.get("/invitations")
def list_invitations(
    current_user: User = Depends(require_roles(["org_admin"])),
    db: Session = Depends(get_db),
):
    org = _get_admin_org(db, current_user)
    rows = (
        db.query(Invitation)
        .filter(Invitation.organization_id == org.id)
        .order_by(Invitation.created_at.desc())
        .all()
    )
    return [
        {
            "id": i.id,
            "email": i.email,
            "intended_role": i.intended_role,
            "status": i.status,
            "expires_at": i.expires_at,
            "created_at": i.created_at,
        }
        for i in rows
    ]


@router.post("/invitations", status_code=201)
def create_invitation(
    payload: InvitationCreateRequest,
    current_user: User = Depends(require_roles(["org_admin"])),
    db: Session = Depends(get_db),
):
    org = _get_admin_org(db, current_user)
    settings = get_settings()
    raw_token = generate_secure_token(24)
    invite = Invitation(
        organization_id=org.id,
        invited_by_user_id=current_user.id,
        email=payload.email.lower().strip(),
        intended_role=payload.intended_role,
        token_hash=hash_token(raw_token),
        status="pending",
        expires_at=utcnow() + timedelta(days=7),
    )
    db.add(invite)
    db.commit()
    db.refresh(invite)

    join_url = f"{settings.frontend_url}/register?mode=member&token={raw_token}&role={payload.intended_role}"
    brand_sender, brand_phone = get_brand_contact(db)
    invite_html = build_action_link_email_html(
        heading=f"💌 You're Invited to {org.name} on MindSpace!",
        full_name="Member",
        intro_text=f"{org.name} has invited you to join MindSpace as a {payload.intended_role.replace('_', ' ').title()}.",
        button_label="Accept Invitation & Register →",
        action_url=join_url,
        token_label="Organization Code",
        token_value=org.organization_code,
        expiry_note="Invitation valid for 7 days",
        sender_email=org.sender_email or brand_sender,
        support_phone=brand_phone,
    )
    delivery = send_email(
        db=db,
        to_email=invite.email,
        subject=f"💌 You're invited to join {org.name} on MindSpace",
        body_text=(
            f"Hello,\n\n"
            f"{org.name} has invited you to join MindSpace as a {payload.intended_role}.\n"
            f"Accept your invitation here:\n{join_url}\n\n"
            f"Invitation token: {raw_token}\n"
            f"Organization code: {org.organization_code}"
        ),
        body_html=invite_html,
        category="organization_invitation",
        sender_override=org.sender_email,
    )
    record_audit(
        db,
        "create_invitation",
        "invitation",
        actor_user_id=current_user.id,
        organization_id=org.id,
        resource_id=invite.id,
        details={"email": invite.email, "role": invite.intended_role},
    )
    return {
        "id": invite.id,
        "email": invite.email,
        "intended_role": invite.intended_role,
        "invitation_token": raw_token,
        "delivery": delivery,
    }


@router.post("/notifications/broadcast")
def broadcast_notification(
    payload: OrgBroadcastRequest,
    current_user: User = Depends(require_roles(["org_admin"])),
    db: Session = Depends(get_db),
):
    org = _get_admin_org(db, current_user)
    q = db.query(OrganizationMembership).filter(
        OrganizationMembership.organization_id == org.id,
        OrganizationMembership.status == "approved",
    )
    if payload.target_role != "all":
        q = q.filter(OrganizationMembership.role_in_org == payload.target_role)
    members = q.all()
    for m in members:
        db.add(
            Notification(
                user_id=m.user_id,
                title=payload.title,
                message=payload.message,
                category="organization_announcement",
                action_url="/dashboard",
            )
        )
    db.commit()
    record_audit(
        db,
        "broadcast_notification",
        "notification",
        actor_user_id=current_user.id,
        organization_id=org.id,
        details={"recipients": len(members), "target_role": payload.target_role},
    )
    return {"sent_count": len(members)}


@router.get("/audit-logs")
def get_org_audit_logs(
    current_user: User = Depends(require_roles(["org_admin"])),
    db: Session = Depends(get_db),
):
    org = _get_admin_org(db, current_user)
    rows = (
        db.query(AuditLog)
        .filter(AuditLog.organization_id == org.id)
        .order_by(AuditLog.created_at.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": r.id,
            "action": r.action,
            "resource_type": r.resource_type,
            "details": r.details,
            "created_at": r.created_at,
        }
        for r in rows
    ]


ROLE_CREATION_MATRIX = {
    "org_admin": {"principal", "hod", "professor", "mentor", "counselor", "doctor", "student", "org_admin"},
    "principal": {"hod", "professor", "mentor", "counselor", "doctor"},
    "hod": {"professor", "mentor", "doctor", "counselor"},
    "professor": {"student"},
    "mentor": {"student"},
}


@router.post("/staff", status_code=201)
def add_organization_staff(
    payload: OrgStaffCreateRequest,
    current_user: User = Depends(require_roles(["org_admin", "principal", "hod", "professor", "mentor"])),
    db: Session = Depends(get_db),
):
    """Hierarchical member creation: Admin->Principal/Authorities, Principal->HODs, HOD->Professors/Doctors, Professor->Students."""
    import secrets
    from datetime import timedelta as td

    allowed_targets = ROLE_CREATION_MATRIX.get(current_user.role, set())
    if payload.role not in allowed_targets:
        raise HTTPException(
            status_code=403,
            detail=f"Role '{current_user.role}' cannot directly create '{payload.role}'. Allowed targets: {', '.join(sorted(allowed_targets))}.",
        )

    org = _get_admin_org(db, current_user) if current_user.role == "org_admin" else _get_member_org(db, current_user)
    clean_em = str(payload.email).lower().strip()
    if db.query(User).filter(User.email == clean_em).first():
        raise HTTPException(status_code=409, detail="Email address is already in use.")

    role_codes = ensure_org_role_codes(db, org)
    mentor_tag, mentor_uid = resolve_mentor_code(db, org, payload.department)
    if current_user.role in {"professor", "mentor"} and payload.role == "student":
        import re
        mentor_tag = (re.sub(r"[^A-Za-z0-9]+", "", current_user.full_name.replace("Prof.", "").strip()).upper()[:6] or "M01")
        mentor_uid = current_user.id

    app_id, clean_un, plain_default_pw = generate_mindspace_credentials(
        db=db,
        role=payload.role,
        org=org,
        mentor_code=mentor_tag,
        custom_username=payload.username,
        custom_password=payload.password,
    )

    user = User(
        full_name=payload.full_name.strip(),
        username=clean_un,
        application_id=app_id,
        email=clean_em,
        password_hash=hash_password(plain_default_pw),
        role=payload.role,
        preferred_language="en",
        country=org.country,
        age_verified=True,
        mobile_number=payload.phone_number,
        profile_photo_url=payload.photo_url,
        pseudonymous_handle=f"{'Stu' if payload.role == 'student' else 'Staff'}_{secrets.token_hex(3)}",
        email_verified=True,
        is_active=True,
    )
    db.add(user)
    db.flush()

    db.add(
        OrganizationMembership(
            organization_id=org.id,
            user_id=user.id,
            role_in_org=payload.role,
            status="approved",
            department=payload.department,
            mentoring_class=payload.mentoring_class,
            org_subrole=payload.org_subrole or payload.role.title(),
            availability_status="available",
            verified_via=f"created_by_{current_user.role}",
        )
    )

    if payload.role == "student":
        db.add(
            StudentAssignment(
                organization_id=org.id,
                department=payload.department,
                student_user_id=user.id,
                professor_user_id=mentor_uid,
            )
        )

    if payload.role in {"counselor", "doctor"}:
        now = utcnow().replace(minute=0, second=0, microsecond=0)
        slots = [
            (now + td(days=1, hours=2)).isoformat(),
            (now + td(days=1, hours=4)).isoformat(),
            (now + td(days=2, hours=3)).isoformat(),
        ]
        db.add(
            CounselorProfile(
                user_id=user.id,
                organization_id=org.id,
                full_name=payload.full_name.strip(),
                title=f"{payload.org_subrole or payload.role.title()} — {org.name}",
                role_category="doctor" if payload.role == "doctor" else "counselor",
                photo_url=payload.photo_url or "/assets/team/doctor_ananya.png",
                experience_years=payload.experience_years,
                qualifications=payload.qualifications,
                hospital_or_clinic=org.name,
                phone_number=payload.phone_number,
                email=clean_em,
                is_platform_team=False,
                availability_status="available",
                bio=payload.bio,
                specializations_json=payload.specializations,
                languages_json=payload.languages,
                appointment_types_json=["video", "chat", "in_person"],
                availability_slots_json=slots,
            )
        )

    db.commit()
    role_code = role_codes.get(payload.role, org.organization_code)
    brand_sender, brand_phone = get_brand_contact(db)
    staff_html = build_welcome_credentials_email_html(
        full_name=payload.full_name.strip(),
        email=clean_em,
        role_label=payload.role.replace("_", " ").title(),
        application_id=app_id,
        username=clean_un,
        password=plain_default_pw,
        org_name=org.name,
        id_label="MindSpace User ID",
        role_code=role_code,
        designation=payload.org_subrole or payload.role.title(),
        sender_email=org.sender_email or brand_sender,
        support_phone=brand_phone,
    )
    delivery = send_email(
        db=db,
        to_email=clean_em,
        subject=f"🎉🎊 Congratulations! Your MindSpace {payload.role.title()} ID & Credentials — {org.name}",
        body_text=(
            f"🎉🎊 Congratulations {payload.full_name}!\n\n"
            f"You have been registered under {org.name} as {payload.role.replace('_', ' ').title()} (added by {current_user.full_name}).\n"
            f"Email: {clean_em}\n"
            f"MindSpace User ID: {app_id}\n"
            f"Login Username: {clean_un}\n"
            f"Default Password: {plain_default_pw}\n"
            f"College Role Code ({payload.role}): {role_code}\n\n"
            f"Please sign in and change your password in Profile & Settings."
        ),
        body_html=staff_html,
        category="staff_onboarding",
        sender_override=org.sender_email,
    )
    record_audit(
        db,
        "add_staff_member",
        "user",
        actor_user_id=current_user.id,
        organization_id=org.id,
        resource_id=user.id,
        details={"role": payload.role, "department": payload.department, "application_id": app_id},
    )
    return {
        "user_id": user.id,
        "full_name": user.full_name,
        "role": user.role,
        "department": payload.department,
        "application_id": app_id,
        "username": clean_un,
        "default_password": plain_default_pw,
        "role_code": role_code,
        "delivery": delivery,
    }


@router.patch("/availability")
def update_my_availability(
    payload: AvailabilityUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Toggle live status (Present/Available, Lunch Break, Tea Break, On Leave, Not Available) for all staff & team."""
    current_user.availability_status = payload.availability_status
    db.query(OrganizationMembership).filter(OrganizationMembership.user_id == current_user.id).update(
        {"availability_status": payload.availability_status}
    )
    db.query(CounselorProfile).filter(CounselorProfile.user_id == current_user.id).update(
        {"availability_status": payload.availability_status}
    )
    db.commit()
    return {"availability_status": payload.availability_status}


@router.get("/app-team")
def list_application_team_members(
    current_user: User = Depends(require_roles(["app_admin"])),
    db: Session = Depends(get_db),
):
    """Return Application & Support Team members and their Present/On Leave status for Administration Owners."""
    rows = db.query(User).filter(User.is_app_team.is_(True), User.is_deleted.is_(False)).order_by(User.created_at.asc()).all()
    leaves_by_user = {}
    for lr in db.query(LeaveRequest).filter(LeaveRequest.target_authority == "app_admin").all():
        leaves_by_user.setdefault(lr.user_id, []).append(lr)
    return [
        {
            "id": u.id,
            "full_name": u.full_name,
            "username": u.username,
            "application_id": u.application_id or u.username,
            "email": u.email,
            "role": u.role,
            "availability_status": u.availability_status or "available",
            "profile_photo_url": u.profile_photo_url,
            "approved_leaves_count": sum(1 for lv in leaves_by_user.get(u.id, []) if lv.status == "approved"),
            "pending_leaves_count": sum(1 for lv in leaves_by_user.get(u.id, []) if lv.status == "pending"),
        }
        for u in rows
    ]


def _find_available_replacement(db: Session, exclude_user_id: str, preferred_role: str) -> Optional[User]:
    """Select an available (Present) App Team Counselor/Doctor to absorb transferred duties."""
    candidates = (
        db.query(User)
        .filter(
            User.is_app_team.is_(True),
            User.role.in_(["counselor", "doctor"]),
            User.id != exclude_user_id,
            User.availability_status == "available",
            User.is_active.is_(True),
            User.is_deleted.is_(False),
        )
        .all()
    )
    if not candidates:
        candidates = (
            db.query(User)
            .filter(
                User.role.in_(["counselor", "doctor"]),
                User.id != exclude_user_id,
                User.availability_status == "available",
                User.is_active.is_(True),
                User.is_deleted.is_(False),
            )
            .all()
        )
    same_role = next((c for c in candidates if c.role == preferred_role), None)
    return same_role or (candidates[0] if candidates else None)


def _transfer_duty(
    db: Session,
    duty: TemporaryDutyAssignment,
    replacement: User,
    actor: User,
    reason_note: str,
) -> None:
    """Transfer an active temporary organization duty to another available specialist and notify stakeholders."""
    duty.reassigned_from_user_id = duty.assigned_user_id
    duty.assigned_user_id = replacement.id
    duty.assigned_role = replacement.role
    duty.status = "transferred_on_emergency" if reason_note.startswith("Emergency") else "active"
    duty.reason = reason_note

    # Create fresh active duty entry or keep updated duty active so urgency routing finds it cleanly
    duty.status = "active"
    db.add(
        Notification(
            user_id=replacement.id,
            title="Temporary Organization Duty Transferred to You",
            message=f"{actor.full_name} marked emergency/reassignment ({reason_note}). You now cover this organization.",
            category="duty",
            action_url="/counselor/portal",
        )
    )


@router.post("/leaves", status_code=201)
def submit_leave_application(
    payload: LeaveCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Submit leave application (Normal or Emergency Leave with automatic duty re-adjustment)."""
    if payload.end_date < payload.start_date:
        raise HTTPException(status_code=400, detail="End date cannot be earlier than start date.")
    m = (
        db.query(OrganizationMembership)
        .filter(OrganizationMembership.user_id == current_user.id, OrganizationMembership.status == "approved")
        .first()
    )
    is_app_member = bool(current_user.is_app_team or current_user.role == "app_admin" or not m)
    target_auth = "app_admin" if is_app_member else "org_admin"

    reassigned_name: Optional[str] = None
    reassigned_count = 0

    if payload.is_emergency:
        current_user.availability_status = "on_leave"
        db.query(OrganizationMembership).filter(OrganizationMembership.user_id == current_user.id).update(
            {"availability_status": "on_leave"}
        )
        db.query(CounselorProfile).filter(CounselorProfile.user_id == current_user.id).update(
            {"availability_status": "on_leave"}
        )

        active_duties = (
            db.query(TemporaryDutyAssignment)
            .filter(
                TemporaryDutyAssignment.assigned_user_id == current_user.id,
                TemporaryDutyAssignment.status == "active",
            )
            .all()
        )
        for duty in active_duties:
            replacement = _find_available_replacement(db, current_user.id, current_user.role)
            if replacement:
                _transfer_duty(
                    db,
                    duty,
                    replacement,
                    current_user,
                    f"Emergency Leave handoff from {current_user.full_name}",
                )
                reassigned_name = replacement.full_name
                reassigned_count += 1

    row = LeaveRequest(
        user_id=current_user.id,
        organization_id=None if is_app_member else m.organization_id,
        leave_type=f"EMERGENCY: {payload.leave_type}" if payload.is_emergency else payload.leave_type,
        start_date=payload.start_date,
        end_date=payload.end_date,
        reason=payload.reason.strip(),
        target_authority=target_auth,
        is_emergency=payload.is_emergency,
        reassigned_to_name=reassigned_name,
    )
    db.add(row)
    db.flush()

    if target_auth == "app_admin":
        approvers = db.query(User).filter(User.role == "app_admin", User.is_deleted.is_(False)).all()
        action_target = "/app-admin"
    else:
        approvers = (
            db.query(User)
            .join(OrganizationMembership, OrganizationMembership.user_id == User.id)
            .filter(
                OrganizationMembership.organization_id == m.organization_id,
                OrganizationMembership.role_in_org == "org_admin",
                OrganizationMembership.status == "approved",
            )
            .all()
        )
        action_target = "/org/users"

    handoff_text = f" Active duties ({reassigned_count}) auto-transferred to {reassigned_name}." if reassigned_name else ""
    for adm in approvers:
        if adm.id != current_user.id:
            db.add(
                Notification(
                    user_id=adm.id,
                    title=("URGENT Emergency Leave: " if payload.is_emergency else "New Leave Application: ") + current_user.full_name,
                    message=f"{current_user.role.replace('_', ' ').title()} requested {row.leave_type} ({payload.start_date} to {payload.end_date}).{handoff_text}",
                    category="leave",
                    action_url=action_target,
                )
            )
    db.commit()
    db.refresh(row)
    return {
        "id": row.id,
        "leave_type": row.leave_type,
        "start_date": row.start_date,
        "end_date": row.end_date,
        "status": row.status,
        "is_emergency": row.is_emergency,
        "reassigned_to_name": row.reassigned_to_name,
        "reassigned_duties_count": reassigned_count,
        "target_authority": row.target_authority,
        "reported_to": "Yuvraj Patil (Application Admin)" if target_auth == "app_admin" else "Organization Admin",
    }


@router.get("/leaves/my")
def list_my_leaves(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(LeaveRequest).filter(LeaveRequest.user_id == current_user.id).order_by(LeaveRequest.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "leave_type": r.leave_type,
            "start_date": r.start_date,
            "end_date": r.end_date,
            "days_count": (r.end_date - r.start_date).days + 1,
            "reason": r.reason,
            "status": r.status,
            "is_emergency": r.is_emergency,
            "reassigned_to_name": r.reassigned_to_name,
            "target_authority": r.target_authority,
            "reviewer_name": r.reviewer_name,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.get("/leaves")
def list_org_leaves(
    current_user: User = Depends(require_roles(["org_admin", "app_admin"])),
    db: Session = Depends(get_db),
):
    """List pending & historical leave applications:
    - Organization Admin sees all organization staff leaves (Principal, HOD, Professor, Doctor, Counselor).
    - Application Admin (Yuvraj Patil, Vidhi Patil, Payal Patil) sees all Application Team leaves.
    """
    if current_user.role == "app_admin":
        rows = (
            db.query(LeaveRequest, User)
            .join(User, User.id == LeaveRequest.user_id)
            .filter(LeaveRequest.target_authority == "app_admin")
            .order_by(LeaveRequest.created_at.desc())
            .all()
        )
    else:
        m = (
            db.query(OrganizationMembership)
            .filter(OrganizationMembership.user_id == current_user.id, OrganizationMembership.status == "approved")
            .first()
        )
        if not m:
            return []
        rows = (
            db.query(LeaveRequest, User)
            .join(User, User.id == LeaveRequest.user_id)
            .filter(
                LeaveRequest.organization_id == m.organization_id,
                LeaveRequest.target_authority == "org_admin",
            )
            .order_by(LeaveRequest.created_at.desc())
            .all()
        )
    return [
        {
            "id": r.id,
            "user_id": u.id,
            "full_name": u.full_name,
            "role": u.role,
            "application_id": u.application_id or u.username,
            "availability_status": u.availability_status or "available",
            "leave_type": r.leave_type,
            "start_date": r.start_date,
            "end_date": r.end_date,
            "days_count": (r.end_date - r.start_date).days + 1,
            "reason": r.reason,
            "status": r.status,
            "is_emergency": r.is_emergency,
            "reassigned_to_name": r.reassigned_to_name,
            "target_authority": r.target_authority,
            "reviewer_name": r.reviewer_name,
            "created_at": r.created_at,
        }
        for r, u in rows
    ]


@router.patch("/leaves/{leave_id}")
def decide_leave_application(
    leave_id: str,
    payload: LeaveDecisionRequest,
    current_user: User = Depends(require_roles(["org_admin", "app_admin"])),
    db: Session = Depends(get_db),
):
    row = db.query(LeaveRequest).filter(LeaveRequest.id == leave_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Leave request not found.")
    if current_user.role == "app_admin" and row.target_authority != "app_admin":
        raise HTTPException(status_code=403, detail="Only Organization Admin can decide campus organization leaves.")
    if current_user.role == "org_admin" and row.target_authority != "org_admin":
        raise HTTPException(status_code=403, detail="Only Application Admin can decide Application Team leaves.")

    row.status = payload.status
    row.reviewed_by_user_id = current_user.id
    row.reviewer_name = current_user.full_name
    days = (row.end_date - row.start_date).days + 1

    if payload.status == "approved":
        note_msg = (
            f"Your {row.leave_type} ({days} day(s): {row.start_date} to {row.end_date}) has been approved by {current_user.full_name}. "
            "When going on leave, set your profile status to 'On Leave' before logging out, and change it back to 'Present' when you resume."
        )
    else:
        note_msg = f"Your {row.leave_type} ({row.start_date} to {row.end_date}) was declined by {current_user.full_name}."

    db.add(
        Notification(
            user_id=row.user_id,
            title=f"Leave Approved ({days} day(s))" if payload.status == "approved" else "Leave Application Declined",
            message=note_msg,
            category="leave",
            action_url="/settings",
        )
    )
    db.commit()
    return {
        "id": row.id,
        "status": row.status,
        "reviewer_name": row.reviewer_name,
        "days_count": days,
    }


# ============================================================
# APPLICATION OWNER OPERATIONS: REVENUE, EFFICIENCY, ORG CONTROLS & DUTY ROSTER
# ============================================================


def _build_org_ops_list(db: Session) -> List[dict]:
    orgs = (
        db.query(Organization)
        .filter(Organization.id != "org-platform-mindspace")
        .order_by(Organization.created_at.desc())
        .all()
    )
    memberships = db.query(OrganizationMembership).all()
    counselors = db.query(CounselorProfile).all()
    duties = db.query(TemporaryDutyAssignment).filter(TemporaryDutyAssignment.status == "active").all()
    users = {u.id: u for u in db.query(User).all()}

    res = []
    for o in orgs:
        om = [m for m in memberships if m.organization_id == o.id]
        stu_cnt = sum(1 for m in om if m.role_in_org == "student")
        prof_cnt = sum(1 for m in om if m.role_in_org == "professor")
        doc_c_cnt = sum(1 for m in om if m.role_in_org in {"counselor", "doctor"})
        active_cnt = sum(1 for m in om if m.status == "approved")
        avail_campus_c = sum(
            1
            for c in counselors
            if c.organization_id == o.id and c.availability_status == "available" and not c.is_platform_team
        )
        temp_duties = [
            {
                "duty_id": d.id,
                "assigned_user_id": d.assigned_user_id,
                "specialist_name": users[d.assigned_user_id].full_name if d.assigned_user_id in users else "Specialist",
                "assigned_role": d.assigned_role,
                "duty_date": d.duty_date,
                "reason": d.reason,
            }
            for d in duties
            if d.organization_id == o.id
        ]
        res.append(
            {
                "id": o.id,
                "name": o.name,
                "org_type": o.org_type,
                "institution_email": o.institution_email,
                "contact_person": o.contact_person,
                "city": o.city,
                "country": o.country,
                "organization_code": o.organization_code,
                "logo_url": o.logo_url,
                "is_live": o.is_live,
                "subscription_plan": o.subscription_plan,
                "monthly_fee_inr": o.monthly_fee_inr,
                "payment_status": o.payment_status,
                "enabled_modules": o.enabled_modules_json or ["calmi", "assessments", "mindmates", "counseling", "urgent_care", "surveys"],
                "student_count": stu_cnt,
                "professor_count": prof_cnt,
                "counselor_doctor_count": doc_c_cnt,
                "active_accounts": active_cnt,
                "available_campus_counselors": avail_campus_c,
                "needs_temp_counselor": avail_campus_c == 0,
                "temporary_duties": temp_duties,
                "created_at": o.created_at,
            }
        )
    return res


@router.get("/app-admin/overview")
def get_app_admin_operations_overview(
    current_user: User = Depends(require_roles(["app_admin"])),
    db: Session = Depends(get_db),
):
    """Comprehensive Application Owner dashboard: orgs, professors, revenue/profit, efficiency, 7 charts & daily duty roster."""
    orgs_data = _build_org_ops_list(db)
    total_orgs = len(orgs_data)
    live_orgs = sum(1 for o in orgs_data if o["is_live"])
    total_profs = sum(o["professor_count"] for o in orgs_data)
    total_students = sum(o["student_count"] for o in orgs_data)
    monthly_rev = sum(o["monthly_fee_inr"] for o in orgs_data if o["is_live"] and o["payment_status"] == "paid")
    infra_cost = max(4500, total_orgs * 2200)
    est_profit = max(0, monthly_rev - infra_cost)

    # Operational efficiency metrics
    total_urg = db.query(UrgentRequest).count()
    attended_urg = db.query(UrgentRequest).filter(UrgentRequest.status == "accepted").count()
    total_assess = db.query(Assessment).count()
    comp_assess = db.query(Assessment).filter(Assessment.status == "completed").count()
    total_appts = db.query(Appointment).count()
    active_appts = db.query(Appointment).filter(Appointment.status != "cancelled").count()
    total_users = db.query(User).filter(User.is_deleted.is_(False)).count()
    verified_users = db.query(User).filter(User.email_verified.is_(True), User.is_deleted.is_(False)).count()

    sla_eff = round((attended_urg / total_urg) * 100, 1) if total_urg else 94.0
    otp_eff = round((verified_users / max(total_users, 1)) * 100, 1)
    assess_eff = round((comp_assess / total_assess) * 100, 1) if total_assess else 88.5
    appt_eff = round((active_appts / total_appts) * 100, 1) if total_appts else 96.0
    covered_orgs = sum(1 for o in orgs_data if (not o["needs_temp_counselor"]) or len(o["temporary_duties"]) > 0)
    coverage_eff = round((covered_orgs / max(total_orgs, 1)) * 100, 1)
    overall_efficiency = round((sla_eff + otp_eff + assess_eff + appt_eff + coverage_eff) / 5.0, 1)

    # Daily Application Team planning roster
    app_team = (
        db.query(User)
        .filter(User.is_app_team.is_(True), User.is_deleted.is_(False))
        .order_by(User.created_at.asc())
        .all()
    )
    active_duties = db.query(TemporaryDutyAssignment).filter(TemporaryDutyAssignment.status == "active").all()
    org_lookup = {o["id"]: o["name"] for o in orgs_data}

    daily_roster = []
    for member in app_team:
        member_orgs = [org_lookup.get(d.organization_id, "Organization") for d in active_duties if d.assigned_user_id == member.id]
        daily_roster.append(
            {
                "user_id": member.id,
                "full_name": member.full_name,
                "designation": member.designation or ("Primary Administration Owner" if member.id == "user-app-yuvraj" else member.role.replace("_", " ").title()),
                "role": member.role,
                "is_primary_owner": member.id == "user-app-yuvraj",
                "email": member.email,
                "mobile_number": member.mobile_number,
                "profile_photo_url": member.profile_photo_url,
                "application_id": member.application_id or member.username,
                "availability_status": member.availability_status or "available",
                "is_present": (member.availability_status or "available") == "available",
                "is_active": bool(member.is_active),
                "assigned_organizations_today": member_orgs,
                "duty_count": len(member_orgs),
            }
        )

    pay_counts = {"paid": 0, "trial": 0, "pending": 0, "overdue": 0}
    for o in orgs_data:
        pay_counts[o["payment_status"]] = pay_counts.get(o["payment_status"], 0) + 1

    # 7 Application Management Graphs
    charts = {
        "revenue_profit_trend": [
            {"month": "Jul", "revenue_inr": int(monthly_rev * 0.55), "cost_inr": int(infra_cost * 0.8), "profit_inr": max(0, int(monthly_rev * 0.55 - infra_cost * 0.8))},
            {"month": "Aug", "revenue_inr": int(monthly_rev * 0.65), "cost_inr": int(infra_cost * 0.85), "profit_inr": max(0, int(monthly_rev * 0.65 - infra_cost * 0.85))},
            {"month": "Sep", "revenue_inr": int(monthly_rev * 0.78), "cost_inr": int(infra_cost * 0.9), "profit_inr": max(0, int(monthly_rev * 0.78 - infra_cost * 0.9))},
            {"month": "Oct", "revenue_inr": int(monthly_rev * 0.88), "cost_inr": int(infra_cost * 0.95), "profit_inr": max(0, int(monthly_rev * 0.88 - infra_cost * 0.95))},
            {"month": "Nov", "revenue_inr": int(monthly_rev * 0.95), "cost_inr": infra_cost, "profit_inr": max(0, int(monthly_rev * 0.95 - infra_cost))},
            {"month": "Current", "revenue_inr": monthly_rev, "cost_inr": infra_cost, "profit_inr": est_profit},
        ],
        "efficiency_metrics": [
            {"metric": "5-Min SLA", "pct": sla_eff},
            {"metric": "Email/OTP", "pct": otp_eff},
            {"metric": "Check-ins", "pct": assess_eff},
            {"metric": "Appointments", "pct": appt_eff},
            {"metric": "Org Coverage", "pct": coverage_eff},
        ],
        "members_by_org": [
            {
                "org": o["name"][:14],
                "professors": o["professor_count"],
                "students": o["student_count"],
                "specialists": o["counselor_doctor_count"],
            }
            for o in orgs_data
        ],
        "payment_status_pie": [{"name": k.title(), "value": v} for k, v in pay_counts.items() if v > 0],
        "feature_adoption": [
            {"feature": "CALMI", "count": db.query(ChatMessage).count()},
            {"feature": "Check-ins", "count": total_assess},
            {"feature": "Remedies", "count": db.query(ResourceInteraction).count()},
            {"feature": "Appointments", "count": total_appts},
            {"feature": "MINDMATES", "count": db.query(CommunityPost).count()},
        ],
        "team_status_pie": [
            {"name": "Present", "value": sum(1 for r in daily_roster if r["is_present"])},
            {"name": "On Leave / Away", "value": sum(1 for r in daily_roster if not r["is_present"])},
        ],
        "org_coverage_bar": [
            {"status": "Campus Covered", "count": sum(1 for o in orgs_data if not o["needs_temp_counselor"])},
            {"status": "App Temp Assigned", "count": sum(1 for o in orgs_data if o["needs_temp_counselor"] and len(o["temporary_duties"]) > 0)},
            {"status": "Needs Assignment", "count": sum(1 for o in orgs_data if o["needs_temp_counselor"] and len(o["temporary_duties"]) == 0)},
        ],
    }

    return {
        "kpis": {
            "total_organizations": total_orgs,
            "live_organizations": live_orgs,
            "total_professors_registered": total_profs,
            "total_students_registered": total_students,
            "monthly_revenue_inr": monthly_rev,
            "estimated_profit_inr": est_profit,
            "application_efficiency_pct": overall_efficiency,
            "active_temp_duties": len(active_duties),
        },
        "organizations": orgs_data,
        "daily_team_roster": daily_roster,
        "charts": charts,
    }


@router.patch("/app-admin/organizations/{org_id}")
def update_organization_by_app_admin(
    org_id: str,
    payload: AppAdminOrgUpdateRequest,
    current_user: User = Depends(require_roles(["app_admin"])),
    db: Session = Depends(get_db),
):
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org or org.id == "org-platform-mindspace":
        raise HTTPException(status_code=404, detail="Organization not found.")
    if payload.is_live is not None:
        org.is_live = payload.is_live
    if payload.payment_status is not None:
        org.payment_status = payload.payment_status
    if payload.subscription_plan is not None:
        org.subscription_plan = payload.subscription_plan.strip()
    if payload.monthly_fee_inr is not None:
        org.monthly_fee_inr = payload.monthly_fee_inr
    if payload.enabled_modules is not None:
        org.enabled_modules_json = payload.enabled_modules
    db.commit()
    return {
        "id": org.id,
        "is_live": org.is_live,
        "payment_status": org.payment_status,
        "subscription_plan": org.subscription_plan,
        "monthly_fee_inr": org.monthly_fee_inr,
        "enabled_modules": org.enabled_modules_json,
    }


@router.delete("/app-admin/organizations/{org_id}")
def remove_organization_by_app_admin(
    org_id: str,
    current_user: User = Depends(require_roles(["app_admin"])),
    db: Session = Depends(get_db),
):
    from app.models.analytics import AggregatedAnalytics
    from app.models.institutional import CampusSurvey, GroupChatMessage, HierarchyReport
    from app.models.system import AnnouncementEvent

    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org or org.id == "org-platform-mindspace":
        raise HTTPException(status_code=404, detail="Organization not found.")

    db.query(TemporaryDutyAssignment).filter(TemporaryDutyAssignment.organization_id == org_id).delete(synchronize_session=False)
    db.query(StudentAssignment).filter(StudentAssignment.organization_id == org_id).delete(synchronize_session=False)
    db.query(HierarchyReport).filter(HierarchyReport.organization_id == org_id).delete(synchronize_session=False)
    db.query(CampusSurvey).filter(CampusSurvey.organization_id == org_id).delete(synchronize_session=False)
    db.query(GroupChatMessage).filter(GroupChatMessage.organization_id == org_id).delete(synchronize_session=False)
    db.query(UrgentRequest).filter(UrgentRequest.organization_id == org_id).delete(synchronize_session=False)
    db.query(Appointment).filter(Appointment.organization_id == org_id).delete(synchronize_session=False)
    db.query(CounselorProfile).filter(CounselorProfile.organization_id == org_id).delete(synchronize_session=False)
    db.query(AggregatedAnalytics).filter(AggregatedAnalytics.organization_id == org_id).delete(synchronize_session=False)
    db.query(AnnouncementEvent).filter(AnnouncementEvent.organization_id == org_id).delete(synchronize_session=False)
    db.delete(org)
    db.commit()
    return {"deleted": True, "organization_id": org_id}


@router.post("/app-admin/organizations/{org_id}/staff", status_code=201)
def app_admin_add_staff_to_org(
    org_id: str,
    payload: OrgStaffCreateRequest,
    current_user: User = Depends(require_roles(["app_admin"])),
    db: Session = Depends(get_db),
):
    """Allow Application Owners to directly provision staff inside any enrolled organization."""
    import secrets
    from datetime import timedelta as td

    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org or org.id == "org-platform-mindspace":
        raise HTTPException(status_code=404, detail="Organization not found.")
    clean_em = str(payload.email).lower().strip()
    if db.query(User).filter(User.email == clean_em).first():
        raise HTTPException(status_code=409, detail="Email address is already in use.")

    app_id, clean_un, plain_pw = generate_mindspace_credentials(
        db=db,
        role=payload.role,
        org=org,
        custom_username=payload.username,
        custom_password=payload.password,
    )
    user = User(
        full_name=payload.full_name.strip(),
        username=clean_un,
        application_id=app_id,
        email=clean_em,
        password_hash=hash_password(plain_pw),
        role=payload.role,
        preferred_language="en",
        country=org.country,
        age_verified=True,
        mobile_number=payload.phone_number,
        profile_photo_url=payload.photo_url,
        pseudonymous_handle=f"Staff_{secrets.token_hex(3)}",
        email_verified=True,
        is_active=True,
    )
    db.add(user)
    db.flush()
    db.add(
        OrganizationMembership(
            organization_id=org.id,
            user_id=user.id,
            role_in_org=payload.role,
            status="approved",
            department=payload.department,
            mentoring_class=payload.mentoring_class,
            org_subrole=payload.org_subrole or payload.role.title(),
            availability_status="available",
            verified_via="app_admin_provisioned",
        )
    )
    if payload.role in {"counselor", "doctor"}:
        now = utcnow().replace(minute=0, second=0, microsecond=0)
        db.add(
            CounselorProfile(
                user_id=user.id,
                organization_id=org.id,
                full_name=user.full_name,
                title=f"{payload.role.title()} — {org.name}",
                role_category="doctor" if payload.role == "doctor" else "counselor",
                photo_url=payload.photo_url,
                experience_years=payload.experience_years,
                qualifications=payload.qualifications,
                hospital_or_clinic=org.name,
                phone_number=payload.phone_number,
                email=clean_em,
                is_platform_team=False,
                availability_status="available",
                bio=payload.bio,
                specializations_json=payload.specializations,
                languages_json=payload.languages,
                appointment_types_json=["video", "chat", "in_person"],
                availability_slots_json=[(now + td(days=1, hours=2)).isoformat()],
            )
        )
    db.commit()
    return {"user_id": user.id, "full_name": user.full_name, "application_id": app_id, "organization": org.name}


@router.get("/duty-assignments")
def list_temporary_duty_assignments(
    current_user: User = Depends(require_roles(["app_admin", "counselor", "doctor"])),
    db: Session = Depends(get_db),
):
    """List temporary organization duties, organizations needing counselor coverage, and available specialists."""
    orgs_list = _build_org_ops_list(db)
    orgs_map = {o["id"]: o for o in orgs_list}
    users = {u.id: u for u in db.query(User).all()}
    duties = (
        db.query(TemporaryDutyAssignment)
        .order_by(TemporaryDutyAssignment.created_at.desc())
        .limit(40)
        .all()
    )
    specialists = [
        {
            "user_id": u.id,
            "full_name": u.full_name,
            "role": u.role,
            "application_id": u.application_id or u.username,
            "availability_status": u.availability_status or "available",
        }
        for u in users.values()
        if u.role in {"counselor", "doctor"} and not u.is_deleted and (u.is_app_team or u.email.endswith("@mindspace.demo"))
    ]
    return {
        "assignments": [
            {
                "id": d.id,
                "organization_id": d.organization_id,
                "organization_name": orgs_map.get(d.organization_id, {}).get("name", "Organization"),
                "assigned_user_id": d.assigned_user_id,
                "specialist_name": users[d.assigned_user_id].full_name if d.assigned_user_id in users else "Specialist",
                "assigned_role": d.assigned_role,
                "reassigned_from_name": users[d.reassigned_from_user_id].full_name if d.reassigned_from_user_id in users else None,
                "reason": d.reason,
                "duty_date": d.duty_date,
                "status": d.status,
            }
            for d in duties
        ],
        "organizations_needing_coverage": [o for o in orgs_list if o["needs_temp_counselor"]],
        "all_organizations": orgs_list,
        "available_specialists": specialists,
    }


@router.post("/duty-assignments", status_code=201)
def create_temporary_duty_assignment(
    payload: DutyAssignRequest,
    current_user: User = Depends(require_roles(["app_admin", "counselor", "doctor"])),
    db: Session = Depends(get_db),
):
    """Assign an App Team Counselor/Doctor to cover an organization when no campus counselor is available."""
    org = db.query(Organization).filter(Organization.id == payload.organization_id).first()
    if not org or org.id == "org-platform-mindspace":
        raise HTTPException(status_code=404, detail="Organization not found.")

    target_uid = payload.assigned_user_id or current_user.id
    assignee = db.query(User).filter(User.id == target_uid, User.is_deleted.is_(False)).first()
    if not assignee or assignee.role not in {"counselor", "doctor"}:
        raise HTTPException(status_code=400, detail="Assigned specialist must be an active Counselor or Doctor.")

    duty = TemporaryDutyAssignment(
        organization_id=org.id,
        assigned_user_id=assignee.id,
        assigned_role=assignee.role,
        assigned_by_user_id=current_user.id,
        reason=payload.reason.strip(),
        duty_date=payload.duty_date or date.today(),
        status="active",
    )
    db.add(duty)
    db.add(
        Notification(
            user_id=assignee.id,
            title=f"Temporary Duty Assigned: {org.name}",
            message=f"You have been assigned to temporarily support {org.name} ({payload.reason.strip()}).",
            category="duty",
            action_url="/counselor/portal",
        )
    )
    db.commit()
    db.refresh(duty)
    return {
        "id": duty.id,
        "organization_id": org.id,
        "organization_name": org.name,
        "assigned_user_id": assignee.id,
        "specialist_name": assignee.full_name,
        "status": duty.status,
    }


@router.post("/duty-assignments/{duty_id}/reassign")
def reassign_temporary_duty(
    duty_id: str,
    payload: DutyReassignRequest,
    current_user: User = Depends(require_roles(["app_admin", "counselor", "doctor"])),
    db: Session = Depends(get_db),
):
    """Transfer a temporary organization duty to another available specialist."""
    duty = db.query(TemporaryDutyAssignment).filter(TemporaryDutyAssignment.id == duty_id).first()
    if not duty:
        raise HTTPException(status_code=404, detail="Duty assignment not found.")

    if payload.new_user_id:
        replacement = db.query(User).filter(User.id == payload.new_user_id, User.is_deleted.is_(False)).first()
    else:
        replacement = _find_available_replacement(db, duty.assigned_user_id, duty.assigned_role)

    if not replacement:
        raise HTTPException(status_code=409, detail="No other Present counselor or doctor is currently available for transfer.")

    _transfer_duty(
        db,
        duty,
        replacement,
        current_user,
        payload.reason or f"Emergency/Team duty transfer from {current_user.full_name}",
    )
    db.commit()
    return {
        "id": duty.id,
        "organization_id": duty.organization_id,
        "new_assigned_user_id": replacement.id,
        "new_specialist_name": replacement.full_name,
        "status": duty.status,
    }


def _serialize_app_team_member(u: User) -> dict:
    return {
        "user_id": u.id,
        "full_name": u.full_name,
        "designation": u.designation or ("Primary Administration Owner" if u.id == "user-app-yuvraj" else u.role.replace("_", " ").title()),
        "role": u.role,
        "is_primary_owner": u.id == "user-app-yuvraj",
        "email": u.email,
        "username": u.username,
        "application_id": u.application_id or u.username,
        "mobile_number": u.mobile_number,
        "profile_photo_url": u.profile_photo_url or "/assets/team/counselor_meera.png",
        "availability_status": u.availability_status or "available",
        "is_active": bool(u.is_active),
        "created_at": u.created_at,
    }


def _sync_platform_specialist_profile(db: Session, user: User) -> None:
    """Keep platform CounselorProfile synced when an App Team member is created or promoted to doctor/counselor."""
    from datetime import timedelta as td

    if user.role not in {"counselor", "doctor"}:
        return
    cp = db.query(CounselorProfile).filter(CounselorProfile.user_id == user.id).first()
    now = utcnow().replace(minute=0, second=0, microsecond=0)
    if not cp:
        cp = CounselorProfile(
            user_id=user.id,
            organization_id=None,
            full_name=user.full_name,
            title=user.designation or f"Application Support {user.role.title()}",
            role_category="doctor" if user.role == "doctor" else "counselor",
            photo_url=user.profile_photo_url or ("/assets/team/doctor_ananya.png" if user.role == "doctor" else "/assets/team/counselor_meera.png"),
            experience_years=5,
            qualifications="MD / M.Phil Student Wellbeing Specialist",
            hospital_or_clinic="MindSpace Application Support Team",
            phone_number=user.mobile_number or "+91-9820011223",
            email=user.email,
            is_platform_team=True,
            availability_status=user.availability_status or "available",
            bio="Application & Support Team specialist serving individual members and campus urgent requests.",
            specializations_json=["Urgent Wellness Triage", "Stress & Exam Support"],
            languages_json=["English", "Hindi"],
            appointment_types_json=["video", "chat", "in_person"],
            availability_slots_json=[(now + td(days=1, hours=2)).isoformat(), (now + td(days=1, hours=4)).isoformat()],
        )
        db.add(cp)
    else:
        cp.full_name = user.full_name
        cp.title = user.designation or cp.title
        cp.role_category = "doctor" if user.role == "doctor" else "counselor"
        cp.email = user.email
        cp.phone_number = user.mobile_number or cp.phone_number
        if user.profile_photo_url:
            cp.photo_url = user.profile_photo_url
        cp.availability_status = user.availability_status or cp.availability_status


@router.get("/app-admin/team")
def list_app_team_members(
    current_user: User = Depends(require_roles(["app_admin"])),
    db: Session = Depends(get_db),
):
    """List all Application & Support Team members including Administration Owners."""
    members = (
        db.query(User)
        .filter(User.is_app_team.is_(True), User.is_deleted.is_(False))
        .order_by(User.created_at.asc())
        .all()
    )
    return [_serialize_app_team_member(u) for u in members]


@router.post("/app-admin/team", status_code=201)
def create_app_team_member(
    payload: AppTeamMemberCreateRequest,
    current_user: User = Depends(require_roles(["app_admin"])),
    db: Session = Depends(get_db),
):
    """Add a new Application/Support Team member or Administration Owner."""
    import secrets

    if payload.role == "app_admin" and current_user.id != "user-app-yuvraj":
        raise HTTPException(
            status_code=403,
            detail="Only the Primary Administration Owner can add a new Administrator Owner.",
        )

    clean_email = str(payload.email).lower().strip()
    if db.query(User).filter(User.email == clean_email, User.is_deleted.is_(False)).first():
        raise HTTPException(status_code=409, detail="Email address is already registered.")

    app_id, clean_un, plain_pw = generate_mindspace_credentials(
        db=db,
        role=payload.role,
        org=None,
        custom_username=payload.username,
        custom_password=payload.password,
        member_name=payload.full_name,
    )
    default_photo = (
        payload.photo_url
        or ("/assets/team/doctor_ananya.png" if payload.role == "doctor" else "/assets/team/counselor_meera.png")
    )
    member = User(
        full_name=payload.full_name.strip(),
        username=clean_un,
        application_id=app_id,
        email=clean_email,
        password_hash=hash_password(plain_pw),
        role=payload.role,
        designation=payload.designation.strip(),
        is_app_team=True,
        availability_status="available",
        preferred_language="en",
        country="India",
        age=30,
        age_verified=True,
        mobile_number=payload.mobile_number,
        profile_photo_url=default_photo,
        pseudonymous_handle=f"AppTeam_{secrets.token_hex(3)}",
        email_verified=True,
        is_active=True,
    )
    db.add(member)
    db.flush()
    _sync_platform_specialist_profile(db, member)
    cp_sync = db.query(CounselorProfile).filter(CounselorProfile.user_id == member.id).first()
    if cp_sync:
        cp_sync.is_accepting = bool(member.is_active and not member.is_deleted)
    db.commit()
    db.refresh(member)

    brand_sender, brand_phone = get_brand_contact(db)
    team_html = build_welcome_credentials_email_html(
        full_name=member.full_name,
        email=member.email,
        role_label=member.role.replace("_", " ").title(),
        application_id=app_id,
        username=clean_un,
        password=plain_pw,
        org_name="MindSpace Application & Support Team",
        id_label="Application Team ID",
        designation=member.designation,
        sender_email=brand_sender,
        support_phone=brand_phone,
    )
    send_email(
        db=db,
        to_email=member.email,
        subject="🎉🎊 Welcome to the MindSpace Application & Support Team",
        body_text=(
            f"🎉🎊 Congratulations {member.full_name}!\n\n"
            f"You have been added to the MindSpace Application Team.\n"
            f"Designation: {member.designation}\n"
            f"Role: {member.role}\n"
            f"Application ID: {app_id}\n"
            f"Username: {clean_un}\n"
            f"Password: {plain_pw}\n"
        ),
        body_html=team_html,
        category="team_credentials",
    )
    record_audit(
        db,
        "app_team_member_created",
        "user",
        actor_user_id=current_user.id,
        resource_id=member.id,
        details={"role": member.role, "designation": member.designation},
    )
    return {**_serialize_app_team_member(member), "temporary_password": plain_pw}


@router.patch("/app-admin/team/{member_id}")
def update_app_team_member(
    member_id: str,
    payload: AppTeamMemberUpdateRequest,
    current_user: User = Depends(require_roles(["app_admin"])),
    db: Session = Depends(get_db),
):
    """Update an Application Team member's name, designation, email, password, or Administrator Owner role."""
    member = (
        db.query(User)
        .filter(User.id == member_id, User.is_app_team.is_(True), User.is_deleted.is_(False))
        .first()
    )
    if not member:
        raise HTTPException(status_code=404, detail="Application Team member not found.")

    touches_owner_role = (
        (member.role == "app_admin" and member.id != current_user.id)
        or (payload.role == "app_admin" and member.role != "app_admin")
    )
    if touches_owner_role and current_user.id != "user-app-yuvraj":
        raise HTTPException(
            status_code=403,
            detail="Only the Primary Administration Owner can change or assign other Administrator Owners.",
        )

    if member.id == "user-app-yuvraj":
        if payload.role is not None and payload.role != "app_admin":
            raise HTTPException(status_code=400, detail="Primary Administration Owner role cannot be revoked.")
        if payload.is_active is False:
            raise HTTPException(status_code=400, detail="Primary Administration Owner account cannot be deactivated.")

    if payload.full_name is not None:
        member.full_name = payload.full_name.strip()
    if payload.designation is not None:
        member.designation = payload.designation.strip()
    if payload.username is not None:
        clean_un = payload.username.strip().lower()
        un_conflict = db.query(User).filter(User.username == clean_un, User.id != member.id, User.is_deleted.is_(False)).first()
        if un_conflict:
            raise HTTPException(status_code=409, detail="Username is already used by another account.")
        member.username = clean_un
    if payload.email is not None:
        clean_em = str(payload.email).lower().strip()
        conflict = db.query(User).filter(User.email == clean_em, User.id != member.id, User.is_deleted.is_(False)).first()
        if conflict:
            raise HTTPException(status_code=409, detail="Email is already used by another account.")
        member.email = clean_em
    if payload.role is not None:
        member.role = payload.role
    if payload.mobile_number is not None:
        member.mobile_number = payload.mobile_number.strip()
    if payload.profile_photo_url is not None and payload.profile_photo_url.strip():
        member.profile_photo_url = payload.profile_photo_url.strip()
    if payload.availability_status is not None:
        member.availability_status = payload.availability_status
    if payload.is_active is not None:
        member.is_active = payload.is_active
    if payload.new_password is not None:
        member.password_hash = hash_password(payload.new_password)

    _sync_platform_specialist_profile(db, member)
    cp_sync = db.query(CounselorProfile).filter(CounselorProfile.user_id == member.id).first()
    if cp_sync:
        cp_sync.is_accepting = bool(member.is_active and not member.is_deleted)
    db.commit()
    db.refresh(member)
    record_audit(
        db,
        "app_team_member_updated",
        "user",
        actor_user_id=current_user.id,
        resource_id=member.id,
        details={"role": member.role, "designation": member.designation, "is_active": member.is_active},
    )
    return _serialize_app_team_member(member)


@router.delete("/app-admin/team/{member_id}")
def remove_app_team_member(
    member_id: str,
    current_user: User = Depends(require_roles(["app_admin"])),
    db: Session = Depends(get_db),
):
    """Remove a non-primary Application Team member or Administrator Owner."""
    member = (
        db.query(User)
        .filter(User.id == member_id, User.is_app_team.is_(True), User.is_deleted.is_(False))
        .first()
    )
    if not member:
        raise HTTPException(status_code=404, detail="Application Team member not found.")
    if member.id == "user-app-yuvraj" or member.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot remove the Primary Owner or currently signed-in owner.")
    if member.role == "app_admin" and current_user.id != "user-app-yuvraj":
        raise HTTPException(status_code=403, detail="Only the Primary Administration Owner can remove another Administrator Owner.")

    member.is_deleted = True
    member.is_active = False
    cp_del = db.query(CounselorProfile).filter(CounselorProfile.user_id == member.id).first()
    if cp_del:
        cp_del.is_accepting = False
    db.commit()
    record_audit(
        db,
        "app_team_member_removed",
        "user",
        actor_user_id=current_user.id,
        resource_id=member.id,
    )
    return {"removed": True, "user_id": member.id}
