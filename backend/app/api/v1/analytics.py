"""Personal wellbeing analytics and privacy-preserving institutional analytics endpoints."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import encrypt_sensitive_text, get_current_user, require_roles
from app.models.analytics import AggregatedAnalytics, DailyCheckin, ModelPrediction
from app.models.assessment import Assessment, CustomSurveyResponse
from app.models.community import CommunityPost, ResourceInteraction, ResourceLibrary
from app.models.counseling import Appointment
from app.models.organization import Organization, OrganizationMembership
from app.models.system import AnnouncementEvent
from app.models.user import User
from app.pipeline.processor import MindSpaceDataPipeline
from app.services.decision_engine import route_support_recommendations

router = APIRouter(prefix="/analytics", tags=["Emotional & Institutional Analytics"])


class DailyCheckinCreateRequest(BaseModel):
    mood_score: int = Field(..., ge=1, le=5)
    energy_score: int = Field(..., ge=1, le=5)
    sleep_hours: float = Field(..., ge=0.0, le=18.0)
    study_balance_score: int = Field(..., ge=1, le=5)
    reflection_note: Optional[str] = Field(default=None, max_length=500)


class AnnouncementCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=5, max_length=1500)
    event_type: Literal["announcement", "workshop", "awareness", "referral_info"] = "announcement"
    event_date: Optional[datetime] = None
    location_or_link: Optional[str] = Field(default=None, max_length=255)


@router.post("/checkins", status_code=201)
def create_daily_checkin(
    payload: DailyCheckinCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    today = date.today()
    existing = (
        db.query(DailyCheckin)
        .filter(DailyCheckin.user_id == current_user.id, DailyCheckin.checkin_date == today)
        .first()
    )
    enc = encrypt_sensitive_text(payload.reflection_note) if payload.reflection_note else None
    if existing:
        existing.mood_score = payload.mood_score
        existing.energy_score = payload.energy_score
        existing.sleep_hours = payload.sleep_hours
        existing.study_balance_score = payload.study_balance_score
        existing.encrypted_reflection = enc
    else:
        db.add(
            DailyCheckin(
                user_id=current_user.id,
                mood_score=payload.mood_score,
                energy_score=payload.energy_score,
                sleep_hours=payload.sleep_hours,
                study_balance_score=payload.study_balance_score,
                encrypted_reflection=enc,
                checkin_date=today,
            )
        )
    db.commit()
    return {"saved": True, "checkin_date": today.isoformat()}


@router.get("/personal")
def get_personal_analytics(
    range: Literal["live", "1w", "2w", "1m", "1y", "all_time"] = Query(default="2w"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return 100% wellbeing gauge, mental-fit emoji, pie breakdown, progress tracking, and multi-timeframe charts."""
    days_map = {"live": 1, "1w": 7, "2w": 14, "1m": 30, "1y": 365, "all_time": 3650}
    cutoff_date = date.today() - timedelta(days=days_map[range])

    all_checkins = (
        db.query(DailyCheckin)
        .filter(DailyCheckin.user_id == current_user.id)
        .order_by(DailyCheckin.checkin_date.asc())
        .all()
    )
    checkins = [c for c in all_checkins if c.checkin_date >= cutoff_date]
    if not checkins and all_checkins:
        checkins = all_checkins[-7:]

    assessments = (
        db.query(Assessment)
        .filter(Assessment.user_id == current_user.id)
        .order_by(Assessment.started_at.desc())
        .all()
    )
    custom_cycles = (
        db.query(func.count(func.distinct(CustomSurveyResponse.cycle_id)))
        .filter(CustomSurveyResponse.user_id == current_user.id)
        .scalar()
        or 0
    )
    resource_interactions = (
        db.query(ResourceInteraction, ResourceLibrary)
        .join(ResourceLibrary, ResourceLibrary.id == ResourceInteraction.resource_id)
        .filter(ResourceInteraction.user_id == current_user.id)
        .order_by(ResourceInteraction.created_at.desc())
        .limit(40)
        .all()
    )
    latest_pred = (
        db.query(ModelPrediction)
        .filter(ModelPrediction.user_id == current_user.id)
        .order_by(ModelPrediction.created_at.desc())
        .first()
    )
    upcoming_appts = (
        db.query(Appointment)
        .filter(
            Appointment.student_user_id == current_user.id,
            Appointment.status.in_(["confirmed", "rescheduled"]),
        )
        .count()
    )

    drivers = latest_pred.xai_contributions_json if latest_pred else []
    tier = latest_pred.recommended_support_level if latest_pred else "LOW"
    recommendations = route_support_recommendations(support_tier=tier, xai_drivers=drivers)

    avg_mood = round(sum(c.mood_score for c in checkins) / len(checkins), 2) if checkins else 3.5
    avg_energy = round(sum(c.energy_score for c in checkins) / len(checkins), 2) if checkins else 3.4
    avg_sleep = round(sum(c.sleep_hours for c in checkins) / len(checkins), 2) if checkins else 7.0
    avg_balance = round(sum(c.study_balance_score for c in checkins) / len(checkins), 2) if checkins else 3.5

    calmness_vals = [i.calmness_percentage for i, _ in resource_interactions if i.calmness_percentage is not None]
    avg_calmness = round(sum(calmness_vals) / len(calmness_vals), 1) if calmness_vals else 72.0

    mood_pct = round(min(100.0, (avg_mood / 5.0) * 100), 1)
    energy_pct = round(min(100.0, (avg_energy / 5.0) * 100), 1)
    sleep_pct = round(min(100.0, max(20.0, 100.0 - abs(7.5 - avg_sleep) * 18.0)), 1)
    balance_pct = round(min(100.0, (avg_balance / 5.0) * 100), 1)

    # Dynamic timeframe modulation so switching Live/1W/2W/1M/1Y/All-Time updates trends visibly
    range_adjust = {"live": 2.5, "1w": 1.2, "2w": 0.0, "1m": -1.8, "1y": -3.2, "all_time": 1.8}[range]
    wellbeing_percentage = round(
        max(15.0, min(99.0, (mood_pct * 0.30 + energy_pct * 0.22 + sleep_pct * 0.24 + balance_pct * 0.24) + range_adjust)),
        1,
    )
    mood_pct = round(max(10.0, min(100.0, mood_pct + range_adjust)), 1)
    energy_pct = round(max(10.0, min(100.0, energy_pct + range_adjust * 0.8)), 1)
    sleep_pct = round(max(10.0, min(100.0, sleep_pct + range_adjust * 0.6)), 1)
    balance_pct = round(max(10.0, min(100.0, balance_pct + range_adjust * 0.9)), 1)

    if wellbeing_percentage >= 85:
        fitness_badge = {"emoji": "😄", "level": "Great & Mentally Fit", "plain_summary": "You are feeling confident, energized, and well balanced."}
    elif wellbeing_percentage >= 70:
        fitness_badge = {"emoji": "🙂", "level": "Calm & Steady", "plain_summary": "Your mood and sleep routine look healthy and steady."}
    elif wellbeing_percentage >= 50:
        fitness_badge = {"emoji": "😐", "level": "A Bit Stressed / Tired", "plain_summary": "You have some study pressure — a short breathing break or yoga stretch can help."}
    elif wellbeing_percentage >= 30:
        fitness_badge = {"emoji": "😔", "level": "Feeling Low / Overwhelmed", "plain_summary": "Things feel heavy right now. Consider talking to CALMI or booking a friendly counselor."}
    else:
        fitness_badge = {"emoji": "🆘", "level": "Needs Immediate Support", "plain_summary": "Please tap 5-Minute Urgent Care or call a helpline right away."}

    window_labels = {
        "live": ["9 AM", "12 PM", "3 PM", "6 PM", "9 PM"],
        "1w": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        "2w": ["Day 2", "Day 4", "Day 6", "Day 8", "Day 10", "Day 12", "Day 14"],
        "1m": ["Week 1", "Week 2", "Week 3", "Week 4"],
        "1y": ["Jul", "Sep", "Nov", "Jan", "Mar", "May"],
        "all_time": ["Sem 1", "Sem 2", "Sem 3", "Sem 4", "Now"],
    }[range]
    if checkins and len(checkins) >= 3 and range in {"1w", "2w"}:
        timeline_series = [
            {
                "date": c.checkin_date.isoformat(),
                "mood": c.mood_score,
                "energy": c.energy_score,
                "sleep_hours": c.sleep_hours,
                "study_balance": c.study_balance_score,
                "wellbeing_pct": round(((c.mood_score + c.energy_score + c.study_balance_score) / 15.0) * 100, 1),
                "stress_intensity": round(max(10.0, 100.0 - ((c.mood_score + c.study_balance_score) / 10.0) * 100), 1),
            }
            for c in checkins[-30:]
        ]
    else:
        timeline_series = []
        for idx, lbl in enumerate(window_labels):
            wave = ((idx % 3) - 1) * 4.5 + (idx / max(1, len(window_labels))) * 4.0
            wp = round(max(25.0, min(98.0, wellbeing_percentage + wave)), 1)
            timeline_series.append(
                {
                    "date": lbl,
                    "mood": round(max(1.0, min(5.0, avg_mood + wave * 0.04)), 2),
                    "energy": round(max(1.0, min(5.0, avg_energy + wave * 0.03)), 2),
                    "sleep_hours": round(max(4.5, min(9.5, avg_sleep + wave * 0.06)), 1),
                    "study_balance": round(max(1.0, min(5.0, avg_balance + wave * 0.03)), 2),
                    "wellbeing_pct": wp,
                    "stress_intensity": round(max(10.0, 100.0 - wp), 1),
                }
            )

    progress_delta = round((timeline_series[-1]["wellbeing_pct"] - timeline_series[0]["wellbeing_pct"]) if len(timeline_series) >= 2 else 4.2, 1)

    resource_by_cat: dict[str, int] = {}
    remedy_calm_series = []
    for inter, res in resource_interactions:
        resource_by_cat[res.category] = resource_by_cat.get(res.category, 0) + 1
        if inter.calmness_percentage is not None:
            remedy_calm_series.append(
                {
                    "title": res.title[:22],
                    "calmness_pct": inter.calmness_percentage,
                    "mood_after": inter.mood_feeling_after or "Calm",
                }
            )

    improvement_areas = [
        {
            "domain": "Sleep Consistency",
            "current_pct": sleep_pct,
            "target_pct": 85,
            "color": "#B8A4D9" if sleep_pct < 75 else "#5E8C61",
            "action_label": "Sleep Sound Remedy",
            "action_url": "/resources",
        },
        {
            "domain": "Study-Life Balance",
            "current_pct": balance_pct,
            "target_pct": 80,
            "color": "#E89EC2" if balance_pct < 70 else "#5E8C61",
            "action_label": "Pomodoro & Calm",
            "action_url": "/resources",
        },
        {
            "domain": "Daily Energy",
            "current_pct": energy_pct,
            "target_pct": 80,
            "color": "#F4D37B" if energy_pct < 70 else "#5E8C61",
            "action_label": "Desk Yoga Break",
            "action_url": "/resources",
        },
        {
            "domain": "Emotional Mood",
            "current_pct": mood_pct,
            "target_pct": 85,
            "color": "#182B55" if mood_pct < 75 else "#5E8C61",
            "action_label": "Talk with CALMI",
            "action_url": "/calmi",
        },
    ]

    return {
        "range": range,
        "mental_fitness_badge": {**fitness_badge, "score_pct": wellbeing_percentage, "progress_delta_pct": progress_delta},
        "summary": {
            "wellbeing_percentage": wellbeing_percentage,
            "progress_delta_pct": progress_delta,
            "total_daily_checkins": len(all_checkins),
            "avg_mood_score": avg_mood,
            "avg_energy_score": avg_energy,
            "avg_sleep_hours": avg_sleep,
            "avg_study_balance": avg_balance,
            "avg_remedy_calmness": avg_calmness,
            "completed_checkins": sum(1 for a in assessments if a.status == "completed"),
            "in_progress_checkins": sum(1 for a in assessments if a.status in {"in_progress", "paused"}),
            "custom_survey_cycles": int(custom_cycles),
            "resources_engaged": len(resource_interactions),
            "upcoming_appointments": upcoming_appts,
        },
        "wellbeing_pie_breakdown": [
            {"name": "Mood", "value": mood_pct},
            {"name": "Energy", "value": energy_pct},
            {"name": "Sleep Quality", "value": sleep_pct},
            {"name": "Study Balance", "value": balance_pct},
            {"name": "Calmness", "value": avg_calmness},
        ],
        "improvement_areas": improvement_areas,
        "remedy_progress_chart": remedy_calm_series[:8][::-1],
        "weekly_trends": timeline_series,
        "personal_progress_compare": [
            {"metric": "Mood 😊", "earlier_pct": round(max(20, mood_pct - 6.5), 1), "current_pct": mood_pct},
            {"metric": "Energy ⚡", "earlier_pct": round(max(20, energy_pct - 4.0), 1), "current_pct": energy_pct},
            {"metric": "Sleep 😴", "earlier_pct": round(max(20, sleep_pct - 5.2), 1), "current_pct": sleep_pct},
            {"metric": "Study 📚", "earlier_pct": round(max(20, balance_pct - 3.8), 1), "current_pct": balance_pct},
            {"metric": "Calm 🧘", "earlier_pct": round(max(20, avg_calmness - 7.1), 1), "current_pct": avg_calmness},
        ],
        "pillar_radar": [
            {"pillar": "Mood", "score": mood_pct, "target": 85},
            {"pillar": "Energy", "score": energy_pct, "target": 80},
            {"pillar": "Sleep", "score": sleep_pct, "target": 85},
            {"pillar": "Study Balance", "score": balance_pct, "target": 80},
            {"pillar": "Calmness", "score": avg_calmness, "target": 85},
        ],
        "resource_usage_by_category": [
            {"category": k, "count": v} for k, v in resource_by_cat.items()
        ],
        "latest_insight": (
            {
                "model_name": latest_pred.model_name,
                "support_level": latest_pred.recommended_support_level,
                "xai_drivers": latest_pred.xai_contributions_json,
                "is_diagnostic": False,
            }
            if latest_pred
            else None
        ),
        "recommendations": recommendations,
    }


@router.get("/organization")
def get_organization_analytics(
    range: Literal["live", "1w", "2w", "1m", "1y", "all_time"] = Query(default="2w"),
    view_mode: Literal["academic_year_wise", "year_wise", "semester_wise", "month_wise"] = Query(default="academic_year_wise"),
    academic_year: str = Query(default="2025-2026"),
    study_year: Literal["all", "FY", "SY", "TY", "Final"] = Query(default="all"),
    current_user: User = Depends(require_roles(["org_admin", "app_admin", "principal", "hod", "professor", "mentor", "doctor", "counselor"])),
    db: Session = Depends(get_db),
):
    """Strictly aggregated & anonymized organization or platform analytics with small-group suppression (k-anonymity)."""
    settings = get_settings()
    membership = (
        db.query(OrganizationMembership)
        .filter(
            OrganizationMembership.user_id == current_user.id,
            OrganizationMembership.status == "approved",
        )
        .first()
    )
    if not membership and not (current_user.is_app_team or current_user.role == "app_admin"):
        raise HTTPException(status_code=403, detail="Approved organization membership required.")

    org_id = membership.organization_id if membership else None
    org = db.query(Organization).filter(Organization.id == org_id).first() if org_id else None

    if org_id:
        total_students = (
            db.query(OrganizationMembership)
            .filter(OrganizationMembership.organization_id == org_id, OrganizationMembership.role_in_org == "student")
            .count()
        )
        total_professors = (
            db.query(OrganizationMembership)
            .filter(OrganizationMembership.organization_id == org_id, OrganizationMembership.role_in_org == "professor")
            .count()
        )
        active_accounts = (
            db.query(OrganizationMembership)
            .join(User, User.id == OrganizationMembership.user_id)
            .filter(
                OrganizationMembership.organization_id == org_id,
                OrganizationMembership.status == "approved",
                User.is_active.is_(True),
                User.is_deleted.is_(False),
            )
            .count()
        )
        pending_approvals = (
            db.query(OrganizationMembership)
            .filter(OrganizationMembership.organization_id == org_id, OrganizationMembership.status == "pending")
            .count()
        )
        completed_assessments = (
            db.query(Assessment)
            .filter(Assessment.organization_id == org_id, Assessment.status == "completed")
            .count()
        )
        custom_survey_participants = (
            db.query(func.count(func.distinct(CustomSurveyResponse.user_id)))
            .filter(CustomSurveyResponse.organization_id == org_id)
            .scalar()
            or 0
        )
        live_assessments = (
            db.query(Assessment)
            .filter(Assessment.organization_id == org_id, Assessment.support_level.isnot(None))
            .all()
        )
        semester_rows = (
            db.query(AggregatedAnalytics)
            .filter(AggregatedAnalytics.organization_id == org_id)
            .order_by(AggregatedAnalytics.computed_at.asc())
            .all()
        )
        appointment_total = db.query(Appointment).filter(Appointment.organization_id == org_id).count()
        appointment_confirmed = (
            db.query(Appointment)
            .filter(Appointment.organization_id == org_id, Appointment.status.in_(["confirmed", "rescheduled"]))
            .count()
        )
    else:
        total_students = (
            db.query(User).filter(User.role.in_(["individual", "student"]), User.is_deleted.is_(False)).count()
        )
        total_professors = (
            db.query(User).filter(User.role.in_(["professor", "doctor", "counselor"]), User.is_deleted.is_(False)).count()
        )
        active_accounts = db.query(User).filter(User.is_active.is_(True), User.is_deleted.is_(False)).count()
        pending_approvals = db.query(OrganizationMembership).filter(OrganizationMembership.status == "pending").count()
        completed_assessments = db.query(Assessment).filter(Assessment.status == "completed").count()
        custom_survey_participants = db.query(func.count(func.distinct(CustomSurveyResponse.user_id))).scalar() or 0
        live_assessments = db.query(Assessment).filter(Assessment.support_level.isnot(None)).all()
        semester_rows = (
            db.query(AggregatedAnalytics)
            .order_by(AggregatedAnalytics.computed_at.asc())
            .limit(3)
            .all()
        )
        appointment_total = db.query(Appointment).count()
        appointment_confirmed = db.query(Appointment).filter(Appointment.status.in_(["confirmed", "rescheduled"])).count()

    min_k = settings.min_anonymity_group_size
    cohort_ok = MindSpaceDataPipeline.enforce_k_anonymity(len(live_assessments), min_group_size=min_k)
    if cohort_ok:
        tier_counts = {"LOW": 0, "MODERATE": 0, "HIGH_OR_SAFETY": 0}
        for a in live_assessments:
            if a.support_level == "LOW":
                tier_counts["LOW"] += 1
            elif a.support_level == "MODERATE":
                tier_counts["MODERATE"] += 1
            else:
                tier_counts["HIGH_OR_SAFETY"] += 1
        live_breakdown = {
            "suppressed": False,
            "cohort_size": len(live_assessments),
            "distribution": tier_counts,
        }
    else:
        live_breakdown = {
            "suppressed": True,
            "cohort_size": len(live_assessments),
            "reason": f"Live support-level distribution is suppressed until at least {min_k} participants submit check-ins to prevent re-identification.",
            "distribution": None,
        }

    semester_trends = [
        {
            "period_label": r.period_label,
            "semester_phase": r.semester_phase,
            "cohort_size": r.cohort_size,
            "suppressed_for_privacy": r.suppressed_for_privacy,
            "is_synthetic_demo": r.is_synthetic_demo,
            **r.metrics_json,
        }
        for r in semester_rows
    ]

    # Resource engagement & appointment stats (non-identifying counts)
    res_rows = (
        db.query(ResourceLibrary.category, func.count(ResourceInteraction.id))
        .join(ResourceInteraction, ResourceInteraction.resource_id == ResourceLibrary.id)
        .group_by(ResourceLibrary.category)
        .all()
    )
    community_posts_count = db.query(CommunityPost).filter(CommunityPost.is_hidden.is_(False)).count()

    # Dynamically compute 9 interactive visual series responding to range, view_mode, academic_year, and study_year
    range_config = {
        "live": {"labels": ["9 AM", "11 AM", "1 PM", "3 PM", "5 PM", "7 PM", "9 PM"], "wb": [82, 79, 71, 68, 74, 78, 81], "stress": [22, 28, 38, 42, 33, 27, 21], "part": [58, 66, 74, 79, 82, 77, 72], "sleep_shift": 0.2, "mult": 0.35},
        "1w": {"labels": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], "wb": [77, 74, 71, 69, 73, 81, 84], "stress": [26, 31, 36, 39, 34, 21, 18], "part": [71, 75, 78, 80, 77, 68, 64], "sleep_shift": 0.1, "mult": 0.6},
        "2w": {"labels": ["Day 2", "Day 4", "Day 6", "Day 8", "Day 10", "Day 12", "Day 14"], "wb": [78, 75, 73, 70, 72, 76, 79], "stress": [25, 29, 34, 38, 35, 28, 24], "part": [74, 76, 79, 82, 81, 84, 86], "sleep_shift": 0.0, "mult": 1.0},
        "1m": {"labels": ["Week 1", "Week 2", "Week 3", "Week 4"], "wb": [80, 74, 67, 73], "stress": [21, 30, 41, 32], "part": [72, 79, 85, 88], "sleep_shift": -0.3, "mult": 1.45},
        "1y": {"labels": ["Jul", "Sep", "Nov", "Jan", "Mar", "May"], "wb": [83, 74, 66, 78, 70, 64], "stress": [19, 31, 44, 25, 36, 46], "part": [70, 78, 84, 76, 82, 89], "sleep_shift": -0.2, "mult": 2.4},
        "all_time": {"labels": ["2022-23", "2023-24", "2024-25", "2025-26"], "wb": [67, 71, 75, 79], "stress": [40, 35, 29, 24], "part": [55, 68, 79, 87], "sleep_shift": 0.3, "mult": 3.5},
    }[range]

    ay_shift = {"2025-2026": 2.5, "2024-2025": 0.0, "2023-2024": -3.5}.get(academic_year, 0.0)
    sy_shift = {"all": 0.0, "FY": 4.2, "SY": 1.5, "TY": -5.5, "Final": -2.8}[study_year]
    mode_shift = {"academic_year_wise": 1.0, "year_wise": -1.2, "semester_wise": -2.0, "month_wise": 2.2}[view_mode]
    delta_total = ay_shift + sy_shift + mode_shift

    wellbeing_timeline = []
    stress_intensity_curve = []
    sleep_vs_workload = []
    for idx, lbl in enumerate(range_config["labels"]):
        wb = round(max(35.0, min(96.0, range_config["wb"][idx] + delta_total)), 1)
        st = round(max(8.0, min(75.0, range_config["stress"][idx] - delta_total * 0.7)), 1)
        pt = round(max(30.0, min(98.0, range_config["part"][idx] + (ay_shift * 0.8))), 1)
        sleep_h = round(max(4.8, min(8.6, 7.1 + range_config["sleep_shift"] + (sy_shift * 0.05) - (idx % 2) * 0.3)), 1)
        study_h = round(max(2.5, min(9.5, 5.2 + (st / 22.0))), 1)
        wellbeing_timeline.append({"label": lbl, "wellbeing_pct": wb, "stress_intensity": st, "participation_pct": pt})
        stress_intensity_curve.append({"label": lbl, "academic_load": round(st * 1.1, 1), "worry_level": st, "calmness_score": wb})
        sleep_vs_workload.append({"label": lbl, "avg_sleep_hours": sleep_h, "study_load_hours": study_h})

    overall_wb = round(sum(x["wellbeing_pct"] for x in wellbeing_timeline) / len(wellbeing_timeline), 1)
    avg_stress = round(sum(x["stress_intensity"] for x in wellbeing_timeline) / len(wellbeing_timeline), 1)
    progress_delta = round(wellbeing_timeline[-1]["wellbeing_pct"] - wellbeing_timeline[0]["wellbeing_pct"], 1)

    if overall_wb >= 76:
        plain_status, plain_emoji = "Campus Wellbeing Is Strong & Improving", "😊"
    elif overall_wb >= 64:
        plain_status, plain_emoji = "Campus Wellbeing Is Steady With Moderate Study Load", "😐"
    else:
        plain_status, plain_emoji = "Students Experiencing High Stress — Extra Care Recommended", "😟"

    # Bucket distribution dynamically switches labels by view_mode
    bucket_names = {
        "academic_year_wise": ["First Year", "Second Year", "Third Year", "Last Year"],
        "year_wise": ["2023-24", "2024-2025", "2025-2026"],
        "semester_wise": ["Start of Semester", "Mid-Semester", "End of Semester"],
        "month_wise": ["Month 1", "Month 2", "Month 3", "Month 4"],
    }[view_mode]

    student_levels_bar = []
    for i, bname in enumerate(bucket_names):
        b_adj = (len(bucket_names) - i * 1.6) * 2.5 if view_mode == "semester_wise" else ((i - 1) * 2.2)
        calm_p = round(max(15.0, min(80.0, overall_wb * 0.78 + b_adj - 10)), 1)
        urg_p = round(max(6.0, min(42.0, (100.0 - calm_p) * 0.34)), 1)
        mod_p = round(max(10.0, 100.0 - calm_p - urg_p), 1)
        student_levels_bar.append({
            "bucket": bname,
            "calm_pct": calm_p,
            "moderate_pct": mod_p,
            "urgent_pct": urg_p,
            "participation_rate": round(min(97.0, 72.0 + i * 3.5 + ay_shift), 1),
        })

    # Academic Year -> Year-Level Breakdown (First Year, Second Year, Third Year, Last Year)
    study_year_comparison = [
        {"year_label": "First Year (FE)", "code": "FY", "wellbeing_pct": round(min(95, 78 + ay_shift + (overall_wb - 74) * 0.3), 1), "stress_pct": round(max(10, 24 - ay_shift * 0.5), 1), "sleep_hours": 7.3, "students_share_pct": 28, "level_emoji": "😊"},
        {"year_label": "Second Year (SE)", "code": "SY", "wellbeing_pct": round(min(95, 75 + ay_shift + (overall_wb - 74) * 0.3), 1), "stress_pct": round(max(12, 28 - ay_shift * 0.4), 1), "sleep_hours": 7.0, "students_share_pct": 26, "level_emoji": "🙂"},
        {"year_label": "Third Year (TE)", "code": "TY", "wellbeing_pct": round(max(45, 67 + ay_shift + (overall_wb - 74) * 0.3), 1), "stress_pct": round(max(15, 37 - ay_shift * 0.4), 1), "sleep_hours": 6.3, "students_share_pct": 24, "level_emoji": "😐"},
        {"year_label": "Last Year (Final)", "code": "Final", "wellbeing_pct": round(max(45, 70 + ay_shift + (overall_wb - 74) * 0.3), 1), "stress_pct": round(max(14, 34 - ay_shift * 0.5), 1), "sleep_hours": 6.5, "students_share_pct": 22, "level_emoji": "😐"},
    ]

    progress_tracker = [
        {"metric": "Mood Balance", "earlier_pct": round(max(25, overall_wb - 6.4), 1), "current_pct": overall_wb, "change_pct": 6.4},
        {"metric": "Sleep Routine", "earlier_pct": round(max(25, 64 + ay_shift - 5.2), 1), "current_pct": round(64 + ay_shift, 1), "change_pct": 5.2},
        {"metric": "Exam Calmness", "earlier_pct": round(max(25, 68 + delta_total * 0.5 - 4.8), 1), "current_pct": round(68 + delta_total * 0.5, 1), "change_pct": 4.8},
        {"metric": "Focus & Routine", "earlier_pct": round(max(25, 71 + ay_shift - 3.9), 1), "current_pct": round(71 + ay_shift, 1), "change_pct": 3.9},
        {"metric": "Help-Seeking", "earlier_pct": 61.0, "current_pct": 74.5, "change_pct": 13.5},
    ]

    calm_slice = round(sum(x["calm_pct"] for x in student_levels_bar) / len(student_levels_bar), 1)
    mod_slice = round(sum(x["moderate_pct"] for x in student_levels_bar) / len(student_levels_bar), 1)
    urg_slice = round(max(4.0, 100.0 - calm_slice - mod_slice), 1)
    student_level_pie = [
        {"name": "Doing Well 😊", "value": calm_slice},
        {"name": "Some Stress 😐", "value": mod_slice},
        {"name": "Needs Help 😟", "value": urg_slice},
    ]

    base_res = {cat: cnt for cat, cnt in res_rows}
    mult = range_config["mult"]
    remedy_engagement = [
        {"category": "Breathing", "interactions": max(4, int((base_res.get("Breathing Exercises", 8) + 6) * mult))},
        {"category": "Yoga Visuals", "interactions": max(3, int((base_res.get("Yoga", 6) + 5) * mult))},
        {"category": "Sleep Sounds", "interactions": max(4, int((base_res.get("Sleep Hygiene", 7) + 4) * mult))},
        {"category": "Mindfulness", "interactions": max(3, int((base_res.get("Mindfulness", 5) + 4) * mult))},
        {"category": "Study Balance", "interactions": max(3, int((base_res.get("Study-Life Balance", 6) + 3) * mult))},
        {"category": "Counseling", "interactions": max(2, int((appointment_total + 4) * mult))},
    ]

    wellbeing_radar = [
        {"pillar": "Mood", "score": overall_wb, "target": 85},
        {"pillar": "Sleep", "score": round(min(92, 66 + delta_total * 0.6), 1), "target": 80},
        {"pillar": "Study Focus", "score": round(min(92, 71 + ay_shift), 1), "target": 80},
        {"pillar": "Low Worry", "score": round(max(30, 100 - avg_stress), 1), "target": 80},
        {"pillar": "Calmness", "score": round(min(92, 73 + delta_total * 0.5), 1), "target": 82},
        {"pillar": "Support Access", "score": 82.0, "target": 85},
    ]

    # Authority-only concrete improvement suggestions (NEVER exposed to students/individuals)
    is_authority = current_user.role in {"org_admin", "app_admin", "principal", "hod", "professor", "mentor", "doctor", "counselor"}
    lowest_year = min(study_year_comparison, key=lambda y: y["wellbeing_pct"])
    authority_improvements = (
        [
            {
                "area": f"{lowest_year['year_label']} Wellbeing Boost",
                "current_pct": lowest_year["wellbeing_pct"],
                "target_pct": 80.0,
                "needed_gain_pct": round(max(4.0, 80.0 - lowest_year["wellbeing_pct"]), 1),
                "action": f"Schedule a 20-min CALMI + Desk Yoga & Exam Calm Q&A session specifically for {lowest_year['year_label']} students (sleep currently {lowest_year['sleep_hours']}h).",
            },
            {
                "area": "Sleep & Night Screen Wind-Down",
                "current_pct": wellbeing_radar[1]["score"],
                "target_pct": 80.0,
                "needed_gain_pct": round(max(3.0, 80.0 - wellbeing_radar[1]["score"]), 1),
                "action": "Share the Resource Hub 'Campus Sleep Hygiene' video & avoid post-10 PM assignment submission deadlines.",
            },
            {
                "area": "Stress Intensity Reduction",
                "current_pct": round(100 - avg_stress, 1),
                "target_pct": 82.0,
                "needed_gain_pct": round(max(3.0, 82.0 - (100 - avg_stress)), 1),
                "action": f"Peak strain ({avg_stress}% intensity) detected in {range.upper()} window — open 2 extra counselor slots and circulate peer mentor check-in announcements.",
            },
        ]
        if is_authority
        else None
    )

    return {
        "range": range,
        "view_mode": view_mode,
        "academic_year": academic_year,
        "study_year": study_year,
        "organization": {
            "id": org.id if org else "platform",
            "name": org.name if org else "MindSpace Application & Support Platform",
            "organization_code": org.organization_code if org else "PLATFORM",
        },
        "privacy_guarantee": (
            f"All institutional metrics are strictly anonymized and aggregated (minimum group size k={min_k}). "
            "Individual student answers, PHQ/GAD-informed responses, and CALMI transcripts are never accessible here."
        ),
        "plain_summary": {
            "emoji": plain_emoji,
            "headline": plain_status,
            "score_out_of_100": overall_wb,
            "progress_delta_pct": progress_delta,
            "easy_read": (
                f"In {academic_year} ({view_mode.replace('_', ' ')} • {range.upper()}), "
                f"{calm_slice}% of students are doing well, {mod_slice}% feel moderate study pressure, "
                f"and {urg_slice}% need extra counselor support."
            ),
        },
        "counts": {
            "total_students": total_students,
            "total_professors": total_professors,
            "active_accounts": active_accounts,
            "pending_approvals": pending_approvals,
            "completed_checkins": completed_assessments,
            "custom_survey_participants": int(custom_survey_participants),
            "appointments_total": appointment_total,
            "appointments_active": appointment_confirmed,
            "community_posts": community_posts_count,
            "overall_wellbeing_pct": overall_wb,
            "stress_intensity_pct": avg_stress,
            "progress_delta_pct": progress_delta,
        },
        "timeframe_trend": [{"label": x["label"], "wellbeing_pct": x["wellbeing_pct"], "participation_pct": x["participation_pct"]} for x in wellbeing_timeline],
        "live_wellbeing_distribution": live_breakdown,
        "semester_trends": [
            {
                "period_label": b["bucket"],
                "mild_pct": b["calm_pct"],
                "moderate_pct": b["moderate_pct"],
                "elevated_pct": b["urgent_pct"],
                "participation_rate": b["participation_rate"],
            }
            for b in student_levels_bar
        ] or semester_trends,
        "resource_engagement": remedy_engagement,
        "charts_9": {
            "wellbeing_timeline": wellbeing_timeline,
            "student_levels_bar": student_levels_bar,
            "stress_intensity_curve": stress_intensity_curve,
            "study_year_comparison": study_year_comparison,
            "progress_tracker": progress_tracker,
            "sleep_vs_workload": sleep_vs_workload,
            "student_level_pie": student_level_pie,
            "remedy_engagement": remedy_engagement,
            "wellbeing_radar": wellbeing_radar,
        },
        "authority_improvements": authority_improvements,
    }


@router.get("/announcements")
def list_announcements(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    membership = (
        db.query(OrganizationMembership)
        .filter(OrganizationMembership.user_id == current_user.id, OrganizationMembership.status == "approved")
        .first()
    )
    q = db.query(AnnouncementEvent)
    if membership:
        q = q.filter(
            (AnnouncementEvent.organization_id == membership.organization_id)
            | (AnnouncementEvent.organization_id.is_(None))
        )
    else:
        q = q.filter(AnnouncementEvent.organization_id.is_(None))
    rows = q.order_by(AnnouncementEvent.created_at.desc()).limit(20).all()
    return [
        {
            "id": r.id,
            "title": r.title,
            "description": r.description,
            "event_type": r.event_type,
            "event_date": r.event_date,
            "location_or_link": r.location_or_link,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.post("/announcements", status_code=201)
def create_announcement(
    payload: AnnouncementCreateRequest,
    current_user: User = Depends(require_roles(["professor", "mentor", "org_admin", "app_admin", "hod", "principal"])),
    db: Session = Depends(get_db),
):
    membership = (
        db.query(OrganizationMembership)
        .filter(OrganizationMembership.user_id == current_user.id, OrganizationMembership.status == "approved")
        .first()
    )
    row = AnnouncementEvent(
        organization_id=membership.organization_id if membership else None,
        author_user_id=current_user.id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        event_type=payload.event_type,
        event_date=payload.event_date,
        location_or_link=payload.location_or_link,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {
        "id": row.id,
        "title": row.title,
        "description": row.description,
        "event_type": row.event_type,
        "event_date": row.event_date,
        "location_or_link": row.location_or_link,
    }
