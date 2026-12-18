"""User settings, consent ledger, notifications, data export, and account deletion endpoints."""

from __future__ import annotations

from datetime import date
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field, model_validator
from sqlalchemy.orm import Session

from app.api.v1.auth import _build_user_profile
from app.core.audit import record_audit
from app.core.database import get_db
from app.core.security import (
    decrypt_sensitive_text,
    get_current_user,
    hash_password,
    utcnow,
    verify_password,
)
from app.models.analytics import DailyCheckin, ModelPrediction
from app.models.assessment import Assessment, AssessmentResponse, CustomSurveyResponse
from app.models.chat import ChatConversation, ChatMessage
from app.models.counseling import Appointment
from app.models.system import ConsentRecord, Notification
from app.models.user import AuthToken, User

router = APIRouter(prefix="/users", tags=["Users & Privacy"])


class UpdateProfileRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    username: Optional[str] = Field(default=None, min_length=3, max_length=80, pattern=r"^[a-zA-Z0-9_.@-]+$")
    email: Optional[EmailStr] = None
    date_of_birth: Optional[date] = None
    mobile_number: Optional[str] = Field(default=None, max_length=40)
    profile_photo_url: Optional[str] = None
    preferred_language: Optional[Literal["en", "hi"]] = None
    country: Optional[str] = Field(default=None, max_length=100)
    trusted_contact_name: Optional[str] = Field(default=None, max_length=150)
    trusted_contact_phone: Optional[str] = Field(default=None, max_length=40)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)

    @model_validator(mode="after")
    def validate_match(self) -> "ChangePasswordRequest":
        if self.new_password != self.confirm_password:
            raise ValueError("New passwords do not match.")
        return self


class ConsentUpdateRequest(BaseModel):
    consent_type: str = Field(..., min_length=2, max_length=80)
    accepted: bool


@router.patch("/me")
def update_profile(
    payload: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.username is not None:
        clean_un = payload.username.lower().strip()
        if clean_un != current_user.username:
            if db.query(User).filter(User.username == clean_un, User.id != current_user.id).first():
                raise HTTPException(status_code=409, detail="This User ID / username is already taken.")
            current_user.username = clean_un
    if payload.email is not None:
        clean_em = str(payload.email).lower().strip()
        if clean_em != current_user.email:
            if db.query(User).filter(User.email == clean_em, User.id != current_user.id).first():
                raise HTTPException(status_code=409, detail="This email address is already registered.")
            current_user.email = clean_em
            current_user.email_verified = False
    if payload.date_of_birth is not None:
        current_user.date_of_birth = payload.date_of_birth
    if payload.mobile_number is not None:
        current_user.mobile_number = payload.mobile_number.strip() or None
    if payload.profile_photo_url is not None:
        clean_photo = payload.profile_photo_url.strip()
        if current_user.role in {"professor", "counselor", "doctor", "org_admin", "hod", "principal"} and not clean_photo:
            raise HTTPException(status_code=400, detail="Profile picture is mandatory for staff and organization accounts.")
        current_user.profile_photo_url = clean_photo or None
    if payload.preferred_language is not None:
        current_user.preferred_language = payload.preferred_language
    if payload.country is not None:
        current_user.country = payload.country.strip()
    if payload.trusted_contact_name is not None:
        current_user.trusted_contact_name = payload.trusted_contact_name.strip() or None
    if payload.trusted_contact_phone is not None:
        current_user.trusted_contact_phone = payload.trusted_contact_phone.strip() or None
    db.commit()
    db.refresh(current_user)
    record_audit(db, "update_profile", "user", actor_user_id=current_user.id, resource_id=current_user.id)
    return _build_user_profile(db, current_user)


@router.post("/me/change-password")
def change_my_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.password_hash and not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    current_user.password_hash = hash_password(payload.new_password)
    db.commit()
    record_audit(db, "change_password", "user", actor_user_id=current_user.id, resource_id=current_user.id)
    return {"updated": True, "message": "Password updated successfully."}


@router.get("/me/consents")
def list_consents(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(ConsentRecord)
        .filter(ConsentRecord.user_id == current_user.id)
        .order_by(ConsentRecord.recorded_at.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "consent_type": r.consent_type,
            "version": r.version,
            "accepted": r.accepted,
            "recorded_at": r.recorded_at,
        }
        for r in rows
    ]


@router.post("/me/consents")
def record_consent(
    payload: ConsentUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = ConsentRecord(
        user_id=current_user.id,
        consent_type=payload.consent_type,
        version="1.0",
        accepted=payload.accepted,
    )
    db.add(row)
    db.commit()
    record_audit(
        db,
        "consent_updated",
        "consent_record",
        actor_user_id=current_user.id,
        resource_id=row.id,
        details={"consent_type": payload.consent_type, "accepted": payload.accepted},
    )
    return {"id": row.id, "consent_type": row.consent_type, "accepted": row.accepted}


@router.get("/me/notifications")
def list_notifications(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(40)
        .all()
    )
    return [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "category": n.category,
            "action_url": n.action_url,
            "is_read": n.is_read,
            "created_at": n.created_at,
        }
        for n in rows
    ]


@router.patch("/me/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.user_id == current_user.id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Notification not found.")
    row.is_read = True
    db.commit()
    return {"id": row.id, "is_read": True}


@router.get("/me/export")
def export_my_data(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Provide complete personal data export for GDPR/privacy portability."""
    assessments = db.query(Assessment).filter(Assessment.user_id == current_user.id).all()
    responses = db.query(AssessmentResponse).filter(AssessmentResponse.user_id == current_user.id).all()
    custom_responses = db.query(CustomSurveyResponse).filter(CustomSurveyResponse.user_id == current_user.id).all()
    checkins = db.query(DailyCheckin).filter(DailyCheckin.user_id == current_user.id).all()
    conversations = db.query(ChatConversation).filter(ChatConversation.user_id == current_user.id).all()
    messages = db.query(ChatMessage).filter(ChatMessage.user_id == current_user.id).all()
    predictions = db.query(ModelPrediction).filter(ModelPrediction.user_id == current_user.id).all()
    appointments = db.query(Appointment).filter(Appointment.student_user_id == current_user.id).all()

    record_audit(db, "export_personal_data", "user", actor_user_id=current_user.id, resource_id=current_user.id)
    return {
        "exported_at": utcnow().isoformat(),
        "profile": _build_user_profile(db, current_user).model_dump(),
        "daily_checkins": [
            {
                "date": c.checkin_date.isoformat(),
                "mood_score": c.mood_score,
                "energy_score": c.energy_score,
                "sleep_hours": c.sleep_hours,
                "study_balance_score": c.study_balance_score,
            }
            for c in checkins
        ],
        "assessments": [
            {
                "id": a.id,
                "track": a.track,
                "status": a.status,
                "support_level": a.support_level,
                "started_at": a.started_at.isoformat(),
                "completed_at": a.completed_at.isoformat() if a.completed_at else None,
            }
            for a in assessments
        ],
        "assessment_responses": [
            {
                "assessment_id": r.assessment_id,
                "question_id": r.question_id,
                "choice_value": r.choice_value,
                "choice_label": r.choice_label,
                "skipped": r.skipped,
                "answered_at": r.answered_at.isoformat(),
            }
            for r in responses
        ],
        "custom_survey_responses": [
            {
                "cycle_id": cr.cycle_id,
                "question_id": cr.question_id,
                "choice_value": cr.choice_value,
                "choice_label": cr.choice_label,
                "answered_at": cr.answered_at.isoformat(),
            }
            for cr in custom_responses
        ],
        "ml_support_insights": [
            {
                "model_name": p.model_name,
                "predicted_level": p.predicted_level,
                "recommended_support_level": p.recommended_support_level,
                "is_diagnostic": p.is_diagnostic,
                "created_at": p.created_at.isoformat(),
            }
            for p in predictions
        ],
        "chat_conversations": [{"id": c.id, "title": c.title, "language": c.language} for c in conversations],
        "chat_messages": [
            {
                "conversation_id": m.conversation_id,
                "sender": m.sender,
                "content": decrypt_sensitive_text(m.encrypted_content),
                "sentiment": m.sentiment_label,
                "created_at": m.created_at.isoformat(),
            }
            for m in messages
        ],
        "appointments": [
            {
                "id": ap.id,
                "type": ap.appointment_type,
                "status": ap.status,
                "scheduled_start": ap.scheduled_start.isoformat(),
            }
            for ap in appointments
        ],
    }


@router.delete("/me")
def delete_my_account(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Soft-delete and anonymize personal PII while revoking active tokens."""
    uid = current_user.id
    db.query(AssessmentResponse).filter(AssessmentResponse.user_id == uid).delete()
    db.query(CustomSurveyResponse).filter(CustomSurveyResponse.user_id == uid).delete()
    db.query(ChatMessage).filter(ChatMessage.user_id == uid).delete()
    db.query(ChatConversation).filter(ChatConversation.user_id == uid).delete()
    db.query(DailyCheckin).filter(DailyCheckin.user_id == uid).delete()
    db.query(ModelPrediction).filter(ModelPrediction.user_id == uid).delete()
    db.query(AuthToken).filter(AuthToken.user_id == uid).delete()

    current_user.is_deleted = True
    current_user.is_active = False
    current_user.full_name = "Deleted User"
    current_user.email = f"deleted_{uid}@deleted.local"
    current_user.username = f"deleted_{uid[:12]}"
    current_user.password_hash = None
    current_user.trusted_contact_name = None
    current_user.trusted_contact_phone = None
    db.commit()

    record_audit(db, "account_deleted_anonymized", "user", actor_user_id=None, resource_id=uid)
    return {"deleted": True, "message": "Your personal wellbeing data has been deleted and your account removed."}
