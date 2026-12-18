"""Wellbeing Questionnaire System: 3-session PHQ/GAD-informed check-in, Separate Original Google Form Survey, and Standard Reference."""

from __future__ import annotations

import uuid
from typing import Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.database import get_db
from app.core.security import encrypt_sensitive_text, get_current_user, utcnow
from app.ml.inference import predict_structured_wellbeing
from app.models.analytics import DailyCheckin, ModelPrediction
from app.models.assessment import (
    Assessment,
    AssessmentQuestion,
    AssessmentResponse,
    AssessmentSession,
    CustomSurveyResponse,
)
from app.models.organization import OrganizationMembership
from app.models.system import Notification
from app.models.user import User
from app.pipeline.processor import MindSpaceDataPipeline
from app.services.decision_engine import build_safety_response, route_support_recommendations
from app.services.question_bank import SESSION_TITLES

router = APIRouter(prefix="/assessments", tags=["Wellbeing Assessments"])
_pipeline = MindSpaceDataPipeline()


class StartAssessmentRequest(BaseModel):
    track: Literal["mindspace_informed", "standard_reference"] = "mindspace_informed"
    semester_phase: Literal["start", "mid", "end"] = "mid"


class AnswerQuestionRequest(BaseModel):
    question_id: str
    choice_value: Optional[int] = Field(default=None, ge=0, le=3)
    skipped: bool = False
    note: Optional[str] = Field(default=None, max_length=500)


class CustomSurveyAnswerRequest(BaseModel):
    cycle_id: Optional[str] = None
    question_id: str
    choice_value: Optional[int] = Field(default=None, ge=0, le=3)
    skipped: bool = False
    reflection: Optional[str] = Field(default=None, max_length=500)
    consent_accepted: bool = True


def _serialize_question(q: AssessmentQuestion) -> dict:
    return {
        "id": q.id,
        "track": q.track,
        "instrument": q.instrument,
        "session_number": q.session_number,
        "order_index": q.order_index,
        "domain": q.domain,
        "scenario_en": q.scenario_en,
        "scenario_hi": q.scenario_hi,
        "prompt_en": q.prompt_en,
        "prompt_hi": q.prompt_hi,
        "choices": q.choices_json,
        "is_safety_question": q.is_safety_question,
        "recall_period": q.recall_period,
    }


def _get_user_org_id(db: Session, user_id: str) -> Optional[str]:
    m = (
        db.query(OrganizationMembership)
        .filter(OrganizationMembership.user_id == user_id, OrganizationMembership.status == "approved")
        .first()
    )
    return m.organization_id if m else None


@router.get("/tracks")
def get_assessment_tracks():
    """Return metadata for the three strictly separated MindSpace assessment categories."""
    return [
        {
            "track": "mindspace_informed",
            "title": "MindSpace Wellbeing Check-in — informed by PHQ-9 and GAD-7",
            "subtitle": "Split into three gentle short sessions (6, 6, and 4 questions). Take one question at a time, pause anytime.",
            "recall_period": "The past two weeks",
            "sessions": 3,
            "total_questions": 16,
            "disclaimer": "Friendly scenario-based reflection informed by PHQ-9 and GAD-7. Does not provide a medical diagnosis.",
        },
        {
            "track": "custom_survey",
            "title": "Let's Talk Mental Health — Original MindSpace Custom Survey",
            "subtitle": "Original 5-question student wellbeing reflection stored separately from PHQ/GAD-informed check-ins.",
            "recall_period": "The past two weeks",
            "sessions": 1,
            "total_questions": 5,
            "disclaimer": "Separate student experience reflection; results are never mixed with PHQ/GAD-informed scoring.",
        },
        {
            "track": "standard_reference",
            "title": "Standard Reference Self-Check (Professional Support Track)",
            "subtitle": "Separate standard two-week reference questions kept unchanged for professional review when requested.",
            "recall_period": "Over the last 2 weeks",
            "sessions": 2,
            "total_questions": 16,
            "disclaimer": "Standard reference items for discussion with a licensed counselor/professional—never a standalone diagnosis.",
        },
    ]


@router.post("/start")
def start_or_resume_assessment(
    payload: StartAssessmentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Resume an active paused/in-progress assessment cycle or create a fresh one."""
    existing = (
        db.query(Assessment)
        .filter(
            Assessment.user_id == current_user.id,
            Assessment.track == payload.track,
            Assessment.status.in_(["in_progress", "paused"]),
        )
        .order_by(Assessment.started_at.desc())
        .first()
    )
    if existing:
        existing.status = "in_progress"
        db.commit()
        return get_assessment_detail(existing.id, current_user, db)

    org_id = _get_user_org_id(db, current_user.id)
    assessment = Assessment(
        user_id=current_user.id,
        organization_id=org_id,
        track=payload.track,
        status="in_progress",
        current_session_number=1,
        current_question_index=0,
        semester_phase=payload.semester_phase,
    )
    db.add(assessment)
    db.flush()

    session_nums = [1, 2, 3] if payload.track == "mindspace_informed" else [1, 2]
    for s_num in session_nums:
        title = SESSION_TITLES.get(s_num, {}).get("en", f"Session {s_num}")
        db.add(
            AssessmentSession(
                assessment_id=assessment.id,
                session_number=s_num,
                session_title=title,
                status="in_progress" if s_num == 1 else "not_started",
                started_at=utcnow() if s_num == 1 else None,
            )
        )
    db.commit()
    record_audit(
        db,
        "assessment_started",
        "assessment",
        actor_user_id=current_user.id,
        resource_id=assessment.id,
        details={"track": payload.track},
    )
    return get_assessment_detail(assessment.id, current_user, db)


@router.get("/history/me")
def get_my_assessment_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return user's own assessment history across separate tracks (never accessible to Org Admins)."""
    assessments = (
        db.query(Assessment)
        .filter(Assessment.user_id == current_user.id)
        .order_by(Assessment.started_at.desc())
        .all()
    )
    custom_rows = (
        db.query(CustomSurveyResponse)
        .filter(CustomSurveyResponse.user_id == current_user.id)
        .order_by(CustomSurveyResponse.answered_at.desc())
        .all()
    )
    custom_cycles: Dict[str, dict] = {}
    for row in custom_rows:
        cyc = custom_cycles.setdefault(
            row.cycle_id,
            {
                "cycle_id": row.cycle_id,
                "survey_title": row.survey_title,
                "answered_count": 0,
                "safety_flagged": False,
                "last_updated": row.answered_at,
                "responses": [],
            },
        )
        cyc["answered_count"] += 1
        if row.safety_triggered:
            cyc["safety_flagged"] = True
        cyc["responses"].append(
            {
                "question_id": row.question_id,
                "question_number": row.question_number,
                "choice_value": row.choice_value,
                "choice_label": row.choice_label,
                "skipped": row.skipped,
            }
        )

    predictions = (
        db.query(ModelPrediction)
        .filter(ModelPrediction.user_id == current_user.id)
        .order_by(ModelPrediction.created_at.desc())
        .all()
    )
    pred_by_assess = {p.assessment_id: p for p in predictions if p.assessment_id}

    return {
        "mindspace_and_reference_assessments": [
            {
                "id": a.id,
                "track": a.track,
                "status": a.status,
                "current_session_number": a.current_session_number,
                "support_level": a.support_level,
                "safety_flagged": a.safety_flagged,
                "started_at": a.started_at,
                "completed_at": a.completed_at,
                "xai_insight": (
                    {
                        "model_name": pred_by_assess[a.id].model_name,
                        "recommended_support_level": pred_by_assess[a.id].recommended_support_level,
                        "top_drivers": pred_by_assess[a.id].xai_contributions_json,
                        "is_diagnostic": False,
                    }
                    if a.id in pred_by_assess
                    else None
                ),
            }
            for a in assessments
        ],
        "custom_survey_history": list(custom_cycles.values()),
    }


# ============================================================
# SEPARATE ORIGINAL GOOGLE FORM CUSTOM WELLBEING SURVEY
# ============================================================


@router.get("/custom-survey/questions")
def get_custom_survey_questions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetch the Original Google Form ('Let's Talk Mental Health') questions and any saved cycle progress."""
    questions = (
        db.query(AssessmentQuestion)
        .filter(AssessmentQuestion.track == "custom_survey")
        .order_by(AssessmentQuestion.order_index.asc())
        .all()
    )
    latest_rows = (
        db.query(CustomSurveyResponse)
        .filter(CustomSurveyResponse.user_id == current_user.id)
        .order_by(CustomSurveyResponse.answered_at.desc())
        .limit(10)
        .all()
    )
    active_cycle_id = None
    saved_map: Dict[str, dict] = {}
    if latest_rows:
        candidate_cycle = latest_rows[0].cycle_id
        cycle_rows = (
            db.query(CustomSurveyResponse)
            .filter(
                CustomSurveyResponse.user_id == current_user.id,
                CustomSurveyResponse.cycle_id == candidate_cycle,
            )
            .all()
        )
        if len(cycle_rows) < len(questions):
            active_cycle_id = candidate_cycle
            saved_map = {
                r.question_id: {
                    "choice_value": r.choice_value,
                    "choice_label": r.choice_label,
                    "skipped": r.skipped,
                }
                for r in cycle_rows
            }

    return {
        "survey_title": "Let's Talk Mental Health: Join Our Q&A Session (MindSpace Custom Survey)",
        "privacy_notice": (
            "Your responses to this custom wellbeing survey are stored privately and separately from PHQ/GAD-informed check-ins. "
            "Aggregated trends may inform campus wellness workshops, never exposing individual answers."
        ),
        "recall_period": "The past two weeks",
        "active_cycle_id": active_cycle_id or str(uuid.uuid4()),
        "questions": [_serialize_question(q) for q in questions],
        "saved_responses": saved_map,
    }


@router.post("/custom-survey/answer")
def submit_custom_survey_answer(
    payload: CustomSurveyAnswerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Save one Original Google Form question response in separate custom_survey_responses table."""
    if not payload.consent_accepted:
        raise HTTPException(status_code=400, detail="Please confirm privacy consent before saving.")

    question = (
        db.query(AssessmentQuestion)
        .filter(AssessmentQuestion.id == payload.question_id, AssessmentQuestion.track == "custom_survey")
        .first()
    )
    if not question:
        raise HTTPException(status_code=404, detail="Custom survey question not found.")

    if not payload.skipped and payload.choice_value is None:
        raise HTTPException(status_code=400, detail="Select a response option or choose Skip.")

    choice_label = "Skipped"
    if not payload.skipped and payload.choice_value is not None:
        matching = next((c for c in question.choices_json if c["value"] == payload.choice_value), None)
        choice_label = matching["label"] if matching else str(payload.choice_value)

    cycle_id = payload.cycle_id or str(uuid.uuid4())
    safety_triggered = bool(
        question.is_safety_question and not payload.skipped and (payload.choice_value or 0) >= 2
    )
    enc_refl = encrypt_sensitive_text(payload.reflection) if payload.reflection else None

    existing = (
        db.query(CustomSurveyResponse)
        .filter(
            CustomSurveyResponse.user_id == current_user.id,
            CustomSurveyResponse.cycle_id == cycle_id,
            CustomSurveyResponse.question_id == question.id,
        )
        .first()
    )
    if existing:
        existing.choice_value = None if payload.skipped else payload.choice_value
        existing.choice_label = choice_label
        existing.skipped = payload.skipped
        existing.safety_triggered = safety_triggered
        existing.encrypted_reflection = enc_refl
        existing.answered_at = utcnow()
    else:
        db.add(
            CustomSurveyResponse(
                user_id=current_user.id,
                organization_id=_get_user_org_id(db, current_user.id),
                cycle_id=cycle_id,
                question_id=question.id,
                question_number=question.order_index,
                choice_value=None if payload.skipped else payload.choice_value,
                choice_label=choice_label,
                skipped=payload.skipped,
                safety_triggered=safety_triggered,
                encrypted_reflection=enc_refl,
                consent_accepted=payload.consent_accepted,
            )
        )
    db.commit()

    return {
        "saved": True,
        "cycle_id": cycle_id,
        "question_id": question.id,
        "safety_triggered": safety_triggered,
        "safety_response": (
            build_safety_response(
                current_user.trusted_contact_name,
                current_user.trusted_contact_phone,
                current_user.preferred_language,
            )
            if safety_triggered
            else None
        ),
    }


@router.get("/{assessment_id}")
def get_assessment_detail(
    assessment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetch assessment questions, saved responses, and session status for one-question-at-a-time UI."""
    assessment = (
        db.query(Assessment)
        .filter(Assessment.id == assessment_id, Assessment.user_id == current_user.id)
        .first()
    )
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found.")

    questions = (
        db.query(AssessmentQuestion)
        .filter(AssessmentQuestion.track == assessment.track)
        .order_by(AssessmentQuestion.session_number.asc(), AssessmentQuestion.order_index.asc())
        .all()
    )
    sessions = (
        db.query(AssessmentSession)
        .filter(AssessmentSession.assessment_id == assessment.id)
        .order_by(AssessmentSession.session_number.asc())
        .all()
    )
    responses = (
        db.query(AssessmentResponse)
        .filter(AssessmentResponse.assessment_id == assessment.id)
        .all()
    )
    resp_map = {
        r.question_id: {
            "choice_value": r.choice_value,
            "choice_label": r.choice_label,
            "skipped": r.skipped,
            "safety_triggered": r.safety_triggered,
        }
        for r in responses
    }
    return {
        "assessment": {
            "id": assessment.id,
            "track": assessment.track,
            "status": assessment.status,
            "current_session_number": assessment.current_session_number,
            "current_question_index": assessment.current_question_index,
            "support_level": assessment.support_level,
            "safety_flagged": assessment.safety_flagged,
            "started_at": assessment.started_at,
            "completed_at": assessment.completed_at,
        },
        "sessions": [
            {
                "id": s.id,
                "session_number": s.session_number,
                "session_title": s.session_title,
                "status": s.status,
                "current_index": s.current_index,
                "completed_at": s.completed_at,
            }
            for s in sessions
        ],
        "questions": [_serialize_question(q) for q in questions],
        "responses": resp_map,
    }


@router.post("/{assessment_id}/answer")
def submit_question_answer(
    assessment_id: str,
    payload: AnswerQuestionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Save single question answer, enforce immediate Q9 safety check-in, and prevent duplicates."""
    assessment = (
        db.query(Assessment)
        .filter(Assessment.id == assessment_id, Assessment.user_id == current_user.id)
        .first()
    )
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found.")

    question = (
        db.query(AssessmentQuestion)
        .filter(AssessmentQuestion.id == payload.question_id, AssessmentQuestion.track == assessment.track)
        .first()
    )
    if not question:
        raise HTTPException(status_code=404, detail="Question not found for this assessment track.")

    if not payload.skipped and payload.choice_value is None:
        raise HTTPException(status_code=400, detail="Select a response option or choose Skip.")

    choice_label = "Skipped"
    if not payload.skipped and payload.choice_value is not None:
        matching = next((c for c in question.choices_json if c["value"] == payload.choice_value), None)
        choice_label = matching["label"] if matching else str(payload.choice_value)

    safety_triggered = bool(
        question.is_safety_question and not payload.skipped and (payload.choice_value or 0) > 0
    )

    session_row = (
        db.query(AssessmentSession)
        .filter(
            AssessmentSession.assessment_id == assessment.id,
            AssessmentSession.session_number == question.session_number,
        )
        .first()
    )

    existing_resp = (
        db.query(AssessmentResponse)
        .filter(
            AssessmentResponse.assessment_id == assessment.id,
            AssessmentResponse.question_id == question.id,
        )
        .first()
    )
    enc_note = encrypt_sensitive_text(payload.note) if payload.note else None

    if existing_resp:
        existing_resp.choice_value = None if payload.skipped else payload.choice_value
        existing_resp.choice_label = choice_label
        existing_resp.skipped = payload.skipped
        existing_resp.safety_triggered = safety_triggered
        existing_resp.encrypted_note = enc_note
        existing_resp.answered_at = utcnow()
    else:
        db.add(
            AssessmentResponse(
                assessment_id=assessment.id,
                session_id=session_row.id if session_row else None,
                question_id=question.id,
                user_id=current_user.id,
                choice_value=None if payload.skipped else payload.choice_value,
                choice_label=choice_label,
                skipped=payload.skipped,
                safety_triggered=safety_triggered,
                encrypted_note=enc_note,
            )
        )

    if session_row:
        session_row.status = "in_progress"
        session_row.started_at = session_row.started_at or utcnow()
        session_row.current_index = question.order_index

    assessment.current_session_number = question.session_number
    assessment.current_question_index = question.order_index
    if safety_triggered:
        assessment.safety_flagged = True
        assessment.support_level = "HIGH_SAFETY_CONCERN"
        db.add(
            Notification(
                user_id=current_user.id,
                title="Confidential Support Options Available",
                message="Your personal safety check-in indicates you may benefit from immediate human support. Helplines and counselor options are available anytime.",
                category="safety_support",
                action_url="/booking?urgency=priority",
            )
        )

    db.commit()

    safety_payload = None
    if safety_triggered:
        safety_payload = build_safety_response(
            user_trusted_contact_name=current_user.trusted_contact_name,
            user_trusted_contact_phone=current_user.trusted_contact_phone,
            language=current_user.preferred_language,
        )

    return {
        "saved": True,
        "question_id": question.id,
        "safety_triggered": safety_triggered,
        "safety_response": safety_payload,
    }


@router.post("/{assessment_id}/pause")
def pause_assessment(
    assessment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assessment = (
        db.query(Assessment)
        .filter(Assessment.id == assessment_id, Assessment.user_id == current_user.id)
        .first()
    )
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found.")
    assessment.status = "paused"
    db.commit()
    return {"status": "paused", "message": "Progress saved. Resume whenever you feel ready."}


@router.post("/{assessment_id}/complete-session/{session_number}")
def complete_assessment_session(
    assessment_id: str,
    session_number: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Complete a short check-in session; run 12-stage pipeline + ML inference + supportive recommendations without exposing diagnostic labels."""
    assessment = (
        db.query(Assessment)
        .filter(Assessment.id == assessment_id, Assessment.user_id == current_user.id)
        .first()
    )
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found.")

    session_row = (
        db.query(AssessmentSession)
        .filter(
            AssessmentSession.assessment_id == assessment.id,
            AssessmentSession.session_number == session_number,
        )
        .first()
    )
    if not session_row:
        raise HTTPException(status_code=404, detail="Session not found.")

    session_row.status = "completed"
    session_row.completed_at = utcnow()

    all_sessions = (
        db.query(AssessmentSession)
        .filter(AssessmentSession.assessment_id == assessment.id)
        .order_by(AssessmentSession.session_number.asc())
        .all()
    )
    all_done = all(s.status == "completed" for s in all_sessions)
    if all_done:
        assessment.status = "completed"
        assessment.completed_at = utcnow()
    else:
        next_session = next((s for s in all_sessions if s.status != "completed"), None)
        if next_session:
            assessment.current_session_number = next_session.session_number
            next_session.status = "in_progress"
            next_session.started_at = next_session.started_at or utcnow()

    # Build feature map from answered items across this assessment + latest daily check-in
    responses = db.query(AssessmentResponse).filter(AssessmentResponse.assessment_id == assessment.id).all()
    q_map = {
        q.id: q
        for q in db.query(AssessmentQuestion).filter(AssessmentQuestion.track == assessment.track).all()
    }
    domain_values: Dict[str, Optional[int]] = {}
    for resp in responses:
        q = q_map.get(resp.question_id)
        if q:
            domain_values[q.domain] = None if resp.skipped else resp.choice_value

    pipeline_report = _pipeline.process_assessment_vector(
        responses_by_domain=domain_values,
        user_id=current_user.id,
        semester_phase=assessment.semester_phase,
    )

    # Map answered items to ML feature vector
    latest_checkin = (
        db.query(DailyCheckin)
        .filter(DailyCheckin.user_id == current_user.id)
        .order_by(DailyCheckin.checkin_date.desc())
        .first()
    )
    sleep_irr = 0.35
    study_load = 0.45
    if latest_checkin:
        sleep_irr = min(1.0, abs(7.5 - latest_checkin.sleep_hours) / 4.0)
        study_load = min(1.0, max(0.1, (6 - latest_checkin.study_balance_score) / 5.0))

    id_to_feature = {
        "informed_phq_1": "interest_loss",
        "informed_phq_2": "low_mood",
        "informed_phq_3": "sleep_disruption",
        "informed_phq_4": "low_energy",
        "informed_phq_5": "appetite_change",
        "informed_phq_6": "self_criticism",
        "informed_phq_7": "concentration_issue",
        "informed_phq_8": "psychomotor_shift",
        "informed_gad_1": "feeling_tense",
        "informed_gad_2": "uncontrollable_worry",
        "informed_gad_3": "multi_worry",
        "informed_gad_4": "trouble_relaxing",
        "informed_gad_5": "restlessness",
        "informed_gad_6": "irritability",
        "informed_gad_7": "fear_anticipation",
        "std_phq_1": "interest_loss",
        "std_phq_2": "low_mood",
        "std_phq_3": "sleep_disruption",
        "std_phq_4": "low_energy",
        "std_phq_5": "appetite_change",
        "std_phq_6": "self_criticism",
        "std_phq_7": "concentration_issue",
        "std_phq_8": "psychomotor_shift",
        "std_gad_1": "feeling_tense",
        "std_gad_2": "uncontrollable_worry",
        "std_gad_3": "multi_worry",
        "std_gad_4": "trouble_relaxing",
        "std_gad_5": "restlessness",
        "std_gad_6": "irritability",
        "std_gad_7": "fear_anticipation",
    }
    ml_features: Dict[str, float] = {"study_hours_norm": study_load, "sleep_regularity_norm": sleep_irr}
    for resp in responses:
        feat = id_to_feature.get(resp.question_id)
        if feat:
            ml_features[feat] = float(0 if resp.skipped or resp.choice_value is None else resp.choice_value)

    ml_out = predict_structured_wellbeing(ml_features)
    routing = route_support_recommendations(
        support_tier=ml_out["predicted_support_tier"],
        xai_drivers=ml_out["xai_top_drivers"],
        safety_flagged=assessment.safety_flagged,
    )
    assessment.support_level = routing["support_level"]

    db.add(
        ModelPrediction(
            user_id=current_user.id,
            assessment_id=assessment.id,
            model_name=ml_out["model_name"],
            task_type="support_routing",
            predicted_level=ml_out["predicted_support_tier"],
            continuous_estimate=ml_out["continuous_distress_index"],
            probabilities_json=ml_out["probabilities"],
            xai_contributions_json=ml_out["xai_top_drivers"],
            recommended_support_level=routing["support_level"],
            is_diagnostic=False,
        )
    )
    db.commit()

    return {
        "session_completed": session_number,
        "all_sessions_completed": all_done,
        "completion_message": (
            "Thank you for taking time for yourself today. Take a gentle break whenever you need — you can continue the next short check-in later or chat with CALMI."
            if not all_done
            else "You completed all three check-in reflections! Explore your personalized supportive ideas below, or talk anytime with CALMI or a counselor."
        ),
        "pipeline_stages_executed": pipeline_report.stages_executed,
        "support_routing": routing,
        "xai_drivers": ml_out["xai_top_drivers"],
        "is_diagnostic": False,
        "safety_response": (
            build_safety_response(
                current_user.trusted_contact_name,
                current_user.trusted_contact_phone,
                current_user.preferred_language,
            )
            if assessment.safety_flagged
            else None
        ),
    }
