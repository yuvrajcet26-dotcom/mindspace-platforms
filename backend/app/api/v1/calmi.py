"""CALMI Chatbot REST API (authenticated multi-turn sessions + landing page preview)."""

from __future__ import annotations

from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import decrypt_sensitive_text, encrypt_sensitive_text, get_current_user, utcnow
from app.models.chat import ChatConversation, ChatMessage
from app.models.user import User
from app.services.calmi_engine import generate_calmi_reply

router = APIRouter(prefix="/calmi", tags=["CALMI Chatbot"])


class CalmiPreviewRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)
    language: Literal["en", "hi"] = "en"


class CalmiSendMessageRequest(BaseModel):
    conversation_id: Optional[str] = None
    message: str = Field(..., min_length=1, max_length=2000)
    language: Literal["en", "hi"] = "en"
    context_source: str = Field(default="dashboard", max_length=50)


@router.get("/status")
def calmi_status():
    """Report active configurable LLM backend mode without exposing any keys."""
    return get_settings().llm_status()


@router.post("/preview")
def calmi_public_preview(payload: CalmiPreviewRequest):
    """Landing page CALMI preview without storing anonymous visitor data."""
    result = generate_calmi_reply(user_message=payload.message, language=payload.language, history=[])
    return result


@router.get("/conversations")
def list_my_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(ChatConversation)
        .filter(ChatConversation.user_id == current_user.id)
        .order_by(ChatConversation.updated_at.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "id": c.id,
            "title": c.title,
            "language": c.language,
            "latest_sentiment": c.latest_sentiment,
            "latest_emotion": c.latest_emotion,
            "safety_triggered": c.safety_triggered,
            "updated_at": c.updated_at,
        }
        for c in rows
    ]


@router.get("/conversations/{conversation_id}/messages")
def get_conversation_messages(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    convo = (
        db.query(ChatConversation)
        .filter(ChatConversation.id == conversation_id, ChatConversation.user_id == current_user.id)
        .first()
    )
    if not convo:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    msgs = (
        db.query(ChatMessage)
        .filter(ChatMessage.conversation_id == convo.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    return [
        {
            "id": m.id,
            "sender": m.sender,
            "content": decrypt_sensitive_text(m.encrypted_content),
            "sentiment_label": m.sentiment_label,
            "sentiment_score": m.sentiment_score,
            "emotion_label": m.emotion_label,
            "intent_label": m.intent_label,
            "suggested_actions": m.suggested_actions_json,
            "safety_alert": m.safety_alert,
            "created_at": m.created_at,
        }
        for m in msgs
    ]


@router.post("/message")
def send_calmi_message(
    payload: CalmiSendMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Send an encrypted user message to CALMI, store context, and return AI supportive reply."""
    convo: Optional[ChatConversation] = None
    if payload.conversation_id:
        convo = (
            db.query(ChatConversation)
            .filter(ChatConversation.id == payload.conversation_id, ChatConversation.user_id == current_user.id)
            .first()
        )
    if not convo:
        snippet = payload.message.strip()[:48]
        convo = ChatConversation(
            user_id=current_user.id,
            title=snippet + ("..." if len(payload.message.strip()) > 48 else ""),
            language=payload.language,
            context_source=payload.context_source,
        )
        db.add(convo)
        db.flush()

    prev_msgs = (
        db.query(ChatMessage)
        .filter(ChatMessage.conversation_id == convo.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    history = [
        {"sender": m.sender, "content": decrypt_sensitive_text(m.encrypted_content)}
        for m in prev_msgs[-8:]
    ]

    calmi_out = generate_calmi_reply(
        user_message=payload.message,
        language=payload.language,
        history=history,
    )

    user_msg = ChatMessage(
        conversation_id=convo.id,
        user_id=current_user.id,
        sender="user",
        encrypted_content=encrypt_sensitive_text(payload.message),
        sentiment_label=calmi_out["sentiment_label"],
        sentiment_score=calmi_out["sentiment_score"],
        emotion_label=calmi_out["emotion_label"],
        intent_label=calmi_out["intent_label"],
        safety_alert=calmi_out["safety_alert"],
    )
    bot_msg = ChatMessage(
        conversation_id=convo.id,
        user_id=current_user.id,
        sender="calmi",
        encrypted_content=encrypt_sensitive_text(calmi_out["reply"]),
        sentiment_label="supportive",
        sentiment_score=0.5,
        emotion_label=calmi_out["emotion_label"],
        intent_label=calmi_out["intent_label"],
        suggested_actions_json=calmi_out["suggested_actions"],
        safety_alert=calmi_out["safety_alert"],
    )
    db.add(user_msg)
    db.add(bot_msg)

    convo.language = payload.language
    convo.latest_sentiment = calmi_out["sentiment_label"]
    convo.latest_emotion = calmi_out["emotion_label"]
    convo.safety_triggered = convo.safety_triggered or calmi_out["safety_alert"]
    convo.updated_at = utcnow()
    db.commit()

    return {
        "conversation_id": convo.id,
        "user_message_id": user_msg.id,
        "calmi_message_id": bot_msg.id,
        **calmi_out,
    }
