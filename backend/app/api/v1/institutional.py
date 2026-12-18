"""Institutional supervision cohort division, HOD/Principal/Admin hierarchy reports, campus surveys, and 1-on-1/group chat."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.database import get_db
from app.core.security import decrypt_sensitive_text, encrypt_sensitive_text, get_current_user, require_roles
from app.models.analytics import DailyCheckin
from app.models.community import ResourceInteraction
from app.models.institutional import (
    CampusSurvey,
    CampusSurveyResponse,
    DirectChatMessage,
    GroupChatMessage,
    HierarchyReport,
    StudentAssignment,
)
from app.models.organization import Organization, OrganizationMembership
from app.models.system import Notification
from app.models.user import User

router = APIRouter(prefix="/institutional", tags=["Supervision, Hierarchy & Chat"])


def _get_membership(db: Session, user_id: str) -> Optional[OrganizationMembership]:
    return (
        db.query(OrganizationMembership)
        .filter(OrganizationMembership.user_id == user_id, OrganizationMembership.status == "approved")
        .order_by(OrganizationMembership.joined_at.desc())
        .first()
    )


def _sync_department_assignments(db: Session, org_id: str) -> None:
    """Ensure every approved student in the org is assigned round-robin across professors, counselors, and doctors."""
    students = (
        db.query(OrganizationMembership)
        .filter(
            OrganizationMembership.organization_id == org_id,
            OrganizationMembership.role_in_org == "student",
            OrganizationMembership.status == "approved",
        )
        .all()
    )
    profs = [
        m.user_id
        for m in db.query(OrganizationMembership).filter(
            OrganizationMembership.organization_id == org_id,
            OrganizationMembership.role_in_org == "professor",
            OrganizationMembership.status == "approved",
        )
    ]
    counselors = [
        m.user_id
        for m in db.query(OrganizationMembership).filter(
            OrganizationMembership.organization_id == org_id,
            OrganizationMembership.role_in_org == "counselor",
            OrganizationMembership.status == "approved",
        )
    ]
    doctors = [
        m.user_id
        for m in db.query(OrganizationMembership).filter(
            OrganizationMembership.organization_id == org_id,
            OrganizationMembership.role_in_org == "doctor",
            OrganizationMembership.status == "approved",
        )
    ]

    existing = {a.student_user_id: a for a in db.query(StudentAssignment).filter(StudentAssignment.organization_id == org_id).all()}
    changed = False
    for idx, sm in enumerate(students):
        if sm.user_id not in existing:
            db.add(
                StudentAssignment(
                    organization_id=org_id,
                    department=sm.department or "Computer Engineering",
                    student_user_id=sm.user_id,
                    professor_user_id=profs[idx % len(profs)] if profs else None,
                    counselor_user_id=counselors[idx % len(counselors)] if counselors else None,
                    doctor_user_id=doctors[idx % len(doctors)] if doctors else None,
                )
            )
            changed = True
    if changed:
        db.commit()


class EscalateStudentRequest(BaseModel):
    note: str = Field(..., min_length=4, max_length=1000)


class ResolveStudentRequest(BaseModel):
    resolution_summary: str = Field(..., min_length=4, max_length=1000)


class HierarchyReportCreateRequest(BaseModel):
    target_tier: Literal["hod", "principal", "org_admin", "app_admin"] = "hod"
    report_type: Literal["wellbeing_summary", "resource_request", "issue_resolved_summary", "department_analytics"] = "wellbeing_summary"
    title: str = Field(..., min_length=3, max_length=200)
    summary_text: str = Field(..., min_length=5, max_length=2000)
    department: Optional[str] = None
    metrics_json: Dict[str, Any] = Field(default_factory=dict)


class HierarchyDecisionRequest(BaseModel):
    action: Literal["approve", "reject", "escalate_to_principal", "forward_to_admin"]


class CampusSurveyCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(default="", max_length=1000)
    questions: List[str] = Field(..., min_length=1, max_length=15)


class CampusSurveySubmitRequest(BaseModel):
    answers: Dict[str, str]


class ChatSendRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1500)


def _platform_org_id(db: Session) -> str:
    """Ensure the internal non-public platform organization row exists for app-team assignments/surveys."""
    pid = "org-platform-mindspace"
    if not db.query(Organization).filter(Organization.id == pid).first():
        db.add(
            Organization(
                id=pid,
                name="MindSpace Application Platform",
                org_type="Other Organization",
                institution_email="platform@mindspace.internal",
                contact_person="Yuvraj Patil",
                designation="Administration Owner",
                official_contact_number="+91-7262039577",
                address="MindSpace Platform Core",
                country="India",
                state="Maharashtra",
                city="Mumbai",
                logo_url="/mindspace-poster-logo.png",
                organization_code="MS-PLATFORM",
                sender_email="noreply@mindspace.edu.example",
                official_email_verified=True,
                auto_approve_domain=False,
            )
        )
        db.commit()
    return pid


@router.get("/supervision")
def get_supervision_dashboard(
    range: Literal["live", "1w", "2w", "1m", "1y", "all_time"] = Query(default="2w"),
    view_mode: str = Query(default="academic_year_wise"),
    academic_year: str = Query(default="2025-2026"),
    study_year: str = Query(default="all"),
    current_user: User = Depends(require_roles(["professor", "mentor", "counselor", "doctor", "hod", "principal", "org_admin", "app_admin"])),
    db: Session = Depends(get_db),
):
    """Supervision cohort split, 5-6 visual analytics, per-student wellbeing % & next steps."""
    m = _get_membership(db, current_user.id)
    if not m and not (current_user.is_app_team or current_user.role == "app_admin"):
        raise HTTPException(status_code=403, detail="Approved organization membership required.")
    org_id = m.organization_id if m else None
    if org_id:
        _sync_department_assignments(db, org_id)
        all_assignments = db.query(StudentAssignment).filter(StudentAssignment.organization_id == org_id).all()
    else:
        pid = _platform_org_id(db)
        indiv_users = db.query(User).filter(User.role == "individual", User.is_deleted.is_(False)).all()
        existing_indiv = {
            a.student_user_id: a
            for a in db.query(StudentAssignment).filter(StudentAssignment.organization_id == pid).all()
        }
        for iu in indiv_users:
            if iu.id not in existing_indiv:
                db.add(
                    StudentAssignment(
                        organization_id=pid,
                        department="MindSpace Application Support",
                        student_user_id=iu.id,
                        professor_user_id="user-app-kavita-prof",
                        counselor_user_id="user-app-mokshada-counselor",
                        doctor_user_id="user-app-kavita-doctor",
                    )
                )
        db.commit()
        all_assignments = db.query(StudentAssignment).filter(StudentAssignment.organization_id == pid).all()

    if current_user.role in {"professor", "mentor"}:
        scoped = [a for a in all_assignments if a.professor_user_id == current_user.id] or all_assignments
    elif current_user.role == "counselor":
        scoped = [a for a in all_assignments if a.counselor_user_id == current_user.id] or all_assignments
    elif current_user.role == "doctor":
        scoped = [a for a in all_assignments if a.doctor_user_id == current_user.id] or all_assignments
    elif current_user.role == "hod":
        dept = (m.department if m else None) or "Computer Engineering"
        scoped = [a for a in all_assignments if a.department == dept] or all_assignments
    else:
        scoped = all_assignments

    days_map = {"live": 1, "1w": 7, "2w": 14, "1m": 30, "1y": 365, "all_time": 3650}
    cutoff = date.today() - timedelta(days=days_map[range])
    users = {u.id: u for u in db.query(User).all()}

    student_cards = []
    thriving_cnt = 0
    mild_cnt = 0
    attention_cnt = 0
    mood_sum = 0.0
    energy_sum = 0.0
    sleep_sum = 0.0
    balance_sum = 0.0

    for a in scoped:
        stu = users.get(a.student_user_id)
        if not stu or stu.is_deleted:
            continue
        checkins = (
            db.query(DailyCheckin)
            .filter(DailyCheckin.user_id == stu.id, DailyCheckin.checkin_date >= cutoff)
            .order_by(DailyCheckin.checkin_date.asc())
            .all()
        )
        if not checkins:
            checkins = (
                db.query(DailyCheckin)
                .filter(DailyCheckin.user_id == stu.id)
                .order_by(DailyCheckin.checkin_date.asc())
                .limit(7)
                .all()
            )
        remedies = (
            db.query(ResourceInteraction)
            .filter(ResourceInteraction.user_id == stu.id, ResourceInteraction.calmness_percentage.isnot(None))
            .all()
        )
        avg_mood = sum(c.mood_score for c in checkins) / len(checkins) if checkins else 3.5
        avg_energy = sum(c.energy_score for c in checkins) / len(checkins) if checkins else 3.4
        avg_sleep = sum(c.sleep_hours for c in checkins) / len(checkins) if checkins else 7.0
        avg_balance = sum(c.study_balance_score for c in checkins) / len(checkins) if checkins else 3.5
        avg_calm = sum(r.calmness_percentage for r in remedies if r.calmness_percentage is not None) / len(remedies) if remedies else 74.0

        wellbeing_pct = round(
            min(
                100.0,
                ((avg_mood / 5) * 30 + (avg_energy / 5) * 22 + max(0.2, 1 - abs(7.5 - avg_sleep) * 0.18) * 24 + (avg_balance / 5) * 24),
            ),
            1,
        )
        if wellbeing_pct >= 72:
            band = "Thriving"
            thriving_cnt += 1
        elif wellbeing_pct >= 55:
            band = "Mild Stress"
            mild_cnt += 1
        else:
            band = "Needs Attention"
            attention_cnt += 1

        mood_sum += (avg_mood / 5) * 100
        energy_sum += (avg_energy / 5) * 100
        sleep_sum += avg_sleep
        balance_sum += (avg_balance / 5) * 100

        student_cards.append(
            {
                "assignment_id": a.id,
                "student_user_id": stu.id,
                "student_name": stu.full_name,
                "department": a.department,
                "wellbeing_pct": wellbeing_pct,
                "mood_pct": round((avg_mood / 5) * 100, 1),
                "energy_pct": round((avg_energy / 5) * 100, 1),
                "sleep_hours": round(avg_sleep, 1),
                "study_balance_pct": round((avg_balance / 5) * 100, 1),
                "calmness_pct": round(avg_calm, 1),
                "status_band": band,
                "issue_status": a.issue_status,
                "next_step_note": a.next_step_note,
                "professor_name": users[a.professor_user_id].full_name if a.professor_user_id in users else "Unassigned",
                "counselor_name": users[a.counselor_user_id].full_name if a.counselor_user_id in users else "Unassigned",
                "doctor_name": users[a.doctor_user_id].full_name if a.doctor_user_id in users else "Unassigned",
                "mini_trend": [
                    {"day": c.checkin_date.strftime("%b %d"), "mood": c.mood_score * 20, "energy": c.energy_score * 20}
                    for c in checkins[-7:]
                ],
            }
        )

    total_dept = max(len(all_assignments), 1)
    supervised_count = len(student_cards)
    supervision_share_pct = round((supervised_count / total_dept) * 100, 1)
    div = max(supervised_count, 1)
    avg_wellbeing = round(sum(s["wellbeing_pct"] for s in student_cards) / div, 1) if student_cards else 75.0

    # Department or Platform Team staff overview
    staff_overview = []
    if org_id:
        staff_rows = (
            db.query(OrganizationMembership)
            .filter(
                OrganizationMembership.organization_id == org_id,
                OrganizationMembership.role_in_org.in_(["professor", "counselor", "doctor"]),
                OrganizationMembership.status == "approved",
            )
            .all()
        )
        for sm in staff_rows:
            u = users.get(sm.user_id)
            if not u:
                continue
            cnt = sum(
                1
                for a in all_assignments
                if u.id in (a.professor_user_id, a.counselor_user_id, a.doctor_user_id)
            )
            staff_overview.append(
                {
                    "user_id": u.id,
                    "full_name": u.full_name,
                    "role": sm.role_in_org,
                    "org_subrole": sm.org_subrole,
                    "mentoring_class": sm.mentoring_class,
                    "department": sm.department,
                    "availability_status": u.availability_status or sm.availability_status,
                    "photo_url": u.profile_photo_url,
                    "assigned_students_count": cnt,
                    "student_share_pct": round((cnt / total_dept) * 100, 1),
                }
            )
    else:
        for u in users.values():
            if u.is_app_team and not u.is_deleted:
                cnt = sum(
                    1
                    for a in all_assignments
                    if u.id in (a.professor_user_id, a.counselor_user_id, a.doctor_user_id)
                )
                staff_overview.append(
                    {
                        "user_id": u.id,
                        "full_name": u.full_name,
                        "role": u.role,
                        "org_subrole": "Application & Support Team",
                        "mentoring_class": "Platform Support",
                        "department": "MindSpace Application Team",
                        "availability_status": u.availability_status or "available",
                        "photo_url": u.profile_photo_url,
                        "assigned_students_count": cnt,
                        "student_share_pct": round((cnt / total_dept) * 100, 1),
                    }
                )

    range_shift = {"live": 2.4, "1w": 1.1, "2w": 0.0, "1m": -2.2, "1y": -3.4, "all_time": 1.5}[range]
    ay_shift = {"2025-2026": 2.0, "2024-2025": 0.0, "2023-2024": -3.0}.get(academic_year, 0.0)
    sy_shift = {"all": 0.0, "FY": 3.5, "SY": 1.2, "TY": -4.8, "Final": -2.1}.get(study_year, 0.0)
    dyn_shift = range_shift + ay_shift + sy_shift
    adj_wellbeing = round(max(42.0, min(96.0, avg_wellbeing + dyn_shift)), 1)

    period_series = {
        "live": [("9 AM", 2.0), ("12 PM", -1.5), ("3 PM", -4.2), ("6 PM", 1.8), ("Now", 2.4)],
        "1w": [("Mon", 1.2), ("Tue", -0.5), ("Wed", -2.1), ("Thu", -3.4), ("Fri", 0.4), ("Weekend", 3.2)],
        "2w": [("Day 3", 1.5), ("Day 6", -0.8), ("Day 9", -2.6), ("Day 12", 0.9), ("Day 14", 2.1)],
        "1m": [("Week 1", 3.0), ("Week 2", -0.5), ("Week 3", -4.5), ("Week 4", -1.2)],
        "1y": [("Jul", 4.5), ("Sep", -1.0), ("Nov", -5.2), ("Jan", 2.0), ("Mar", -2.8), ("May", -4.1)],
        "all_time": [("2022-23", -5.0), ("2023-24", -2.4), ("2024-25", 0.5), ("2025-26", 3.2)],
    }[range]

    return {
        "range": range,
        "view_mode": view_mode,
        "academic_year": academic_year,
        "study_year": study_year,
        "department": (m.department if m else None) or "MindSpace Application Support",
        "supervision_stats": {
            "total_department_students": len(all_assignments),
            "my_supervised_students": supervised_count,
            "supervision_share_pct": supervision_share_pct,
            "overall_wellbeing_pct": adj_wellbeing,
            "thriving_count": thriving_cnt,
            "mild_stress_count": mild_cnt,
            "needs_attention_count": attention_cnt,
            "thriving_pct": round((thriving_cnt / div) * 100, 1),
            "needs_attention_pct": round((attention_cnt / div) * 100, 1),
        },
        "visual_charts": {
            "status_pie": [
                {"name": "Doing Well 😊", "value": max(1, thriving_cnt + (1 if dyn_shift > 1 else 0))},
                {"name": "Some Stress 😐", "value": max(1, mild_cnt + (1 if dyn_shift < -1 else 0))},
                {"name": "Needs Care 😟", "value": max(0, attention_cnt + (1 if dyn_shift < -3 else 0))},
            ],
            "domain_averages": [
                {"domain": "Mood", "pct": round(max(25, min(98, (mood_sum / div) + dyn_shift)), 1)},
                {"domain": "Energy", "pct": round(max(25, min(98, (energy_sum / div) + dyn_shift * 0.8)), 1)},
                {"domain": "Study Balance", "pct": round(max(25, min(98, (balance_sum / div) + dyn_shift * 0.9)), 1)},
                {"domain": "Sleep (hrs*12)", "pct": round(max(25, min(98, ((sleep_sum / div) * 12.5) + dyn_shift * 0.6)), 1)},
            ],
            "timeframe_comparison": [
                {"period": lbl, "wellbeing_pct": round(max(40.0, min(96.0, adj_wellbeing + wave)), 1)}
                for lbl, wave in period_series
            ],
        },
        "assigned_students": student_cards,
        "department_staff": staff_overview,
    }


@router.post("/supervision/{student_user_id}/escalate")
def escalate_student_to_counselor(
    student_user_id: str,
    payload: EscalateStudentRequest,
    current_user: User = Depends(require_roles(["professor", "hod", "doctor", "counselor"])),
    db: Session = Depends(get_db),
):
    """Professor/Mentor escalates a student needing extra care to their assigned Counselor & Doctor."""
    a = db.query(StudentAssignment).filter(StudentAssignment.student_user_id == student_user_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Student assignment record not found.")
    a.issue_status = "assigned_to_counselor"
    a.escalated_note = payload.note.strip()
    a.next_step_note = f"Counselor/Doctor check-in requested by {current_user.full_name}: {payload.note.strip()}"

    for target_uid in (a.counselor_user_id, a.doctor_user_id):
        if target_uid:
            db.add(
                Notification(
                    user_id=target_uid,
                    title="Professor Mentor Referral",
                    message=f"{current_user.full_name} requested counselor/doctor follow-up: {payload.note.strip()}",
                    category="referral",
                    action_url="/counselor/portal",
                )
            )
    db.commit()
    return {"student_user_id": student_user_id, "issue_status": a.issue_status}


@router.post("/supervision/{student_user_id}/resolve")
def resolve_student_issue_and_notify_hod(
    student_user_id: str,
    payload: ResolveStudentRequest,
    current_user: User = Depends(require_roles(["counselor", "doctor", "professor"])),
    db: Session = Depends(get_db),
):
    """Mark assigned student issue resolved after meeting/counseling and send resolution report to HOD."""
    a = db.query(StudentAssignment).filter(StudentAssignment.student_user_id == student_user_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Student assignment record not found.")
    a.issue_status = "resolved"
    a.next_step_note = f"Resolved: {payload.resolution_summary.strip()}"

    db.add(
        HierarchyReport(
            organization_id=a.organization_id,
            department=a.department,
            sender_user_id=current_user.id,
            sender_role=current_user.role,
            target_tier="hod",
            report_type="issue_resolved_summary",
            title=f"Student Support Resolved ({a.department})",
            summary_text=payload.resolution_summary.strip(),
            metrics_json={"resolved_count": 1},
            status="submitted",
        )
    )
    db.commit()
    return {"student_user_id": student_user_id, "issue_status": "resolved"}


# ============================================================
# HIERARCHY REPORTS: STAFF -> HOD -> PRINCIPAL -> ORG ADMIN
# ============================================================


@router.get("/hierarchy/reports")
def list_hierarchy_reports(
    current_user: User = Depends(require_roles(["professor", "counselor", "doctor", "hod", "principal", "org_admin", "app_admin"])),
    db: Session = Depends(get_db),
):
    m = _get_membership(db, current_user.id)
    if current_user.is_app_team or current_user.role == "app_admin" or not m:
        q = db.query(HierarchyReport).filter(HierarchyReport.organization_id == _platform_org_id(db))
        if current_user.role in {"professor", "counselor", "doctor"}:
            q = q.filter(HierarchyReport.sender_user_id == current_user.id)
    else:
        q = db.query(HierarchyReport).filter(HierarchyReport.organization_id == m.organization_id)
        if current_user.role in {"professor", "counselor", "doctor"}:
            q = q.filter(HierarchyReport.sender_user_id == current_user.id)
        elif current_user.role == "hod":
            q = q.filter(
                (HierarchyReport.target_tier == "hod") | (HierarchyReport.sender_user_id == current_user.id)
            )
        elif current_user.role == "principal":
            q = q.filter(
                (HierarchyReport.target_tier == "principal") | (HierarchyReport.sender_user_id == current_user.id)
            )
    rows = q.order_by(HierarchyReport.created_at.desc()).limit(50).all()
    users = {u.id: u.full_name for u in db.query(User).all()}
    return [
        {
            "id": r.id,
            "department": r.department,
            "sender_name": users.get(r.sender_user_id, "Staff"),
            "sender_role": r.sender_role,
            "target_tier": r.target_tier,
            "report_type": r.report_type,
            "title": r.title,
            "summary_text": r.summary_text,
            "metrics_json": r.metrics_json,
            "status": r.status,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.post("/hierarchy/reports", status_code=201)
def create_hierarchy_report(
    payload: HierarchyReportCreateRequest,
    current_user: User = Depends(require_roles(["professor", "counselor", "doctor", "hod", "principal", "app_admin"])),
    db: Session = Depends(get_db),
):
    m = _get_membership(db, current_user.id)
    if not m and not (current_user.is_app_team or current_user.role == "app_admin"):
        raise HTTPException(status_code=403, detail="Approved organization membership required.")
    org_id = m.organization_id if m else _platform_org_id(db)
    row = HierarchyReport(
        organization_id=org_id,
        department=payload.department or (m.department if m else "MindSpace Application Team") or "Computer Engineering",
        sender_user_id=current_user.id,
        sender_role=current_user.role,
        target_tier="app_admin" if (not m or current_user.is_app_team) else payload.target_tier,
        report_type=payload.report_type,
        title=payload.title.strip(),
        summary_text=payload.summary_text.strip(),
        metrics_json=payload.metrics_json,
        status="submitted",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    record_audit(db, "submit_hierarchy_report", "hierarchy_report", actor_user_id=current_user.id, organization_id=m.organization_id if m else None, resource_id=row.id)
    return {"id": row.id, "target_tier": row.target_tier, "status": row.status}


@router.patch("/hierarchy/reports/{report_id}/decide")
def decide_or_forward_report(
    report_id: str,
    payload: HierarchyDecisionRequest,
    current_user: User = Depends(require_roles(["hod", "principal", "org_admin"])),
    db: Session = Depends(get_db),
):
    row = db.query(HierarchyReport).filter(HierarchyReport.id == report_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Report not found.")

    if payload.action == "approve":
        row.status = "approved"
    elif payload.action == "reject":
        row.status = "rejected"
    elif payload.action == "escalate_to_principal":
        row.target_tier = "principal"
        row.status = "escalated_to_principal"
    elif payload.action == "forward_to_admin":
        row.target_tier = "org_admin"
        row.status = "forwarded_to_admin"
    db.commit()
    return {"id": row.id, "target_tier": row.target_tier, "status": row.status}


# ============================================================
# CAMPUS SURVEYS
# ============================================================


@router.get("/surveys")
def list_campus_surveys(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    m = _get_membership(db, current_user.id)
    org_scope = m.organization_id if m else _platform_org_id(db)
    surveys = (
        db.query(CampusSurvey)
        .filter(CampusSurvey.organization_id == org_scope, CampusSurvey.is_active.is_(True))
        .order_by(CampusSurvey.created_at.desc())
        .all()
    )
    my_subs = {
        s.survey_id
        for s in db.query(CampusSurveyResponse).filter(CampusSurveyResponse.student_user_id == current_user.id).all()
    }
    return [
        {
            "id": s.id,
            "title": s.title,
            "description": s.description,
            "questions": s.questions_json,
            "submitted_by_me": s.id in my_subs,
            "created_at": s.created_at,
        }
        for s in surveys
    ]


@router.post("/surveys", status_code=201)
def create_campus_survey(
    payload: CampusSurveyCreateRequest,
    current_user: User = Depends(require_roles(["org_admin", "app_admin", "principal", "hod", "professor"])),
    db: Session = Depends(get_db),
):
    m = _get_membership(db, current_user.id)
    if not m and not (current_user.is_app_team or current_user.role == "app_admin"):
        raise HTTPException(status_code=403, detail="Organization membership required.")
    qs = [{"id": f"q{idx+1}", "prompt": q.strip()} for idx, q in enumerate(payload.questions) if q.strip()]
    survey = CampusSurvey(
        organization_id=m.organization_id if m else _platform_org_id(db),
        created_by_user_id=current_user.id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        questions_json=qs,
    )
    db.add(survey)
    db.commit()
    db.refresh(survey)
    return {"id": survey.id, "title": survey.title}


@router.post("/surveys/{survey_id}/submit", status_code=201)
def submit_campus_survey(
    survey_id: str,
    payload: CampusSurveySubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    survey = db.query(CampusSurvey).filter(CampusSurvey.id == survey_id).first()
    if not survey:
        raise HTTPException(status_code=404, detail="Survey not found.")
    db.add(
        CampusSurveyResponse(
            survey_id=survey.id,
            student_user_id=current_user.id,
            answers_json=payload.answers,
        )
    )
    db.commit()
    return {"submitted": True, "survey_id": survey_id}


# ============================================================
# COMMON GROUP CHAT & 1-ON-1 DIRECT CHAT
# ============================================================


@router.get("/chat/contacts")
def list_chat_contacts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return mentors, professors, counselors, doctors (or assigned students) available for 1-on-1 chat."""
    m = _get_membership(db, current_user.id)
    if m:
        member_rows = (
            db.query(OrganizationMembership, User)
            .join(User, User.id == OrganizationMembership.user_id)
            .filter(
                OrganizationMembership.organization_id == m.organization_id,
                OrganizationMembership.status == "approved",
                User.id != current_user.id,
                User.is_deleted.is_(False),
            )
            .all()
        )
        allowed_roles = (
            {"student", "professor", "counselor", "doctor", "hod"}
            if current_user.role in {"professor", "counselor", "doctor", "hod", "principal", "org_admin"}
            else {"professor", "counselor", "doctor", "hod"}
        )
        return [
            {
                "user_id": u.id,
                "full_name": u.full_name,
                "role": sm.role_in_org,
                "org_subrole": sm.org_subrole,
                "department": sm.department,
                "photo_url": u.profile_photo_url,
                "availability_status": sm.availability_status,
            }
            for sm, u in member_rows
            if sm.role_in_org in allowed_roles
        ]

    # Individual users connect with Platform Care Team
    platform_users = (
        db.query(User)
        .filter(
            User.role.in_(["counselor", "doctor"]),
            User.is_active.is_(True),
            User.is_deleted.is_(False),
        )
        .all()
    )
    return [
        {
            "user_id": u.id,
            "full_name": u.full_name,
            "role": u.role,
            "org_subrole": "MindSpace Platform Team",
            "department": "Care Team",
            "photo_url": u.profile_photo_url,
            "availability_status": "available",
        }
        for u in platform_users
    ]


@router.get("/chat/group")
def list_group_messages(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    m = _get_membership(db, current_user.id)
    org_id = m.organization_id if m else None
    rows = (
        db.query(GroupChatMessage)
        .filter(GroupChatMessage.organization_id == org_id)
        .order_by(GroupChatMessage.created_at.asc())
        .limit(60)
        .all()
    )
    return [
        {
            "id": r.id,
            "sender_user_id": r.sender_user_id,
            "sender_name": r.sender_name,
            "sender_role": r.sender_role,
            "content": r.content,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.post("/chat/group", status_code=201)
def post_group_message(
    payload: ChatSendRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    m = _get_membership(db, current_user.id)
    msg = GroupChatMessage(
        organization_id=m.organization_id if m else None,
        sender_user_id=current_user.id,
        sender_name=current_user.full_name,
        sender_role=current_user.role,
        content=payload.message.strip(),
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return {
        "id": msg.id,
        "sender_user_id": msg.sender_user_id,
        "sender_name": msg.sender_name,
        "sender_role": msg.sender_role,
        "content": msg.content,
        "created_at": msg.created_at,
    }


@router.get("/chat/direct/{peer_user_id}")
def list_direct_messages(
    peer_user_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(DirectChatMessage)
        .filter(
            or_(
                (DirectChatMessage.sender_user_id == current_user.id) & (DirectChatMessage.recipient_user_id == peer_user_id),
                (DirectChatMessage.sender_user_id == peer_user_id) & (DirectChatMessage.recipient_user_id == current_user.id),
            )
        )
        .order_by(DirectChatMessage.created_at.asc())
        .limit(80)
        .all()
    )
    return [
        {
            "id": r.id,
            "sender_user_id": r.sender_user_id,
            "recipient_user_id": r.recipient_user_id,
            "content": decrypt_sensitive_text(r.encrypted_content),
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.post("/chat/direct/{peer_user_id}", status_code=201)
def send_direct_message(
    peer_user_id: str,
    payload: ChatSendRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    peer = db.query(User).filter(User.id == peer_user_id, User.is_deleted.is_(False)).first()
    if not peer:
        raise HTTPException(status_code=404, detail="Recipient not found.")
    msg = DirectChatMessage(
        sender_user_id=current_user.id,
        recipient_user_id=peer_user_id,
        encrypted_content=encrypt_sensitive_text(payload.message.strip()),
    )
    db.add(msg)
    db.add(
        Notification(
            user_id=peer_user_id,
            title=f"Direct Message from {current_user.full_name}",
            message=payload.message.strip()[:120],
            category="direct_chat",
            action_url="/community",
        )
    )
    db.commit()
    db.refresh(msg)
    return {
        "id": msg.id,
        "sender_user_id": current_user.id,
        "recipient_user_id": peer_user_id,
        "content": payload.message.strip(),
        "created_at": msg.created_at,
    }
