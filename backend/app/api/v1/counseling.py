"""Counselor matching, appointment booking, rescheduling/cancellation, and encrypted online session room."""

from __future__ import annotations

import secrets
from datetime import datetime, timedelta
from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.config import get_settings
from app.core.database import get_db
from app.core.email import get_brand_contact, send_email
from app.core.email_templates import build_session_notice_email_html
from app.core.security import (
    decrypt_sensitive_text,
    encrypt_sensitive_text,
    get_current_user,
    get_optional_user,
    require_roles,
    utcnow,
)
from app.models.counseling import Appointment, CounselingSessionMessage, CounselorProfile, UrgentRequest
from app.models.organization import OrganizationMembership, TemporaryDutyAssignment
from app.models.system import Notification
from app.models.user import User

router = APIRouter(prefix="/counseling", tags=["Counselors & Appointments"])


class BookAppointmentRequest(BaseModel):
    counselor_id: str
    appointment_type: Literal["video", "chat", "in_person"] = "video"
    scheduled_start: datetime
    reason: Optional[str] = Field(default=None, max_length=500)
    urgency_level: Literal["standard", "priority"] = "standard"


class UpdateAppointmentRequest(BaseModel):
    action: Literal["reschedule", "cancel", "complete"]
    new_scheduled_start: Optional[datetime] = None


class SessionMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1500)


class CounselorProfileUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=150)
    bio: Optional[str] = Field(default=None, max_length=1200)
    photo_url: Optional[str] = None
    experience_years: Optional[int] = Field(default=None, ge=0, le=60)
    qualifications: Optional[str] = Field(default=None, max_length=255)
    hospital_or_clinic: Optional[str] = Field(default=None, max_length=200)
    phone_number: Optional[str] = Field(default=None, max_length=40)
    specializations: Optional[List[str]] = None
    languages: Optional[List[str]] = None
    appointment_types: Optional[List[str]] = None
    availability_slots: Optional[List[str]] = None
    is_accepting: Optional[bool] = None
    availability_status: Optional[Literal["available", "lunch_break", "tea_break", "on_leave", "not_available"]] = None


class ShareMeetLinkRequest(BaseModel):
    google_meet_link: str = Field(..., min_length=10, max_length=512)
    message: Optional[str] = Field(default=None, max_length=500)


class UrgentCareRequest(BaseModel):
    requested_role: Literal["doctor", "counselor", "desk_mentor"] = "doctor"
    preferred_counselor_id: Optional[str] = None
    note: Optional[str] = Field(default=None, max_length=500)


def _active_counselor_profiles(db: Session) -> List[CounselorProfile]:
    """Return CounselorProfile rows whose owner accounts are active and not soft-deleted."""
    rows = db.query(CounselorProfile).filter(CounselorProfile.is_accepting.is_(True)).all()
    if not rows:
        return []
    user_ids = [c.user_id for c in rows if c.user_id]
    active_uids = {
        u.id
        for u in db.query(User.id)
        .filter(User.id.in_(user_ids), User.is_active.is_(True), User.is_deleted.is_(False))
        .all()
    }
    return [c for c in rows if (not c.user_id) or (c.user_id in active_uids)]


def _serialize_counselor(c: CounselorProfile) -> dict:
    return {
        "id": c.id,
        "user_id": c.user_id,
        "organization_id": c.organization_id,
        "full_name": c.full_name,
        "title": c.title,
        "role_category": c.role_category,
        "photo_url": c.photo_url,
        "experience_years": c.experience_years,
        "qualifications": c.qualifications,
        "hospital_or_clinic": c.hospital_or_clinic,
        "phone_number": c.phone_number,
        "email": c.email,
        "is_platform_team": c.is_platform_team,
        "availability_status": c.availability_status,
        "bio": c.bio,
        "specializations": c.specializations_json,
        "languages": c.languages_json,
        "appointment_types": c.appointment_types_json,
        "availability_slots": c.availability_slots_json,
        "rating": c.rating,
        "is_accepting": c.is_accepting,
    }


@router.get("/counselors")
def list_counselors(
    language: Optional[str] = Query(default=None),
    specialization: Optional[str] = Query(default=None),
    appointment_type: Optional[str] = Query(default=None),
    role_category: Optional[str] = Query(default=None),
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    """Browse counselors, doctors, and desk mentors (Platform Care Team for Individuals; Org + Platform for org members)."""
    user_org_id: Optional[str] = None
    if current_user:
        m = (
            db.query(OrganizationMembership)
            .filter(OrganizationMembership.user_id == current_user.id, OrganizationMembership.status == "approved")
            .first()
        )
        if m:
            user_org_id = m.organization_id

    rows = _active_counselor_profiles(db)
    results = []
    for c in rows:
        if user_org_id:
            if c.organization_id and c.organization_id != user_org_id and not c.is_platform_team:
                continue
        else:
            if not c.is_platform_team:
                continue
        if language and not any(language.lower() in lang.lower() for lang in c.languages_json):
            continue
        if specialization and not any(specialization.lower() in sp.lower() for sp in c.specializations_json):
            continue
        if appointment_type and appointment_type not in c.appointment_types_json:
            continue
        if role_category and c.role_category != role_category:
            continue
        results.append(_serialize_counselor(c))
    return results


@router.get("/appointments")
def list_my_appointments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return appointments for the current student/individual or counselor."""
    if current_user.role in {"counselor", "doctor"}:
        c_prof = db.query(CounselorProfile).filter(CounselorProfile.user_id == current_user.id).first()
        if not c_prof:
            return []
        appts = (
            db.query(Appointment)
            .filter(Appointment.counselor_id == c_prof.id)
            .order_by(Appointment.scheduled_start.asc())
            .all()
        )
    else:
        appts = (
            db.query(Appointment)
            .filter(Appointment.student_user_id == current_user.id)
            .order_by(Appointment.scheduled_start.asc())
            .all()
        )

    counselors = {c.id: c for c in db.query(CounselorProfile).all()}
    users = {u.id: u for u in db.query(User).all()}
    return [
        {
            "id": a.id,
            "counselor_id": a.counselor_id,
            "counselor_name": counselors[a.counselor_id].full_name if a.counselor_id in counselors else "Counselor",
            "counselor_photo": counselors[a.counselor_id].photo_url if a.counselor_id in counselors else None,
            "counselor_phone": counselors[a.counselor_id].phone_number if a.counselor_id in counselors else None,
            "student_user_id": a.student_user_id,
            "student_name": users[a.student_user_id].full_name if a.student_user_id in users else "Student",
            "appointment_type": a.appointment_type,
            "scheduled_start": a.scheduled_start,
            "scheduled_end": a.scheduled_end,
            "status": a.status,
            "meeting_link": a.meeting_link,
            "external_meet_link": a.external_meet_link,
            "meet_link_shared_at": a.meet_link_shared_at,
            "urgency_level": a.urgency_level,
            "reason": decrypt_sensitive_text(a.encrypted_reason) if a.encrypted_reason else None,
        }
        for a in appts
    ]


@router.post("/appointments", status_code=201)
def book_appointment(
    payload: BookAppointmentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Confirm a counseling appointment slot and notify both student and counselor."""
    counselor = db.query(CounselorProfile).filter(CounselorProfile.id == payload.counselor_id).first()
    if not counselor:
        raise HTTPException(status_code=404, detail="Counselor profile not found.")
    if payload.appointment_type not in counselor.appointment_types_json:
        raise HTTPException(status_code=400, detail="Selected counselor does not offer this appointment type.")

    end_time = payload.scheduled_start + timedelta(minutes=45)
    conflict = (
        db.query(Appointment)
        .filter(
            Appointment.counselor_id == counselor.id,
            Appointment.scheduled_start == payload.scheduled_start,
            Appointment.status.in_(["confirmed", "rescheduled"]),
        )
        .first()
    )
    if conflict:
        raise HTTPException(status_code=409, detail="This time slot was just reserved. Please pick another slot.")

    membership = (
        db.query(OrganizationMembership)
        .filter(OrganizationMembership.user_id == current_user.id, OrganizationMembership.status == "approved")
        .first()
    )
    settings = get_settings()
    room_code = secrets.token_urlsafe(8)
    appt = Appointment(
        student_user_id=current_user.id,
        counselor_id=counselor.id,
        organization_id=membership.organization_id if membership else counselor.organization_id,
        appointment_type=payload.appointment_type,
        scheduled_start=payload.scheduled_start,
        scheduled_end=end_time,
        status="confirmed",
        meeting_link=f"{settings.frontend_url}/counseling/session/{room_code}",
        encrypted_reason=encrypt_sensitive_text(payload.reason) if payload.reason else None,
        urgency_level=payload.urgency_level,
    )
    db.add(appt)
    db.flush()
    appt.meeting_link = f"{settings.frontend_url}/counseling/session/{appt.id}"

    db.add(
        Notification(
            user_id=current_user.id,
            title="Counselor Session Confirmed",
            message=f"Your {payload.appointment_type} session with {counselor.full_name} is confirmed for {payload.scheduled_start.strftime('%b %d, %H:%M UTC')}.",
            category="appointment",
            action_url=f"/counseling/session/{appt.id}",
        )
    )
    if counselor.user_id:
        db.add(
            Notification(
                user_id=counselor.user_id,
                title="New Counseling Appointment",
                message=f"New {payload.appointment_type} appointment ({payload.urgency_level}) scheduled for {payload.scheduled_start.strftime('%b %d, %H:%M UTC')}.",
                category="appointment",
                action_url="/counselor/portal",
            )
        )
    db.commit()
    db.refresh(appt)

    brand_sender, brand_phone = get_brand_contact(db)
    appt_html = build_session_notice_email_html(
        heading="📅 Counseling Session Confirmed ✨",
        greeting_name=current_user.full_name,
        summary_text=f"Your {payload.appointment_type} counseling session with {counselor.full_name} is confirmed.",
        details=[
            ("Counselor", counselor.full_name, False),
            ("Session Format", payload.appointment_type.title(), False),
            ("Scheduled Date & Time", payload.scheduled_start.strftime("%Y-%m-%d %H:%M UTC"), True),
            ("Urgency", payload.urgency_level.title(), False),
        ],
        cta_label="Join MindSpace Session Room →",
        cta_url=appt.meeting_link,
        sender_email=brand_sender,
        support_phone=brand_phone,
    )
    send_email(
        db=db,
        to_email=current_user.email,
        subject="📅 MindSpace Counseling Session Confirmed ✨",
        body_text=(
            f"Hello {current_user.full_name},\n\n"
            f"Your {payload.appointment_type} counseling session with {counselor.full_name} is confirmed.\n"
            f"Date/Time: {payload.scheduled_start.isoformat()}\n"
            f"Session Link: {appt.meeting_link}"
        ),
        body_html=appt_html,
        category="appointment_confirmation",
    )
    record_audit(db, "book_appointment", "appointment", actor_user_id=current_user.id, resource_id=appt.id)
    return {
        "id": appt.id,
        "status": appt.status,
        "meeting_link": appt.meeting_link,
        "scheduled_start": appt.scheduled_start,
        "scheduled_end": appt.scheduled_end,
    }


@router.patch("/appointments/{appointment_id}")
def update_appointment(
    appointment_id: str,
    payload: UpdateAppointmentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found.")

    c_prof = db.query(CounselorProfile).filter(CounselorProfile.id == appt.counselor_id).first()
    is_counselor = bool(c_prof and c_prof.user_id == current_user.id)
    if appt.student_user_id != current_user.id and not is_counselor:
        raise HTTPException(status_code=403, detail="Not authorized to modify this appointment.")

    if payload.action == "cancel":
        appt.status = "cancelled"
    elif payload.action == "complete":
        if not is_counselor:
            raise HTTPException(status_code=403, detail="Only the counselor can mark a session completed.")
        appt.status = "completed"
    elif payload.action == "reschedule":
        if not payload.new_scheduled_start:
            raise HTTPException(status_code=400, detail="Provide new_scheduled_start when rescheduling.")
        appt.scheduled_start = payload.new_scheduled_start
        appt.scheduled_end = payload.new_scheduled_start + timedelta(minutes=45)
        appt.status = "rescheduled"

    db.commit()
    record_audit(
        db,
        f"appointment_{payload.action}",
        "appointment",
        actor_user_id=current_user.id,
        resource_id=appt.id,
    )
    return {"id": appt.id, "status": appt.status, "scheduled_start": appt.scheduled_start}


@router.get("/appointments/{appointment_id}/messages")
def list_session_messages(
    appointment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found.")
    c_prof = db.query(CounselorProfile).filter(CounselorProfile.id == appt.counselor_id).first()
    if appt.student_user_id != current_user.id and not (c_prof and c_prof.user_id == current_user.id):
        raise HTTPException(status_code=403, detail="Access restricted to appointment participants.")

    rows = (
        db.query(CounselingSessionMessage)
        .filter(CounselingSessionMessage.appointment_id == appt.id)
        .order_by(CounselingSessionMessage.created_at.asc())
        .all()
    )
    users = {u.id: u.full_name for u in db.query(User).all()}
    return [
        {
            "id": r.id,
            "sender_user_id": r.sender_user_id,
            "sender_name": users.get(r.sender_user_id, "Participant"),
            "message": decrypt_sensitive_text(r.encrypted_message),
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.post("/appointments/{appointment_id}/messages", status_code=201)
def send_session_message(
    appointment_id: str,
    payload: SessionMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found.")
    c_prof = db.query(CounselorProfile).filter(CounselorProfile.id == appt.counselor_id).first()
    if appt.student_user_id != current_user.id and not (c_prof and c_prof.user_id == current_user.id):
        raise HTTPException(status_code=403, detail="Access restricted to appointment participants.")

    msg = CounselingSessionMessage(
        appointment_id=appt.id,
        sender_user_id=current_user.id,
        encrypted_message=encrypt_sensitive_text(payload.message.strip()),
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return {
        "id": msg.id,
        "sender_user_id": current_user.id,
        "sender_name": current_user.full_name,
        "message": payload.message.strip(),
        "created_at": msg.created_at,
    }


@router.post("/appointments/{appointment_id}/share-meet-link")
def share_google_meet_link(
    appointment_id: str,
    payload: ShareMeetLinkRequest,
    current_user: User = Depends(require_roles(["counselor", "doctor"])),
    db: Session = Depends(get_db),
):
    """Counselor or Doctor shares a Google Meet link directly with the booked student."""
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found.")
    c_prof = db.query(CounselorProfile).filter(CounselorProfile.id == appt.counselor_id).first()
    if not c_prof or c_prof.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the assigned counselor can share the Meet link.")

    link = payload.google_meet_link.strip()
    if not (link.startswith("https://") or link.startswith("http://")):
        raise HTTPException(status_code=400, detail="Provide a valid Meet URL starting with https://")

    appt.external_meet_link = link
    appt.meet_link_shared_at = utcnow()
    note_msg = payload.message or f"Hello! Here is our Google Meet link for our session: {link}"

    db.add(
        CounselingSessionMessage(
            appointment_id=appt.id,
            sender_user_id=current_user.id,
            encrypted_message=encrypt_sensitive_text(note_msg),
        )
    )
    db.add(
        Notification(
            user_id=appt.student_user_id,
            title="Google Meet Link Shared by Counselor",
            message=f"{c_prof.full_name} shared a Google Meet link for your appointment: {link}",
            category="google_meet",
            action_url=f"/counseling/session/{appt.id}",
        )
    )
    db.commit()

    student = db.query(User).filter(User.id == appt.student_user_id).first()
    if student:
        brand_sender, brand_phone = get_brand_contact(db)
        meet_html = build_session_notice_email_html(
            heading="🎥 Google Meet Session Link Ready ✨",
            greeting_name=student.full_name,
            summary_text=f"{c_prof.full_name} has shared the Google Meet link for your upcoming MindSpace counseling appointment.",
            details=[
                ("Counselor", c_prof.full_name, False),
                ("Counselor Note", note_msg, False),
                ("Google Meet Link", link, True),
            ],
            cta_label="Join Google Meet Session →",
            cta_url=link,
            sender_email=brand_sender,
            support_phone=brand_phone,
        )
        send_email(
            db=db,
            to_email=student.email,
            subject="🎥 Your MindSpace Google Meet Session Link",
            body_text=f"Hello {student.full_name},\n\n{c_prof.full_name} shared your Google Meet link:\n{link}\n\nNote: {note_msg}",
            body_html=meet_html,
            category="google_meet_link",
        )
    return {"appointment_id": appt.id, "external_meet_link": link, "meet_link_shared_at": appt.meet_link_shared_at}


@router.post("/urgent-request", status_code=201)
def create_urgent_request(
    payload: UrgentCareRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Route a 5-minute SLA urgent request: preferred -> available campus peer -> available app platform counselor/doctor."""
    membership = (
        db.query(OrganizationMembership)
        .filter(OrganizationMembership.user_id == current_user.id, OrganizationMembership.status == "approved")
        .first()
    )
    org_id = membership.organization_id if membership else None

    all_profs = _active_counselor_profiles(db)
    assigned: Optional[CounselorProfile] = None
    escalation_note = "Assigned directly to requested available specialist."

    if payload.preferred_counselor_id:
        pref = next((p for p in all_profs if p.id == payload.preferred_counselor_id), None)
        if pref and pref.availability_status == "available":
            assigned = pref
        elif pref:
            escalation_note = (
                f"{pref.full_name} is currently '{pref.availability_status.replace('_', ' ')}'; "
                "routed automatically to the nearest available specialist."
            )

    if not assigned and org_id:
        # 1. Try same role in campus org
        assigned = next(
            (
                p
                for p in all_profs
                if p.organization_id == org_id and p.role_category == payload.requested_role and p.availability_status == "available"
            ),
            None,
        )
        # 2. Try any available counselor/doctor in same campus org
        if not assigned:
            assigned = next(
                (p for p in all_profs if p.organization_id == org_id and p.availability_status == "available"),
                None,
            )
            if assigned:
                escalation_note = "Preferred role busy on campus; routed to nearest available campus counselor/doctor."

    # 3. Check if an App Team specialist is temporarily assigned to this organization via Duty Roster
    if not assigned and org_id:
        active_duty_uids = [
            d.assigned_user_id
            for d in db.query(TemporaryDutyAssignment)
            .filter(TemporaryDutyAssignment.organization_id == org_id, TemporaryDutyAssignment.status == "active")
            .all()
        ]
        if active_duty_uids:
            assigned = next(
                (
                    p
                    for p in all_profs
                    if p.user_id in active_duty_uids and p.availability_status == "available"
                ),
                None,
            )
            if assigned:
                escalation_note = "No campus specialist available; routed to Temporarily Assigned MindSpace Application Specialist (5-min SLA)."

    # 4. Fallback to general MindSpace App Platform Care Team
    if not assigned:
        assigned = next(
            (
                p
                for p in all_profs
                if p.is_platform_team and p.role_category == payload.requested_role and p.availability_status == "available"
            ),
            None,
        ) or next((p for p in all_profs if p.is_platform_team and p.availability_status == "available"), None)
        if org_id and assigned:
            escalation_note = "Campus specialists currently on break/leave; escalated immediately to MindSpace Platform Care Team (5-min SLA)."

    due_by = utcnow() + timedelta(minutes=5)
    req = UrgentRequest(
        student_user_id=current_user.id,
        organization_id=org_id,
        requested_role=payload.requested_role,
        target_counselor_id=payload.preferred_counselor_id,
        assigned_counselor_id=assigned.id if assigned else None,
        escalated_reason=escalation_note,
        note=payload.note,
        status="dispatched",
        response_sla_minutes=5,
        due_by=due_by,
    )
    db.add(req)
    if assigned and assigned.user_id:
        db.add(
            Notification(
                user_id=assigned.user_id,
                title="URGENT 5-Min Student Support Request",
                message=f"{current_user.full_name} requested urgent {payload.requested_role.replace('_', ' ')} assistance. Please attend within 5 minutes.",
                category="urgent_care",
                action_url="/counselor/portal",
            )
        )
    db.commit()
    db.refresh(req)

    return {
        "id": req.id,
        "status": req.status,
        "response_sla_minutes": 5,
        "due_by": req.due_by,
        "escalation_note": escalation_note,
        "assigned_specialist": _serialize_counselor(assigned) if assigned else None,
    }


@router.get("/urgent-requests")
def list_urgent_requests(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role in {"counselor", "doctor"}:
        prof = db.query(CounselorProfile).filter(CounselorProfile.user_id == current_user.id).first()
        rows = (
            db.query(UrgentRequest)
            .filter(UrgentRequest.assigned_counselor_id == (prof.id if prof else "__none__"))
            .order_by(UrgentRequest.created_at.desc())
            .limit(20)
            .all()
        )
    else:
        rows = (
            db.query(UrgentRequest)
            .filter(UrgentRequest.student_user_id == current_user.id)
            .order_by(UrgentRequest.created_at.desc())
            .limit(20)
            .all()
        )
    counselors = {c.id: c for c in db.query(CounselorProfile).all()}
    users = {u.id: u for u in db.query(User).all()}
    return [
        {
            "id": r.id,
            "requested_role": r.requested_role,
            "student_name": users[r.student_user_id].full_name if r.student_user_id in users else "Student",
            "assigned_specialist": _serialize_counselor(counselors[r.assigned_counselor_id])
            if r.assigned_counselor_id in counselors
            else None,
            "escalation_note": r.escalated_reason,
            "note": r.note,
            "status": r.status,
            "response_sla_minutes": r.response_sla_minutes,
            "due_by": r.due_by,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.patch("/urgent-requests/{request_id}/attend")
def attend_urgent_request(
    request_id: str,
    current_user: User = Depends(require_roles(["counselor", "doctor"])),
    db: Session = Depends(get_db),
):
    row = db.query(UrgentRequest).filter(UrgentRequest.id == request_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Urgent request not found.")
    row.status = "accepted"
    row.attended_at = utcnow()
    db.add(
        Notification(
            user_id=row.student_user_id,
            title="Urgent Support Attended",
            message=f"{current_user.full_name} has accepted your urgent support request and is ready to connect.",
            category="urgent_care",
            action_url="/booking",
        )
    )
    db.commit()
    return {"id": row.id, "status": row.status, "attended_at": row.attended_at}


def _get_or_create_counselor_profile(db: Session, current_user: User) -> CounselorProfile:
    prof = db.query(CounselorProfile).filter(CounselorProfile.user_id == current_user.id).first()
    if prof:
        return prof
    mem = (
        db.query(OrganizationMembership)
        .filter(OrganizationMembership.user_id == current_user.id, OrganizationMembership.status == "approved")
        .first()
    )
    now = utcnow().replace(minute=0, second=0, microsecond=0)
    slots = [
        (now + timedelta(days=1, hours=2)).isoformat(),
        (now + timedelta(days=1, hours=5)).isoformat(),
        (now + timedelta(days=2, hours=3)).isoformat(),
    ]
    prof = CounselorProfile(
        user_id=current_user.id,
        organization_id=mem.organization_id if mem else None,
        full_name=current_user.full_name,
        title=f"{current_user.role.title()} — MindSpace Care",
        role_category="doctor" if current_user.role == "doctor" else "counselor",
        photo_url=current_user.profile_photo_url or (
            "/assets/team/doctor_ananya.png" if current_user.role == "doctor" else "/assets/team/counselor_meera.png"
        ),
        experience_years=5,
        qualifications="Certified Wellness Specialist",
        hospital_or_clinic="MindSpace Care Center",
        phone_number=current_user.mobile_number or "+91-9820011223",
        email=current_user.email,
        is_platform_team=bool(current_user.is_app_team),
        availability_status=current_user.availability_status or "available",
        bio=f"Supporting student wellbeing as a MindSpace {current_user.role}.",
        specializations_json=["Student Wellbeing", "Emotional Balance"],
        languages_json=["English", "Hindi"],
        appointment_types_json=["video", "chat", "in_person"],
        availability_slots_json=slots,
    )
    db.add(prof)
    db.commit()
    db.refresh(prof)
    return prof


@router.get("/counselor/portal")
def get_counselor_portal(
    current_user: User = Depends(require_roles(["counselor", "doctor"])),
    db: Session = Depends(get_db),
):
    prof = _get_or_create_counselor_profile(db, current_user)
    appts = list_my_appointments(current_user=current_user, db=db)
    urgent = list_urgent_requests(current_user=current_user, db=db)
    return {"profile": _serialize_counselor(prof), "appointments": appts, "urgent_requests": urgent}


@router.patch("/counselor/profile")
def update_counselor_profile(
    payload: CounselorProfileUpdateRequest,
    current_user: User = Depends(require_roles(["counselor", "doctor"])),
    db: Session = Depends(get_db),
):
    prof = _get_or_create_counselor_profile(db, current_user)
    if payload.title is not None:
        prof.title = payload.title
    if payload.bio is not None:
        prof.bio = payload.bio
    if payload.photo_url is not None:
        if not payload.photo_url.strip():
            raise HTTPException(status_code=400, detail="Profile photo is mandatory for counselors and doctors.")
        prof.photo_url = payload.photo_url.strip()
        current_user.profile_photo_url = prof.photo_url
    if payload.experience_years is not None:
        prof.experience_years = payload.experience_years
    if payload.qualifications is not None:
        prof.qualifications = payload.qualifications
    if payload.hospital_or_clinic is not None:
        prof.hospital_or_clinic = payload.hospital_or_clinic
    if payload.phone_number is not None:
        prof.phone_number = payload.phone_number
    if payload.specializations is not None:
        prof.specializations_json = payload.specializations
    if payload.languages is not None:
        prof.languages_json = payload.languages
    if payload.appointment_types is not None:
        prof.appointment_types_json = payload.appointment_types
    if payload.availability_slots is not None:
        prof.availability_slots_json = payload.availability_slots
    if payload.is_accepting is not None:
        prof.is_accepting = payload.is_accepting
    if payload.availability_status is not None:
        prof.availability_status = payload.availability_status
    db.commit()
    db.refresh(prof)
    return _serialize_counselor(prof)
