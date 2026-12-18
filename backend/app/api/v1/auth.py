"""Authentication, registration, email verification, password reset, and OAuth 2.0 endpoints."""

from __future__ import annotations

import secrets
from datetime import timedelta
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.config import get_settings
from app.core.database import get_db
from app.core.email import get_brand_contact, send_email
from app.core.email_templates import (
    build_action_link_email_html,
    build_org_registration_email_html,
    build_otp_email_html,
    build_welcome_credentials_email_html,
)
from app.core.security import (
    create_access_token,
    generate_secure_token,
    get_current_user,
    hash_password,
    hash_token,
    utcnow,
    verify_password,
)
from app.models.counseling import CounselorProfile
from app.models.institutional import StudentAssignment
from app.models.organization import Invitation, Organization, OrganizationMembership
from app.models.system import ConsentRecord, EmailOutbox, Notification
from app.models.user import AuthToken, User
from app.schemas.auth import (
    AuthSessionResponse,
    CompleteOtpRegisterRequest,
    ForgotPasswordRequest,
    IndividualRegisterRequest,
    LoginRequest,
    OAuthExchangeRequest,
    OrganizationRegisterRequest,
    OrgMemberRegisterRequest,
    OrgSendOtpRequest,
    OrgVerifyOtpRequest,
    RefreshRequest,
    ResetPasswordRequest,
    SendRegisterOtpRequest,
    UserProfileResponse,
    VerifyEmailRequest,
    VerifyRegisterOtpRequest,
)
from app.services.id_generator import ensure_org_role_codes, generate_mindspace_credentials, generate_role_codes, resolve_mentor_code

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _ensure_aware(dt):
    """Normalize naive SQLite timestamps to UTC-aware datetimes for comparison."""
    from datetime import timezone

    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _random_pseudonym() -> str:
    adjectives = ["Calm", "Gentle", "Quiet", "Bright", "Steady", "Mindful", "Kind", "Hopeful"]
    nouns = ["River", "Banyan", "Horizon", "Meadow", "Breeze", "Cedar", "Star", "Lotus"]
    return f"{secrets.choice(adjectives)}{secrets.choice(nouns)}_{secrets.randbelow(900) + 100}"


def _build_user_profile(db: Session, user: User) -> UserProfileResponse:
    membership = (
        db.query(OrganizationMembership)
        .filter(OrganizationMembership.user_id == user.id)
        .order_by(OrganizationMembership.joined_at.desc())
        .first()
    )
    org = None
    role_codes = None
    if membership:
        org = db.query(Organization).filter(Organization.id == membership.organization_id).first()
        if org and user.role == "org_admin":
            role_codes = ensure_org_role_codes(db, org)
    return UserProfileResponse(
        id=user.id,
        full_name=user.full_name,
        username=user.username,
        application_id=user.application_id or user.username,
        email=user.email,
        role=user.role,
        designation=user.designation or ("Primary Administration Owner" if user.id == "user-app-yuvraj" else None),
        is_primary_owner=(user.id == "user-app-yuvraj"),
        is_app_team=user.is_app_team,
        preferred_language=user.preferred_language,
        country=user.country,
        age=user.age,
        date_of_birth=user.date_of_birth,
        mobile_number=user.mobile_number,
        profile_photo_url=user.profile_photo_url or user.avatar_url,
        pseudonymous_handle=user.pseudonymous_handle,
        email_verified=user.email_verified,
        is_active=user.is_active,
        oauth_provider=user.oauth_provider,
        organization_id=org.id if org else None,
        organization_name=org.name if org else ("MindSpace Application & Support Team" if user.is_app_team else None),
        organization_code=org.organization_code if org else None,
        organization_role_codes=role_codes,
        organization_is_live=bool(org.is_live) if org else True,
        organization_enabled_modules=list(org.enabled_modules_json or []) if org else None,
        membership_status=membership.status if membership else None,
        mentoring_class=membership.mentoring_class if membership else None,
        org_subrole=membership.org_subrole if membership else None,
        availability_status=membership.availability_status if membership else (user.availability_status or "available"),
        trusted_contact_name=user.trusted_contact_name,
        trusted_contact_phone=user.trusted_contact_phone,
        created_at=user.created_at,
    )


def _issue_session_tokens(db: Session, user: User, mail_status: Optional[dict] = None) -> AuthSessionResponse:
    settings = get_settings()
    access = create_access_token(subject=user.id, role=user.role)
    raw_refresh = generate_secure_token(36)
    db.add(
        AuthToken(
            user_id=user.id,
            token_type="refresh",
            token_hash=hash_token(raw_refresh),
            expires_at=utcnow() + timedelta(days=settings.refresh_token_expire_days),
        )
    )
    db.commit()
    return AuthSessionResponse(
        access_token=access,
        refresh_token=raw_refresh,
        user=_build_user_profile(db, user),
        verification_mail_status=mail_status,
    )


def _send_verification_email(db: Session, user: User, sender_override: Optional[str] = None) -> dict:
    settings = get_settings()
    raw_token = generate_secure_token(32)
    db.add(
        AuthToken(
            user_id=user.id,
            token_type="email_verify",
            token_hash=hash_token(raw_token),
            expires_at=utcnow() + timedelta(hours=24),
        )
    )
    db.commit()
    verify_url = f"{settings.frontend_url}/verify-email?token={raw_token}"
    brand_sender, brand_phone = get_brand_contact(db)
    html_body = build_action_link_email_html(
        heading="Confirm Your Email Address ✨",
        full_name=user.full_name,
        intro_text="Welcome to MindSpace ('Where Technology Meets Emotional Support'). Please verify your email address using the button or token below.",
        button_label="Verify My Email Address ✓",
        action_url=verify_url,
        token_label="Verification Token",
        token_value=raw_token,
        expiry_note="Valid for 24 hours",
        sender_email=sender_override or brand_sender,
        support_phone=brand_phone,
    )
    return send_email(
        db=db,
        to_email=user.email,
        subject="Verify your MindSpace email address ✨",
        body_text=(
            f"Hello {user.full_name},\n\n"
            f"Welcome to MindSpace ('Where Technology Meets Emotional Support').\n"
            f"Please verify your email address by opening:\n{verify_url}\n\n"
            f"Verification token: {raw_token}\n"
            f"This link expires in 24 hours."
        ),
        body_html=html_body,
        category="email_verification",
        sender_override=sender_override,
    )


@router.post("/register/individual", response_model=AuthSessionResponse, status_code=status.HTTP_201_CREATED)
def register_individual(
    payload: IndividualRegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Register an independent individual user account (never allows self-assigned admin role)."""
    existing = (
        db.query(User)
        .filter(or_(User.email == payload.email.lower(), User.username == payload.username.lower()))
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email or username already exists.")

    user = User(
        full_name=payload.full_name.strip(),
        username=payload.username.lower().strip(),
        email=payload.email.lower().strip(),
        password_hash=hash_password(payload.password),
        role="individual",
        preferred_language=payload.preferred_language,
        country=payload.country.strip(),
        age=payload.age,
        age_verified=payload.age_confirmed_18_plus or payload.age >= 18,
        date_of_birth=payload.date_of_birth,
        mobile_number=payload.mobile_number,
        profile_photo_url=payload.profile_photo_url,
        pseudonymous_handle=_random_pseudonym(),
        email_verified=False,
        is_active=True,
    )
    db.add(user)
    db.flush()

    ip = request.client.host if request.client else None
    db.add(ConsentRecord(user_id=user.id, consent_type="privacy_policy", version="1.0", accepted=True, ip_address=ip))
    db.add(ConsentRecord(user_id=user.id, consent_type="terms_and_conditions", version="1.0", accepted=True, ip_address=ip))
    db.add(
        Notification(
            user_id=user.id,
            title="Welcome to MindSpace",
            message="Your individual wellbeing space is ready. Please verify your email and explore your dashboard at your own pace.",
            category="account",
            action_url="/dashboard",
        )
    )
    db.commit()
    db.refresh(user)

    mail_status = _send_verification_email(db, user)
    record_audit(db, "register_individual", "user", actor_user_id=user.id, resource_id=user.id, ip_address=ip)
    return _issue_session_tokens(db, user, mail_status=mail_status)


@router.post("/register/org/send-otp")
def send_organization_email_otp(payload: OrgSendOtpRequest, db: Session = Depends(get_db)):
    """Step 1 of Organization Registration: Send 6-digit OTP to verify official institution email."""
    inst_email = str(payload.institution_email).lower().strip()
    if db.query(Organization).filter(Organization.institution_email == inst_email).first():
        raise HTTPException(status_code=409, detail="An organization with this institution email already exists.")
    if db.query(User).filter(func.lower(User.email) == inst_email, User.is_deleted.is_(False)).first():
        raise HTTPException(status_code=409, detail="This email is already registered to a user account.")

    otp_code = f"{secrets.randbelow(900000) + 100000}"
    db.add(
        AuthToken(
            user_id=None,
            token_type="org_register_otp",
            token_hash=hash_token(f"{inst_email}:{otp_code}"),
            expires_at=utcnow() + timedelta(minutes=15),
            metadata_json={"email": inst_email, "organization_name": payload.organization_name or ""},
        )
    )
    db.commit()

    org_label = (payload.organization_name or "").strip() or "your organization"
    brand_sender, brand_phone = get_brand_contact(db)
    otp_html = build_otp_email_html(
        recipient_label=org_label,
        otp_code=otp_code,
        context_label=f"Official Organization Registration ({org_label})",
        expires_minutes=15,
        extra_badge="Verify your official institution email to unlock MindSpace Campus Onboarding",
        sender_email=brand_sender,
        support_phone=brand_phone,
    )
    delivery = send_email(
        db=db,
        to_email=inst_email,
        subject="🔐 Verify Your Organization Email on MindSpace (OTP)",
        body_text=(
            f"Hello,\n\n"
            f"Please enter the 6-digit OTP below to verify your official organization email for {org_label} on MINDSPACE:\n"
            f"Organization OTP: {otp_code}\n\n"
            f"This OTP expires in 15 minutes."
        ),
        body_html=otp_html,
        category="organization_otp",
    )
    if delivery.get("status") == "failed":
        raise HTTPException(
            status_code=502,
            detail=f"Could not deliver organization OTP email ({delivery.get('error') or 'mail service error'}).",
        )
    return {"otp_sent": True, "institution_email": inst_email, "delivery": delivery}


@router.post("/register/org/verify-otp")
def verify_organization_email_otp(payload: OrgVerifyOtpRequest, db: Session = Depends(get_db)):
    """Step 2 of Organization Registration: Verify 6-digit OTP for institution email."""
    inst_email = str(payload.institution_email).lower().strip()
    otp = payload.otp_code.strip()
    row = (
        db.query(AuthToken)
        .filter(
            AuthToken.token_hash == hash_token(f"{inst_email}:{otp}"),
            AuthToken.token_type == "org_register_otp",
            AuthToken.used_at.is_(None),
        )
        .order_by(AuthToken.created_at.desc())
        .first()
    )
    if not row or _ensure_aware(row.expires_at) < utcnow():
        raise HTTPException(status_code=400, detail="Invalid or expired organization OTP.")

    row.used_at = utcnow()
    verified_raw = generate_secure_token(24)
    db.add(
        AuthToken(
            user_id=None,
            token_type="org_otp_verified",
            token_hash=hash_token(verified_raw),
            expires_at=utcnow() + timedelta(minutes=30),
            metadata_json={"email": inst_email},
        )
    )
    db.commit()
    return {"verified": True, "org_otp_verified_token": verified_raw, "institution_email": inst_email}


def _resolve_org_by_role_code(
    db: Session,
    raw_code: str,
    role: str,
    org_id: Optional[str] = None,
) -> tuple[Organization, str]:
    """Resolve an organization from a role-specific or legacy college code and enforce role match."""
    code = (raw_code or "").strip().upper()
    if not code:
        raise HTTPException(status_code=400, detail="Please enter your College / Role Code before proceeding.")

    org: Optional[Organization] = None
    if org_id:
        org = db.query(Organization).filter(Organization.id == org_id).first()
        if not org:
            raise HTTPException(status_code=404, detail="Selected organization was not found.")
    else:
        org = db.query(Organization).filter(func.upper(Organization.organization_code) == code).first()
        if not org:
            for cand in db.query(Organization).filter(Organization.id != "org-platform-mindspace").all():
                rcodes = ensure_org_role_codes(db, cand)
                if any(str(v).upper() == code for v in rcodes.values()):
                    org = cand
                    break
        if not org:
            raise HTTPException(status_code=404, detail="No registered organization matches this College / Role Code.")

    role_codes = ensure_org_role_codes(db, org)
    for role_key, role_code_val in role_codes.items():
        if str(role_code_val).upper() == code:
            if role_key != role:
                raise HTTPException(
                    status_code=403,
                    detail=(
                        f"This college code belongs to '{role_key.replace('_', ' ')}', not '{role.replace('_', ' ')}'. "
                        f"Please enter the {role.replace('_', ' ')} college code sent to your organization admin."
                    ),
                )
            return org, "role_specific_code"

    if org.organization_code.upper() == code:
        if role in {"org_admin", "principal", "hod"}:
            raise HTTPException(
                status_code=403,
                detail=(
                    f"The '{role.replace('_', ' ')}' role requires its dedicated role-specific college code "
                    "sent to your Organization Admin during registration."
                ),
            )
        return org, "org_code_verified"

    raise HTTPException(status_code=403, detail="Invalid College / Role Code for the selected organization.")


@router.post("/register/organization", response_model=AuthSessionResponse, status_code=status.HTTP_201_CREATED)
def register_organization(
    payload: OrganizationRegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Register an educational institution and create its initial Organization Administrator."""
    inst_email = payload.institution_email.lower().strip()
    if db.query(Organization).filter(Organization.institution_email == inst_email).first():
        raise HTTPException(status_code=409, detail="An organization with this institution email already exists.")
    if db.query(User).filter(User.email == inst_email).first():
        raise HTTPException(status_code=409, detail="This email is already registered to a user account.")

    email_verified_by_otp = False
    if payload.org_otp_verified_token:
        vrow = (
            db.query(AuthToken)
            .filter(
                AuthToken.token_hash == hash_token(payload.org_otp_verified_token),
                AuthToken.token_type == "org_otp_verified",
                AuthToken.used_at.is_(None),
            )
            .first()
        )
        if not vrow or _ensure_aware(vrow.expires_at) < utcnow() or (vrow.metadata_json or {}).get("email") != inst_email:
            raise HTTPException(status_code=400, detail="Organization email OTP verification is invalid or expired.")
        vrow.used_at = utcnow()
        email_verified_by_otp = True

    org_code = f"MS-{secrets.token_hex(3).upper()}"
    role_codes = generate_role_codes(org_code)
    org = Organization(
        name=payload.organization_name.strip(),
        org_type=payload.org_type,
        institution_email=inst_email,
        contact_person=payload.contact_person.strip(),
        designation=payload.designation.strip(),
        official_contact_number=payload.official_contact_number.strip(),
        address=payload.address.strip(),
        country=payload.country.strip(),
        state=payload.state.strip(),
        city=payload.city.strip(),
        website=payload.website,
        logo_url=payload.logo_url,
        organization_code=org_code,
        role_codes_json=role_codes,
        sender_email=str(payload.sender_email) if payload.sender_email else inst_email,
        official_email_verified=email_verified_by_otp,
    )
    db.add(org)
    db.flush()

    base_username = inst_email.split("@")[0].replace(".", "_")[:40]
    app_id, username, _auto_pw = generate_mindspace_credentials(
        db, "org_admin", org, custom_username=f"{base_username}_{secrets.token_hex(2)}"
    )
    admin_user = User(
        full_name=payload.contact_person.strip(),
        username=username,
        application_id=app_id,
        email=inst_email,
        password_hash=hash_password(payload.password),
        role="org_admin",
        preferred_language="en",
        country=payload.country.strip(),
        age_verified=True,
        mobile_number=payload.official_contact_number.strip(),
        profile_photo_url=payload.logo_url,
        pseudonymous_handle=_random_pseudonym(),
        email_verified=email_verified_by_otp,
        is_active=True,
    )
    db.add(admin_user)
    db.flush()

    db.add(
        OrganizationMembership(
            organization_id=org.id,
            user_id=admin_user.id,
            role_in_org="org_admin",
            status="approved",
            department=payload.designation.strip(),
            verified_via="organization_registration",
        )
    )
    ip = request.client.host if request.client else None
    db.add(ConsentRecord(user_id=admin_user.id, consent_type="privacy_policy", version="1.0", accepted=True, ip_address=ip))
    db.add(ConsentRecord(user_id=admin_user.id, consent_type="terms_and_conditions", version="1.0", accepted=True, ip_address=ip))
    db.commit()
    db.refresh(admin_user)

    mail_status = _send_verification_email(db, admin_user, sender_override=org.sender_email)
    # Send dedicated celebratory email containing unique Organization Code, tabular role-specific codes, & Admin login credentials
    brand_sender, brand_phone = get_brand_contact(db)
    org_html = build_org_registration_email_html(
        contact_person=payload.contact_person.strip(),
        org_name=org.name,
        org_code=org.organization_code,
        role_codes=role_codes,
        inst_email=inst_email,
        admin_username=admin_user.username,
        admin_app_id=admin_user.application_id,
        include_congrats=True,
        sender_email=org.sender_email or brand_sender,
        support_phone=brand_phone,
    )
    send_email(
        db=db,
        to_email=inst_email,
        subject=f"🎉🎊 Congratulations! {org.name} Registered on MindSpace — College Role Codes & Admin Credentials",
        body_text=(
            f"🎉🎊 Congratulations {payload.contact_person}!\n\n"
            f"Your organization '{org.name}' is officially registered on MindSpace.\n"
            f"Unique Organization Code: {org.organization_code}\n\n"
            f"Role-Specific College Affiliation Codes (Share each role's code strictly with that group):\n"
            f"- Admin Role Code (org_admin): {role_codes['org_admin']}\n"
            f"- Principal Role Code (principal): {role_codes['principal']}\n"
            f"- HOD Role Code (hod): {role_codes['hod']}\n"
            f"- Professor Role Code (professor): {role_codes['professor']}\n"
            f"- Mentor Role Code (mentor): {role_codes['mentor']}\n"
            f"- Counselor Role Code (counselor): {role_codes['counselor']}\n"
            f"- Doctor Role Code (doctor): {role_codes['doctor']}\n"
            f"- Student Role Code (student): {role_codes['student']}\n\n"
            f"Admin Email: {inst_email}\n"
            f"Admin Username: {admin_user.username}\n"
            f"MindSpace Admin ID: {admin_user.application_id}\n"
            f"Role: Organization Administrator\n"
        ),
        body_html=org_html,
        category="organization_credentials",
        sender_override=org.sender_email,
    )
    record_audit(
        db,
        "register_organization",
        "organization",
        actor_user_id=admin_user.id,
        organization_id=org.id,
        resource_id=org.id,
        ip_address=ip,
    )
    return _issue_session_tokens(db, admin_user, mail_status=mail_status)


@router.post("/register/org-member", status_code=status.HTTP_201_CREATED)
def register_org_member(
    payload: OrgMemberRegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Connect a Student or Professor to an existing Organization via invitation or code."""
    email_lower = payload.email.lower().strip()
    if db.query(User).filter(or_(User.email == email_lower, User.username == payload.username.lower())).first():
        raise HTTPException(status_code=409, detail="Email or username is already registered.")

    org: Optional[Organization] = None
    invitation: Optional[Invitation] = None
    verified_via = "org_code"
    approved_immediately = False

    if payload.invitation_token:
        invitation = (
            db.query(Invitation)
            .filter(
                Invitation.token_hash == hash_token(payload.invitation_token),
                Invitation.status == "pending",
            )
            .first()
        )
        if not invitation or _ensure_aware(invitation.expires_at) < utcnow():
            raise HTTPException(status_code=400, detail="Invitation token is invalid or expired.")
        if invitation.email.lower() != email_lower:
            raise HTTPException(status_code=403, detail="This invitation belongs to a different email address.")
        if invitation.intended_role != payload.role:
            raise HTTPException(status_code=403, detail="Role does not match the organization invitation.")
        org = db.query(Organization).filter(Organization.id == invitation.organization_id).first()
        verified_via = "invitation"
        approved_immediately = True
    else:
        code = (payload.organization_code or "").strip().upper()
        if payload.organization_id:
            org = db.query(Organization).filter(Organization.id == payload.organization_id).first()
            if not org:
                raise HTTPException(status_code=404, detail="Selected organization was not found.")
            if org.organization_code != code:
                raise HTTPException(
                    status_code=403,
                    detail="The entered Organization Code does not match the selected organization.",
                )
        else:
            org = db.query(Organization).filter(Organization.organization_code == code).first()
            if not org:
                raise HTTPException(status_code=404, detail="Invalid organization code.")
        org_domain = org.institution_email.split("@")[-1].lower()
        user_domain = email_lower.split("@")[-1].lower()
        if org.auto_approve_domain and org_domain == user_domain:
            verified_via = "institution_domain"
            approved_immediately = True
        elif payload.role == "student" and org.organization_code == code:
            # Validated code allows immediate access unless org explicitly requires domain-only auto-approval
            verified_via = "org_code_verified"
            approved_immediately = True

    mentor_tag, mentor_uid = resolve_mentor_code(db, org, payload.department)
    app_id, _gen_un, _gen_pw = generate_mindspace_credentials(
        db,
        payload.role,
        org,
        mentor_code=mentor_tag,
        custom_username=payload.username.lower().strip(),
    )
    user = User(
        full_name=payload.full_name.strip(),
        username=payload.username.lower().strip(),
        application_id=app_id,
        email=email_lower,
        password_hash=hash_password(payload.password),
        role=payload.role,  # strictly student or professor via schema Literal
        preferred_language=payload.preferred_language,
        country=payload.country.strip(),
        age=payload.age,
        age_verified=payload.age >= 18,
        date_of_birth=payload.date_of_birth,
        mobile_number=payload.mobile_number,
        profile_photo_url=payload.profile_photo_url,
        pseudonymous_handle=_random_pseudonym(),
        email_verified=False,
        is_active=approved_immediately,
    )
    db.add(user)
    db.flush()

    membership = OrganizationMembership(
        organization_id=org.id,
        user_id=user.id,
        role_in_org=payload.role,
        status="approved" if approved_immediately else "pending",
        department=payload.department,
        mentoring_class=payload.mentoring_class,
        org_subrole=payload.org_subrole or ("Student" if payload.role == "student" else "Faculty Mentor"),
        availability_status="available",
        verified_via=verified_via,
    )
    db.add(membership)
    if invitation:
        invitation.status = "accepted"

    ip = request.client.host if request.client else None
    db.add(ConsentRecord(user_id=user.id, consent_type="privacy_policy", version="1.0", accepted=True, ip_address=ip))
    db.add(ConsentRecord(user_id=user.id, consent_type="terms_and_conditions", version="1.0", accepted=True, ip_address=ip))
    db.commit()
    db.refresh(user)

    mail_status = _send_verification_email(db, user, sender_override=org.sender_email)
    record_audit(
        db,
        "register_org_member",
        "organization_membership",
        actor_user_id=user.id,
        organization_id=org.id,
        resource_id=membership.id,
        ip_address=ip,
        details={"role": payload.role, "status": membership.status},
    )

    if not approved_immediately:
        return {
            "pending_approval": True,
            "message": "Your registration was received and is awaiting approval from your organization administrator.",
            "organization_name": org.name,
            "membership_status": "pending",
            "verification_mail_status": mail_status,
        }

    session = _issue_session_tokens(db, user, mail_status=mail_status)
    return {"pending_approval": False, **session.model_dump()}


@router.post("/register/send-otp")
def send_registration_otp(payload: SendRegisterOtpRequest, db: Session = Depends(get_db)):
    """Step 1 of Create Account: Validate College Code (for org members) and email a 6-digit OTP via org email."""
    email_lower = str(payload.email).lower().strip()
    if db.query(User).filter(func.lower(User.email) == email_lower, User.is_deleted.is_(False)).first():
        raise HTTPException(status_code=409, detail="This email address is already registered. Please sign in instead.")

    org: Optional[Organization] = None
    verified_code: Optional[str] = None
    if payload.belongs_to_org:
        code = (payload.organization_code or "").strip().upper()
        org, _mode = _resolve_org_by_role_code(db, code, payload.role, org_id=payload.organization_id)
        verified_code = code

    otp_code = f"{secrets.randbelow(900000) + 100000}"
    db.add(
        AuthToken(
            user_id=None,
            token_type="register_otp",
            token_hash=hash_token(f"{email_lower}:{otp_code}"),
            expires_at=utcnow() + timedelta(minutes=15),
            metadata_json={
                "email": email_lower,
                "belongs_to_org": payload.belongs_to_org,
                "organization_id": org.id if org else None,
                "organization_code": verified_code or (org.organization_code if org else None),
                "role": payload.role,
            },
        )
    )
    db.commit()

    sender = org.sender_email if org else None
    org_title = org.name if org else "MindSpace Platform"
    brand_sender, brand_phone = get_brand_contact(db)
    reg_otp_html = build_otp_email_html(
        recipient_label=email_lower,
        otp_code=otp_code,
        context_label=org_title,
        expires_minutes=15,
        extra_badge=f"College Code Verified: {org.organization_code}" if org else None,
        sender_email=sender or brand_sender,
        support_phone=brand_phone,
    )
    delivery = send_email(
        db=db,
        to_email=email_lower,
        subject=f"🔐 Confirm Your Email Address — MindSpace OTP ({org_title})",
        body_text=(
            f"Hello,\n\n"
            f"Use this 6-digit OTP to verify your email on MindSpace ({org_title}):\n"
            f"Registration OTP: {otp_code}\n\n"
            f"Organization: {org_title}\n"
            + (f"College Code Verified: {org.organization_code}\n" if org else "")
            + "This OTP expires in 15 minutes."
        ),
        body_html=reg_otp_html,
        category="registration_otp",
        sender_override=sender,
    )
    if delivery.get("status") == "failed":
        raise HTTPException(
            status_code=502,
            detail=f"Could not deliver OTP email ({delivery.get('error') or 'mail service error'}).",
        )
    return {
        "otp_sent": True,
        "email": email_lower,
        "organization_name": org_title,
        "sender_email": sender or get_settings().from_email,
        "delivery": delivery,
    }


@router.post("/register/verify-otp")
def verify_registration_otp(payload: VerifyRegisterOtpRequest, db: Session = Depends(get_db)):
    """Step 2 of Create Account: Verify the 6-digit email OTP and issue a registration completion token."""
    email_lower = str(payload.email).lower().strip()
    otp = payload.otp_code.strip()
    row = (
        db.query(AuthToken)
        .filter(
            AuthToken.token_hash == hash_token(f"{email_lower}:{otp}"),
            AuthToken.token_type == "register_otp",
            AuthToken.used_at.is_(None),
        )
        .order_by(AuthToken.created_at.desc())
        .first()
    )
    if not row or _ensure_aware(row.expires_at) < utcnow():
        raise HTTPException(status_code=400, detail="Invalid or expired OTP code. Please check and try again.")

    expected_code = (row.metadata_json or {}).get("organization_code")
    if expected_code and (payload.organization_code or "").strip().upper() != str(expected_code).upper():
        raise HTTPException(status_code=403, detail="College Code does not match the OTP request.")

    row.used_at = utcnow()
    verified_raw = generate_secure_token(24)
    db.add(
        AuthToken(
            user_id=None,
            token_type="otp_verified",
            token_hash=hash_token(verified_raw),
            expires_at=utcnow() + timedelta(minutes=30),
            metadata_json=row.metadata_json or {"email": email_lower},
        )
    )
    db.commit()
    return {
        "verified": True,
        "otp_verified_token": verified_raw,
        "email": email_lower,
        "organization_id": (row.metadata_json or {}).get("organization_id"),
    }


@router.post("/register/complete", status_code=status.HTTP_201_CREATED)
def complete_otp_registration(
    payload: CompleteOtpRegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Step 3: Submit details, generate structured MindSpace Application/User ID + default password, and email via org."""
    email_lower = str(payload.email).lower().strip()
    if db.query(User).filter(func.lower(User.email) == email_lower, User.is_deleted.is_(False)).first():
        raise HTTPException(status_code=409, detail="This email address is already registered.")

    vrow = (
        db.query(AuthToken)
        .filter(
            AuthToken.token_hash == hash_token(payload.otp_verified_token),
            AuthToken.token_type == "otp_verified",
            AuthToken.used_at.is_(None),
        )
        .first()
    )
    if not vrow or _ensure_aware(vrow.expires_at) < utcnow():
        raise HTTPException(status_code=400, detail="Email OTP verification has expired. Please verify your OTP again.")

    meta = vrow.metadata_json or {}
    if meta.get("email") != email_lower:
        raise HTTPException(status_code=403, detail="Verified email does not match submission email.")

    org: Optional[Organization] = None
    verified_via = "otp_email"
    if payload.belongs_to_org:
        code = (payload.organization_code or meta.get("organization_code") or "").strip().upper()
        org_id = payload.organization_id or meta.get("organization_id")
        org, verified_via = _resolve_org_by_role_code(db, code, payload.role, org_id=org_id)

    mentor_tag, mentor_uid = resolve_mentor_code(db, org, payload.department)
    app_id, gen_username, default_pw = generate_mindspace_credentials(
        db=db,
        role=payload.role,
        org=org,
        mentor_code=mentor_tag,
    )

    vrow.used_at = utcnow()
    user = User(
        full_name=payload.full_name.strip(),
        username=gen_username,
        application_id=app_id,
        email=email_lower,
        password_hash=hash_password(default_pw),
        role=payload.role,
        preferred_language=payload.preferred_language,
        country=payload.country.strip(),
        age=payload.age,
        age_verified=payload.age_confirmed_18_plus or payload.age >= 18,
        date_of_birth=payload.date_of_birth,
        mobile_number=payload.mobile_number,
        profile_photo_url=payload.profile_photo_url,
        pseudonymous_handle=_random_pseudonym(),
        email_verified=True,
        is_active=True,
    )
    db.add(user)
    db.flush()

    if org:
        db.add(
            OrganizationMembership(
                organization_id=org.id,
                user_id=user.id,
                role_in_org=payload.role,
                status="approved",
                department=payload.department or "Computer Engineering",
                mentoring_class=payload.mentoring_class,
                org_subrole=payload.org_subrole or payload.role.title(),
                availability_status="available",
                verified_via=verified_via,
            )
        )
        if payload.role == "student":
            db.add(
                StudentAssignment(
                    organization_id=org.id,
                    department=payload.department or "Computer Engineering",
                    student_user_id=user.id,
                    professor_user_id=mentor_uid,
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
                    photo_url=payload.profile_photo_url or "/assets/team/doctor_ananya.png",
                    experience_years=payload.experience_years,
                    qualifications=payload.qualifications or "Certified Campus Specialist",
                    hospital_or_clinic=org.name,
                    phone_number=payload.mobile_number or "+91-98200-00001",
                    email=email_lower,
                    is_platform_team=False,
                    availability_status="available",
                    bio=f"Verified campus {payload.role} supporting students at {org.name}.",
                    specializations_json=["Student Support", "Emotional Wellbeing"],
                    languages_json=["English", "Hindi"],
                    appointment_types_json=["video", "chat", "in_person"],
                    availability_slots_json=[
                        (now + timedelta(days=1, hours=2)).isoformat(),
                        (now + timedelta(days=1, hours=4)).isoformat(),
                    ],
                )
            )

    ip = request.client.host if request.client else None
    db.add(ConsentRecord(user_id=user.id, consent_type="privacy_policy", version="1.0", accepted=True, ip_address=ip))
    db.add(ConsentRecord(user_id=user.id, consent_type="terms_and_conditions", version="1.0", accepted=True, ip_address=ip))
    db.add(
        Notification(
            user_id=user.id,
            title="Welcome to MindSpace — Credentials Ready",
            message=f"Your MindSpace ID is {app_id}. Please change your default password anytime in Profile Settings.",
            category="account",
            action_url="/settings",
        )
    )
    db.commit()
    db.refresh(user)

    org_name = org.name if org else "MindSpace Platform"
    sender = org.sender_email if org else None
    id_label = "Student Application ID" if payload.role == "student" and org else "MindSpace User ID"
    role_title = payload.role.replace("_", " ").title()
    brand_sender, brand_phone = get_brand_contact(db)
    welcome_body = (
        f"🎉🎊 Congratulations {user.full_name}! 🥳\n\n"
        f"You have been successfully registered under {org_name} on MINDSPACE.\n\n"
        f"Registered Email: {email_lower}\n"
        f"Role: {role_title}\n"
        f"{id_label}: {app_id}\n"
        f"Username: {gen_username}\n"
        f"Default Password: {default_pw}\n\n"
        f"Sign in using your Email, Username ({gen_username}), or MindSpace ID ({app_id}) and your fixed Default Password, then change your password anytime inside Profile & Settings."
    )
    welcome_html = build_welcome_credentials_email_html(
        full_name=user.full_name,
        email=email_lower,
        role_label=role_title,
        application_id=app_id,
        username=gen_username,
        password=default_pw,
        org_name=org_name,
        id_label=id_label,
        role_code=((payload.organization_code or meta.get("organization_code")) if org else None),
        sender_email=sender or brand_sender,
        support_phone=brand_phone,
    )
    mail_status = send_email(
        db=db,
        to_email=email_lower,
        subject=f"🎉🎊 Welcome to {org_name} on MindSpace — Your User ID & Default Password",
        body_text=welcome_body,
        body_html=welcome_html,
        category="registration_credentials",
        sender_override=sender,
    )
    record_audit(
        db,
        "register_otp_complete",
        "user",
        actor_user_id=user.id,
        organization_id=org.id if org else None,
        resource_id=user.id,
        ip_address=ip,
        details={"role": user.role, "application_id": app_id},
    )
    session = _issue_session_tokens(db, user, mail_status=mail_status)
    return {
        "pending_approval": False,
        "application_id": app_id,
        "generated_username": gen_username,
        "email_sent_to": email_lower,
        "organization_name": org_name,
        **session.model_dump(),
    }


@router.post("/login", response_model=AuthSessionResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    """Authenticate with email, username, or MindSpace Application ID and password."""
    identifier = payload.email_or_username.lower().strip()
    user = (
        db.query(User)
        .filter(
            or_(
                func.lower(User.email) == identifier,
                func.lower(User.username) == identifier,
                func.lower(User.application_id) == identifier,
            ),
            User.is_deleted.is_(False),
        )
        .first()
    )
    if not user or not user.password_hash or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials.")
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is pending organization administrator approval or has been deactivated.",
        )

    ip = request.client.host if request.client else None
    record_audit(db, "login", "user", actor_user_id=user.id, resource_id=user.id, ip_address=ip)
    return _issue_session_tokens(db, user)


@router.post("/refresh", response_model=AuthSessionResponse)
def refresh_session(payload: RefreshRequest, db: Session = Depends(get_db)):
    """Rotate refresh token and return a fresh access session."""
    token_row = (
        db.query(AuthToken)
        .filter(
            AuthToken.token_hash == hash_token(payload.refresh_token),
            AuthToken.token_type == "refresh",
            AuthToken.used_at.is_(None),
        )
        .first()
    )
    if not token_row or _ensure_aware(token_row.expires_at) < utcnow():
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token invalid or expired.")
    user = db.query(User).filter(User.id == token_row.user_id, User.is_deleted.is_(False)).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account unavailable.")

    token_row.used_at = utcnow()
    db.commit()
    return _issue_session_tokens(db, user)


@router.post("/logout")
def logout(
    payload: Optional[RefreshRequest] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Revoke active refresh tokens for the user."""
    if payload and payload.refresh_token:
        row = (
            db.query(AuthToken)
            .filter(AuthToken.token_hash == hash_token(payload.refresh_token), AuthToken.user_id == current_user.id)
            .first()
        )
        if row and not row.used_at:
            row.used_at = utcnow()
    else:
        (
            db.query(AuthToken)
            .filter(
                AuthToken.user_id == current_user.id,
                AuthToken.token_type == "refresh",
                AuthToken.used_at.is_(None),
            )
            .update({"used_at": utcnow()})
        )
    db.commit()
    record_audit(db, "logout", "user", actor_user_id=current_user.id, resource_id=current_user.id)
    return {"message": "Signed out cleanly."}


@router.post("/verify-email")
def verify_email(payload: VerifyEmailRequest, db: Session = Depends(get_db)):
    """Verify a user's email address and mark organization official email verified for org_admins."""
    token_row = (
        db.query(AuthToken)
        .filter(
            AuthToken.token_hash == hash_token(payload.token),
            AuthToken.token_type == "email_verify",
            AuthToken.used_at.is_(None),
        )
        .first()
    )
    if not token_row or _ensure_aware(token_row.expires_at) < utcnow():
        raise HTTPException(status_code=400, detail="Verification token is invalid or expired.")

    user = db.query(User).filter(User.id == token_row.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    user.email_verified = True
    token_row.used_at = utcnow()
    if user.role == "org_admin":
        org = db.query(Organization).filter(Organization.institution_email == user.email).first()
        if org:
            org.official_email_verified = True
    db.commit()
    record_audit(db, "verify_email", "user", actor_user_id=user.id, resource_id=user.id)
    return {"verified": True, "message": "Email verified successfully."}


@router.post("/resend-verification")
def resend_verification(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Issue a new email verification link for the signed-in user."""
    if current_user.email_verified:
        return {"message": "Email is already verified."}
    status_info = _send_verification_email(db, current_user)
    return {"message": "Verification email dispatched.", "delivery": status_info}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """Generate a single-use password reset token and email it if the account exists."""
    settings = get_settings()
    user = db.query(User).filter(User.email == payload.email.lower().strip(), User.is_deleted.is_(False)).first()
    delivery = None
    if user:
        raw_token = generate_secure_token(32)
        db.add(
            AuthToken(
                user_id=user.id,
                token_type="password_reset",
                token_hash=hash_token(raw_token),
                expires_at=utcnow() + timedelta(minutes=30),
            )
        )
        db.commit()
        reset_url = f"{settings.frontend_url}/reset-password?token={raw_token}"
        brand_sender, brand_phone = get_brand_contact(db)
        reset_html = build_action_link_email_html(
            heading="Reset Your MindSpace Password 🔐",
            full_name=user.full_name,
            intro_text="We received a request to reset your MindSpace password. Click below to choose a new password, or ignore this email if you did not request it.",
            button_label="Reset My Password →",
            action_url=reset_url,
            token_label="Recovery Token",
            token_value=raw_token,
            expiry_note="Valid for 30 minutes (single-use)",
            sender_email=brand_sender,
            support_phone=brand_phone,
        )
        delivery = send_email(
            db=db,
            to_email=user.email,
            subject="🔐 Reset your MindSpace password",
            body_text=(
                f"Hello {user.full_name},\n\n"
                f"We received a request to reset your MindSpace password.\n"
                f"Open this link to choose a new password (expires in 30 minutes):\n{reset_url}\n\n"
                f"Recovery token: {raw_token}\n"
                f"If you did not request this, you can safely ignore this message."
            ),
            body_html=reset_html,
            category="password_reset",
        )
        record_audit(db, "forgot_password_requested", "user", actor_user_id=user.id, resource_id=user.id)

    return {
        "message": "If an account exists for that email, a password recovery link has been dispatched.",
        "delivery_mode": delivery["mode"] if delivery else settings.mail_status()["mode"],
    }


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    """Reset password using a valid single-use recovery token and immediately expire it."""
    token_row = (
        db.query(AuthToken)
        .filter(
            AuthToken.token_hash == hash_token(payload.token),
            AuthToken.token_type == "password_reset",
            AuthToken.used_at.is_(None),
        )
        .first()
    )
    if not token_row or _ensure_aware(token_row.expires_at) < utcnow():
        raise HTTPException(status_code=400, detail="Recovery token is invalid, expired, or already used.")

    user = db.query(User).filter(User.id == token_row.user_id, User.is_deleted.is_(False)).first()
    if not user:
        raise HTTPException(status_code=404, detail="Account not found.")

    user.password_hash = hash_password(payload.new_password)
    token_row.used_at = utcnow()
    # Revoke any active refresh sessions after password reset
    (
        db.query(AuthToken)
        .filter(
            AuthToken.user_id == user.id,
            AuthToken.token_type == "refresh",
            AuthToken.used_at.is_(None),
        )
        .update({"used_at": utcnow()})
    )
    db.commit()
    record_audit(db, "password_reset_completed", "user", actor_user_id=user.id, resource_id=user.id)
    return {"message": "Password reset successful. Please sign in with your new password."}


@router.get("/me", response_model=UserProfileResponse)
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Return the authenticated user's profile and organization context."""
    return _build_user_profile(db, current_user)


@router.get("/outbox/dev-preview")
def dev_outbox_preview(email: Optional[str] = Query(default=None), db: Session = Depends(get_db)):
    """Inspect local outbox messages strictly in development mode when SMTP/Resend is unconfigured."""
    settings = get_settings()
    if settings.environment != "development" and not settings.debug:
        raise HTTPException(status_code=403, detail="Outbox preview is disabled in production.")
    q = db.query(EmailOutbox).order_by(EmailOutbox.created_at.desc())
    if email:
        q = q.filter(EmailOutbox.recipient_email == email.lower().strip())
    rows = q.limit(10).all()
    return [
        {
            "id": r.id,
            "recipient_email": r.recipient_email,
            "sender_email": r.sender_email,
            "subject": r.subject,
            "body_text": r.body_text,
            "body_html": r.body_html,
            "category": r.category,
            "delivery_mode": r.delivery_mode,
            "delivery_status": r.delivery_status,
            "created_at": r.created_at,
        }
        for r in rows
    ]


# ==========================================
# REAL OAUTH 2.0 (GOOGLE, MICROSOFT, GITHUB)
# ==========================================


@router.get("/oauth/providers")
def oauth_providers():
    """Return honest configuration status and redirect URIs for OAuth 2.0 providers."""
    settings = get_settings()
    return {
        "providers": settings.oauth_provider_status(),
        "mail": settings.mail_status(),
        "all_api_keys_active": settings.all_api_keys_active(),
    }


def _oauth_authorize_url(provider: str, state: str) -> str:
    settings = get_settings()
    if provider == "google":
        params = {
            "client_id": settings.google_client_id,
            "redirect_uri": settings.google_redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "access_type": "offline",
            "prompt": "select_account",
        }
        return f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"
    if provider == "microsoft":
        params = {
            "client_id": settings.microsoft_client_id,
            "redirect_uri": settings.microsoft_redirect_uri,
            "response_type": "code",
            "scope": "openid email profile User.Read",
            "state": state,
            "response_mode": "query",
        }
        return f"https://login.microsoftonline.com/{settings.microsoft_tenant_id}/oauth2/v2.0/authorize?{urlencode(params)}"
    if provider == "github":
        params = {
            "client_id": settings.github_client_id,
            "redirect_uri": settings.github_redirect_uri,
            "scope": "read:user user:email",
            "state": state,
        }
        return f"https://github.com/login/oauth/authorize?{urlencode(params)}"
    raise HTTPException(status_code=404, detail="Unsupported OAuth provider.")


@router.get("/oauth/{provider}/start")
def oauth_start(provider: str, db: Session = Depends(get_db)):
    """Initiate OAuth 2.0 authorization redirect or explicitly report unconfigured provider."""
    provider_l = provider.lower()
    if provider_l not in {"google", "microsoft", "github"}:
        raise HTTPException(status_code=404, detail="Unknown OAuth provider.")

    status_map = get_settings().oauth_provider_status()
    info = status_map[provider_l]
    if not info["configured"]:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": "provider_not_configured",
                "provider": provider_l,
                "message": (
                    f"{provider_l.title()} OAuth is not configured on this server yet. "
                    f"Set {provider_l.upper()}_CLIENT_ID and {provider_l.upper()}_CLIENT_SECRET "
                    f"and register redirect URI: {info['redirect_uri']}"
                ),
                "required_redirect_uri": info["redirect_uri"],
            },
        )

    raw_state = generate_secure_token(24)
    db.add(
        AuthToken(
            user_id=None,
            token_type="oauth_state",
            token_hash=hash_token(raw_state),
            expires_at=utcnow() + timedelta(minutes=10),
            metadata_json={"provider": provider_l},
        )
    )
    db.commit()
    return {"authorization_url": _oauth_authorize_url(provider_l, raw_state), "provider": provider_l}


def _fetch_oauth_identity(provider: str, code: str) -> Dict[str, Any]:
    """Exchange OAuth authorization code for verified user identity from provider."""
    settings = get_settings()
    if provider == "google":
        token_resp = httpx.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "redirect_uri": settings.google_redirect_uri,
                "grant_type": "authorization_code",
            },
            timeout=15.0,
        )
        token_resp.raise_for_status()
        access_token = token_resp.json()["access_token"]
        profile = httpx.get(
            "https://openidconnect.googleapis.com/v1/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=15.0,
        )
        profile.raise_for_status()
        data = profile.json()
        return {
            "subject": str(data["sub"]),
            "email": data["email"].lower(),
            "name": data.get("name") or data["email"].split("@")[0],
            "avatar_url": data.get("picture"),
            "email_verified": bool(data.get("email_verified", True)),
        }

    if provider == "microsoft":
        token_resp = httpx.post(
            f"https://login.microsoftonline.com/{settings.microsoft_tenant_id}/oauth2/v2.0/token",
            data={
                "client_id": settings.microsoft_client_id,
                "client_secret": settings.microsoft_client_secret,
                "code": code,
                "redirect_uri": settings.microsoft_redirect_uri,
                "grant_type": "authorization_code",
            },
            timeout=15.0,
        )
        token_resp.raise_for_status()
        access_token = token_resp.json()["access_token"]
        profile = httpx.get(
            "https://graph.microsoft.com/v1.0/me",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=15.0,
        )
        profile.raise_for_status()
        data = profile.json()
        email = (data.get("mail") or data.get("userPrincipalName") or "").lower()
        return {
            "subject": str(data["id"]),
            "email": email,
            "name": data.get("displayName") or email.split("@")[0],
            "avatar_url": None,
            "email_verified": True,
        }

    if provider == "github":
        token_resp = httpx.post(
            "https://github.com/login/oauth/access_token",
            headers={"Accept": "application/json"},
            data={
                "client_id": settings.github_client_id,
                "client_secret": settings.github_client_secret,
                "code": code,
                "redirect_uri": settings.github_redirect_uri,
            },
            timeout=15.0,
        )
        token_resp.raise_for_status()
        access_token = token_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {access_token}", "Accept": "application/json"}
        user_resp = httpx.get("https://api.github.com/user", headers=headers, timeout=15.0)
        user_resp.raise_for_status()
        user_data = user_resp.json()
        email = (user_data.get("email") or "").lower()
        if not email:
            emails_resp = httpx.get("https://api.github.com/user/emails", headers=headers, timeout=15.0)
            emails_resp.raise_for_status()
            primary = next((e for e in emails_resp.json() if e.get("primary") and e.get("verified")), None)
            if not primary:
                primary = next((e for e in emails_resp.json() if e.get("verified")), None)
            if primary:
                email = primary["email"].lower()
        if not email:
            raise HTTPException(status_code=400, detail="GitHub account did not share a verified email address.")
        return {
            "subject": str(user_data["id"]),
            "email": email,
            "name": user_data.get("name") or user_data.get("login") or email.split("@")[0],
            "avatar_url": user_data.get("avatar_url"),
            "email_verified": True,
        }

    raise HTTPException(status_code=404, detail="Unsupported OAuth provider.")


@router.get("/oauth/{provider}/callback")
def oauth_callback(
    provider: str,
    code: Optional[str] = None,
    state: Optional[str] = None,
    error: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Handle OAuth 2.0 callback, verify state, upsert user, and redirect with short-lived exchange code."""
    settings = get_settings()
    provider_l = provider.lower()
    if error:
        return RedirectResponse(f"{settings.frontend_url}/oauth/callback?error={urlencode({'m': error})}")
    if not code or not state:
        raise HTTPException(status_code=400, detail="Missing OAuth code or state.")

    state_row = (
        db.query(AuthToken)
        .filter(
            AuthToken.token_hash == hash_token(state),
            AuthToken.token_type == "oauth_state",
            AuthToken.used_at.is_(None),
        )
        .first()
    )
    if not state_row or _ensure_aware(state_row.expires_at) < utcnow() or state_row.metadata_json.get("provider") != provider_l:
        raise HTTPException(status_code=400, detail="OAuth state verification failed or expired.")
    state_row.used_at = utcnow()
    db.commit()

    if not settings.oauth_provider_status().get(provider_l, {}).get("configured"):
        raise HTTPException(status_code=503, detail=f"{provider_l.title()} OAuth is not configured.")

    identity = _fetch_oauth_identity(provider_l, code)
    user = db.query(User).filter(User.email == identity["email"], User.is_deleted.is_(False)).first()
    if not user:
        base_un = identity["email"].split("@")[0][:30].replace(".", "_")
        user = User(
            full_name=identity["name"],
            username=f"{base_un}_{secrets.token_hex(2)}",
            email=identity["email"],
            password_hash=None,
            role="individual",
            preferred_language="en",
            country="India",
            age_verified=True,
            oauth_provider=provider_l,
            oauth_subject=identity["subject"],
            avatar_url=identity.get("avatar_url"),
            pseudonymous_handle=_random_pseudonym(),
            email_verified=identity["email_verified"],
            is_active=True,
        )
        db.add(user)
        db.flush()
        db.add(ConsentRecord(user_id=user.id, consent_type="privacy_policy", version="1.0", accepted=True))
        db.add(ConsentRecord(user_id=user.id, consent_type="terms_and_conditions", version="1.0", accepted=True))
    else:
        user.oauth_provider = user.oauth_provider or provider_l
        user.oauth_subject = user.oauth_subject or identity["subject"]
        if identity.get("email_verified"):
            user.email_verified = True

    exchange_code = generate_secure_token(24)
    db.add(
        AuthToken(
            user_id=user.id,
            token_type="oauth_exchange",
            token_hash=hash_token(exchange_code),
            expires_at=utcnow() + timedelta(minutes=2),
        )
    )
    db.commit()
    record_audit(db, "oauth_login", "user", actor_user_id=user.id, resource_id=user.id, details={"provider": provider_l})
    return RedirectResponse(f"{settings.frontend_url}/oauth/callback?code={exchange_code}")


@router.post("/oauth/exchange", response_model=AuthSessionResponse)
def oauth_exchange(payload: OAuthExchangeRequest, db: Session = Depends(get_db)):
    """Exchange short-lived one-time OAuth callback code for MindSpace JWT session."""
    row = (
        db.query(AuthToken)
        .filter(
            AuthToken.token_hash == hash_token(payload.code),
            AuthToken.token_type == "oauth_exchange",
            AuthToken.used_at.is_(None),
        )
        .first()
    )
    if not row or _ensure_aware(row.expires_at) < utcnow():
        raise HTTPException(status_code=400, detail="OAuth exchange code is invalid or expired.")
    row.used_at = utcnow()
    user = db.query(User).filter(User.id == row.user_id, User.is_deleted.is_(False)).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=403, detail="Account inactive or unavailable.")
    db.commit()
    return _issue_session_tokens(db, user)
