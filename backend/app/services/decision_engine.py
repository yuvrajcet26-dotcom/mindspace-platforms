"""Layer 5 (Decision & Action Engine) & Personalized Support Recommendation Engine."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

CRISIS_RESOURCES_INDIA_AND_GLOBAL = {
    "disclaimer": "Please confirm local campus/regional emergency contacts for your deployment institution.",
    "helplines": [
        {
            "name": "Tele-MANAS (Government of India 24/7 Mental Health Helpline)",
            "phone": "14416 or 1-800-891-4416",
            "languages": "20+ Indian languages including Hindi & English",
        },
        {
            "name": "KIRAN National Mental Health Helpline",
            "phone": "1800-599-0019",
            "languages": "Hindi, English & Regional Languages",
        },
        {
            "name": "AASRA 24/7 Crisis Support",
            "phone": "+91-9820466726",
            "languages": "English & Hindi",
        },
        {
            "name": "Emergency Services",
            "phone": "112 (India) / 988 (US & Canada) / Local Campus Security",
            "languages": "24/7 Emergency",
        },
    ],
}

DOMAIN_TO_RESOURCE_IDS = {
    "Sleep Routine": ["res_sleep_winddown", "res_box_breathing"],
    "Sleep Schedule Irregularity": ["res_sleep_winddown"],
    "Pre-Task Tension": ["res_box_breathing", "res_grounding_audio"],
    "Worry Control": ["res_grounding_audio", "res_pomodoro_balance"],
    "Overlapping Academic/Life Worries": ["res_pomodoro_balance", "res_stress_science"],
    "Study Focus & Concentration": ["res_pomodoro_balance", "res_box_breathing"],
    "Physical Restlessness": ["res_desk_yoga", "res_box_breathing"],
    "Daily Energy": ["res_desk_yoga", "res_sleep_winddown"],
    "Mood Balance": ["res_stress_science", "res_grounding_audio"],
}


def build_safety_response(
    user_trusted_contact_name: Optional[str] = None,
    user_trusted_contact_phone: Optional[str] = None,
    language: str = "en",
) -> Dict[str, Any]:
    """Immediate deterministic safety response — never relies on ML prediction alone."""
    message_en = (
        "Thank you for sharing honestly. Your safety and wellbeing matter deeply, and you do not have to carry this alone. "
        "Please reach out right now to someone you trust, a campus counselor, or a 24/7 confidential helpline below."
    )
    message_hi = (
        "ईमानदारी से साझा करने के लिए धन्यवाद। आपकी सुरक्षा और भलाई बहुत महत्वपूर्ण है और आप इसमें अकेले नहीं हैं। "
        "कृपया अभी किसी विश्वसनीय व्यक्ति, कैंपस काउंसलर या नीचे दी गई 24/7 गोपनीय हेल्पलाइन से संपर्क करें।"
    )
    return {
        "safety_triggered": True,
        "support_level": "HIGH_SAFETY_CONCERN",
        "supportive_message": message_hi if language == "hi" else message_en,
        "trusted_contact": (
            {"name": user_trusted_contact_name, "phone": user_trusted_contact_phone}
            if user_trusted_contact_name or user_trusted_contact_phone
            else None
        ),
        "confidential_counselor_pathway": {
            "title": "Talk privately with a counselor",
            "action_url": "/booking?urgency=priority",
            "note": "Your individual answer is NOT disclosed to organization administrators.",
        },
        "crisis_support": CRISIS_RESOURCES_INDIA_AND_GLOBAL,
    }


def route_support_recommendations(
    support_tier: str,
    xai_drivers: List[Dict[str, Any]],
    safety_flagged: bool = False,
    requested_support: Optional[str] = None,
) -> Dict[str, Any]:
    """Route operational support level (LOW / MODERATE / HIGH) and explainable recommendations."""
    if safety_flagged:
        tier = "HIGH_SAFETY_CONCERN"
    else:
        tier = support_tier if support_tier in {"LOW", "MODERATE", "HIGH"} else "LOW"

    rec_resource_ids: List[str] = []
    reasons: List[str] = []
    for driver in xai_drivers[:3]:
        label = driver.get("label", "")
        for res_id in DOMAIN_TO_RESOURCE_IDS.get(label, []):
            if res_id not in rec_resource_ids:
                rec_resource_ids.append(res_id)
        reasons.append(f"Based on your recent reflection around {label.lower()}.")

    if not rec_resource_ids:
        rec_resource_ids = ["res_box_breathing", "res_pomodoro_balance", "res_grounding_audio"]

    actions: List[Dict[str, Any]] = [
        {
            "type": "resource_hub",
            "title": "Personalized Self-Help Practices",
            "description": "Guided breathing, yoga, sleep routine tips, and study-balance tools tailored to your check-in.",
            "action_url": "/resources",
            "resource_ids": rec_resource_ids[:4],
        },
        {
            "type": "calmi",
            "title": "Reflect with CALMI",
            "description": "Talk through study stress, sleep habits, or daily routines in English or Hindi.",
            "action_url": "/calmi",
        },
    ]

    if tier in {"MODERATE", "HIGH", "HIGH_SAFETY_CONCERN"} or requested_support == "counselor":
        actions.insert(
            0,
            {
                "type": "counselor_booking",
                "title": "Connect with a Counselor",
                "description": "Schedule a confidential video, chat, or campus conversation at a time that works for you.",
                "action_url": "/booking",
            },
        )
        actions.append(
            {
                "type": "mindmates",
                "title": "MINDMATES Peer Support",
                "description": "Read and share supportive experiences anonymously with fellow students.",
                "action_url": "/community",
            },
        )

    summary_map = {
        "LOW": "Your check-in suggests steady day-to-day rhythms with light pockets of campus stress. Routine self-care and quick resets can help maintain balance.",
        "MODERATE": "Your responses highlight noticeable study or emotional load lately. Taking a breather, talking with CALMI, or booking a supportive session with a counselor could help.",
        "HIGH": "You appear to be carrying significant stress or exhaustion right now. We strongly encourage connecting with a counselor or trusted support person alongside gentle rest.",
        "HIGH_SAFETY_CONCERN": "Immediate human support is available right now. Please connect with a counselor, trusted contact, or crisis helpline.",
    }

    return {
        "support_level": tier,
        "summary_guidance": summary_map[tier],
        "explainable_reasons": reasons or ["Tailored from your recent daily and check-in reflections."],
        "recommended_resource_ids": rec_resource_ids[:4],
        "actions": actions,
        "is_diagnostic": False,
    }
