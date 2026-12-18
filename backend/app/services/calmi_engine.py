"""CALMI AI Chatbot service with configurable LLM provider abstraction and non-clinical safety guardrails."""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import get_settings
from app.ml.inference import analyze_text_signals
from app.services.decision_engine import CRISIS_RESOURCES_INDIA_AND_GLOBAL

logger = logging.getLogger("mindspace.calmi")

SYSTEM_GUARDRAIL_PROMPT = """You are CALMI, the supportive student wellbeing assistant on MindSpace ("Where Technology Meets Emotional Support").
STRICT RULES:
1. You are NOT a doctor, psychiatrist, or human counselor. Never claim to diagnose conditions, prescribe medication, or guarantee medical outcomes.
2. Never pretend to be a human counselor. Be transparent that you are an AI wellbeing companion.
3. Ask at most ONE gentle, supportive follow-up question per reply.
4. Use warm, non-judgmental, student-friendly language in the requested language (English or Hindi).
5. Offer practical coping steps: paced breathing, sleep routine tips, Pomodoro study pacing, mindfulness, Resource Hub tools, MINDMATES peer community, or booking a human counselor.
6. If the user mentions feeling unsafe or self-harm, prioritize immediate human support and crisis helplines right away."""

_CRISIS_PATTERNS = re.compile(
    r"(kill myself|end my life|suicid|hurt myself|self[- ]?harm|better off dead|don'?t want to live|marna chahta|khud ko nuksan|jeena nahi)",
    re.IGNORECASE,
)

INTENT_KEYWORDS = {
    "exam_pressure": ["exam", "viva", "test", "marks", "grade", "result", "cgpa", "परीक्षा", "रिजल्ट"],
    "study_stress": ["study", "assignment", "deadline", "lecture", "syllabus", "procrastinat", "पढ़ाई", "असाइनमेंट"],
    "time_management": ["time", "schedule", "manage", "behind", "overload", "routine", "समय", "दिनचर्या"],
    "sleep_routine": ["sleep", "insomnia", "tired", "awake", "night", "exhausted", "नींद", "थकान"],
    "breathing_mindfulness": ["breath", "panic", "anxious", "tense", "nervous", "calm", "overthink", "घबराहट", "तनाव", "सांस"],
    "counselor_referral": ["counselor", "therapist", "book", "talk to someone", "human", "काउंसलर", "बात"],
}


def detect_intent_and_emotion(text: str) -> Dict[str, Any]:
    """Detect user intent, emotion, safety flag, and NLP sentiment via local pipeline."""
    lower = text.lower()
    safety_alert = bool(_CRISIS_PATTERNS.search(lower))

    nlp_sig = analyze_text_signals(text)
    intent = "general_support"
    for candidate_intent, words in INTENT_KEYWORDS.items():
        if any(w in lower for w in words):
            intent = candidate_intent
            break

    sentiment = nlp_sig["sentiment_label"]
    score = nlp_sig["sentiment_score"]
    if safety_alert:
        emotion = "distressed"
        intent = "safety_crisis"
    elif intent in {"breathing_mindfulness", "exam_pressure"} and score <= 0.1:
        emotion = "anxious_tense"
    elif sentiment == "negative":
        emotion = "overwhelmed_low"
    elif sentiment == "positive":
        emotion = "hopeful_calm"
    else:
        emotion = "reflective"

    return {
        "sentiment_label": sentiment,
        "sentiment_score": score,
        "emotion_label": emotion,
        "intent_label": intent,
        "safety_alert": safety_alert,
    }


def _call_external_llm(
    messages_history: List[Dict[str, str]],
    user_message: str,
    language: str,
) -> Optional[str]:
    """Invoke configured external LLM provider safely from backend only."""
    settings = get_settings()
    provider = settings.llm_provider.lower()
    lang_note = "Reply naturally in warm Hindi (Devanagari)." if language == "hi" else "Reply warmly in clear, supportive English."
    full_system = f"{SYSTEM_GUARDRAIL_PROMPT}\n\nLanguage instruction: {lang_note}"

    if provider == "gemini" and settings.llm_api_key:
        contents = []
        for m in messages_history[-6:]:
            role = "user" if m["sender"] == "user" else "model"
            contents.append({"role": role, "parts": [{"text": m["content"]}]})
        contents.append({"role": "user", "parts": [{"text": user_message}]})
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.llm_model}:generateContent?key={settings.llm_api_key}"
        resp = httpx.post(
            url,
            json={
                "systemInstruction": {"parts": [{"text": full_system}]},
                "contents": contents,
                "generationConfig": {"temperature": 0.6, "maxOutputTokens": 320},
            },
            timeout=15.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()

    if provider == "openai" and settings.llm_api_key:
        base = settings.llm_base_url or "https://api.openai.com/v1"
        msgs = [{"role": "system", "content": full_system}]
        for m in messages_history[-6:]:
            msgs.append({"role": "user" if m["sender"] == "user" else "assistant", "content": m["content"]})
        msgs.append({"role": "user", "content": user_message})
        resp = httpx.post(
            f"{base.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {settings.llm_api_key}"},
            json={"model": settings.llm_model, "messages": msgs, "temperature": 0.6, "max_tokens": 320},
            timeout=15.0,
        )
        if resp.status_code == 200:
            return resp.json()["choices"][0]["message"]["content"].strip()

    if provider == "anthropic" and settings.llm_api_key:
        msgs = []
        for m in messages_history[-6:]:
            msgs.append({"role": "user" if m["sender"] == "user" else "assistant", "content": m["content"]})
        msgs.append({"role": "user", "content": user_message})
        resp = httpx.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": settings.llm_api_key,
                "anthropic-version": "2023-06-01",
            },
            json={"model": settings.llm_model, "system": full_system, "messages": msgs, "max_tokens": 320},
            timeout=15.0,
        )
        if resp.status_code == 200:
            return resp.json()["content"][0]["text"].strip()

    if provider == "ollama":
        base = settings.llm_base_url or "http://localhost:11434"
        msgs = [{"role": "system", "content": full_system}]
        for m in messages_history[-6:]:
            msgs.append({"role": "user" if m["sender"] == "user" else "assistant", "content": m["content"]})
        msgs.append({"role": "user", "content": user_message})
        resp = httpx.post(
            f"{base.rstrip('/')}/api/chat",
            json={"model": settings.llm_model, "messages": msgs, "stream": False},
            timeout=15.0,
        )
        if resp.status_code == 200:
            return resp.json()["message"]["content"].strip()

    return None


def _rule_based_support_reply(intent: str, language: str) -> Dict[str, Any]:
    """Structured supportive bilingual fallback ensuring CALMI works reliably offline or without API key."""
    if language == "hi":
        replies = {
            "exam_pressure": (
                "परीक्षा या प्रेजेंटेशन से पहले तनाव महसूस होना बहुत स्वाभाविक है। अभी एक मिनट के लिए 4-4-4-4 बॉक्स ब्रीदिंग आज़माएँ और केवल अगले 25 मिनट के एक छोटे विषय पर ध्यान दें। "
                "क्या आप अभी अपनी परीक्षा की तैयारी के सबसे कठिन हिस्से को बाँटना चाहेंगे?"
            ),
            "study_stress": (
                "जब असाइनमेंट और लेक्चर एक साथ आ जाते हैं, तो मन भारी लग सकता है। बड़े काम को दो छोटे 25-मिनट के चरणों में बाँटना और बीच में 5 मिनट का स्क्रीन-फ्री ब्रेक लेना मददगार होता है। "
                "आज आपके सामने सबसे पहले पूरा करने वाला एक छोटा काम क्या है?"
            ),
            "time_management": (
                "व्यस्त दिनचर्या में संतुलन बनाना कठिन हो सकता है। आज के लिए केवल 3 प्राथमिकताएँ लिखें और कम से कम 30 मिनट अपने आराम के लिए अलग रखें। "
                "क्या आप अपने दिन के किस हिस्से में सबसे अधिक थकान महसूस करते हैं?"
            ),
            "sleep_routine": (
                "नींद की अनियमितता अगले दिन की ऊर्जा और ध्यान को सीधे प्रभावित करती है। सोने से 45 मिनट पहले स्क्रीन की रोशनी कम करना और कल के काम कागज़ पर लिखकर मन को शांत करना उपयोगी हो सकता है। "
                "पिछले कुछ दिनों में आपकी सोने की दिनचर्या कैसी रही है?"
            ),
            "breathing_mindfulness": (
                "मैं यहाँ आपके साथ हूँ। अभी अपने कंधे ढीले छोड़ें: 4 सेकंड गहरी सांस लें, 4 सेकंड रोकें, और 4 सेकंड धीरे-धीरे छोड़ें। मैं एक AI सहायक हूँ (काउंसलर नहीं), लेकिन अगर तनाव बना रहे तो आप हमारे काउंसलर से भी बात कर सकते हैं। "
                "क्या आप हमारे गाइडेड ब्रीदिंग या ग्राउंडिंग टूल को आज़माना चाहेंगे?"
            ),
            "counselor_referral": (
                "किसी प्रशिक्षित काउंसलर से बात करना एक सकारात्मक और समझदारी भरा कदम है। आप अपॉइंटमेंट बुकिंग सेक्शन से वीडियो, चैट या कैंपस सत्र चुन सकते हैं। "
                "क्या आप अभी उपलब्ध काउंसलर स्लॉट देखना चाहेंगे?"
            ),
            "general_support": (
                "नमस्ते, मैं CALMI हूँ — आपका MindSpace वेलबीइंग साथी। ध्यान रहे कि मैं कोई डॉक्टर या मानव काउंसलर नहीं हूँ, बल्कि आपकी रोज़मर्रा की भावनाओं और पढ़ाई के संतुलन में सहायता के लिए यहाँ हूँ। "
                "आज आपका मन और ऊर्जा कैसी महसूस कर रही है?"
            ),
        }
    else:
        replies = {
            "exam_pressure": (
                "It makes complete sense to feel tense ahead of exams or presentations—even when you have prepared. "
                "A quick 4-4-4-4 breathing pause and narrowing your focus to just one 25-minute review block can help steady your mind. "
                "Which upcoming exam or deadline is weighing on you most right now?"
            ),
            "study_stress": (
                "Juggling lectures and overlapping assignments can drain focus fast. Try picking just one small, concrete milestone for the next 25 minutes, followed by a guilt-free 5-minute walk or stretch. "
                "What is one small task that would feel good to cross off today?"
            ),
            "time_management": (
                "When everything competes for attention at once, simplifying to your top three realistic priorities—and protecting one short restorative break—can restore a sense of control. "
                "What part of your daily schedule feels hardest to balance lately?"
            ),
            "sleep_routine": (
                "Sleep rhythm shapes our mood and concentration more than we realize. Dimming screens 45 minutes before bed and writing tomorrow's checklist on paper often helps quiet late-night racing thoughts. "
                "How has your sleep schedule felt over the past week?"
            ),
            "breathing_mindfulness": (
                "Take one slow breath right where you are—inhale for 4 seconds, pause for 4, and exhale gently for 4. While I'm an AI wellbeing companion rather than a human counselor, you never have to handle heavy moments alone. "
                "Would you like to open a 4-minute guided breathing reset or look at counselor times?"
            ),
            "counselor_referral": (
                "Reaching out to a human counselor is a thoughtful and proactive step. You can choose a private video, chat, or campus session directly through MindSpace Booking. "
                "Would you like to view upcoming counselor availability now?"
            ),
            "general_support": (
                "Hi, I'm CALMI, your MindSpace AI wellbeing companion. I'm here to support your daily reflections and coping habits (and never to diagnose or replace a human counselor). "
                "How has your day been feeling so far?"
            ),
        }

    actions_map = {
        "exam_pressure": [
            {"label": "Nature Sound & Breathing Remedy", "url": "/resources"},
            {"label": "Start 3-Session Check-in", "url": "/assessments"},
            {"label": "Book a Counselor / Google Meet", "url": "/booking"},
            {"label": "Join MINDMATES Study Group", "url": "/community"},
        ],
        "study_stress": [
            {"label": "Open Visual & Sound Remedies", "url": "/resources"},
            {"label": "Daily Mood & Wellbeing Score", "url": "/dashboard"},
            {"label": "Original 5-Q Custom Survey", "url": "/assessments?track=custom_survey"},
            {"label": "Talk to Campus Mentor / Counselor", "url": "/booking"},
        ],
        "sleep_routine": [
            {"label": "Sleep Sound Therapy & Wind-Down", "url": "/resources"},
            {"label": "Track Sleep in My Wellbeing", "url": "/dashboard"},
            {"label": "Start Wellbeing Check-in", "url": "/assessments"},
            {"label": "Urgent Doctor / Counselor Advice", "url": "/booking?urgency=priority"},
        ],
        "breathing_mindfulness": [
            {"label": "Play Guided Breathing & Nature Audio", "url": "/resources"},
            {"label": "Talk 1-on-1 with Counselor / Doctor", "url": "/booking"},
            {"label": "MINDMATES Peer Support", "url": "/community"},
            {"label": "Check Emotional Insights", "url": "/insights"},
        ],
        "counselor_referral": [
            {"label": "Browse Counselors & Doctors", "url": "/booking"},
            {"label": "Urgent 5-Min Support / Call", "url": "/resources#support-directory"},
            {"label": "Start Guided Breathing First", "url": "/resources"},
        ],
    }
    steps_map = {
        "exam_pressure": [
            "1. Pause for 60 seconds with the 4-4-4-4 Breathing + Nature Sound Remedy in the Resource Hub.",
            "2. Rate your calmness % afterward, then choose one 25-minute exam topic to revise.",
            "3. Book a counselor Google Meet or chat with your mentor if exam worry feels heavy.",
        ],
        "study_stress": [
            "1. Log today's mood, sleep & study balance on My Wellbeing to see your % health gauge.",
            "2. Complete a 5-minute Sound/Visual Remedy and track how your mood improves.",
            "3. Share tips or ask peers in MINDMATES, or connect 1-on-1 with a mentor.",
        ],
        "sleep_routine": [
            "1. Open the Ocean Wave / Forest Rain Sound Therapy in the Resource Hub before rest.",
            "2. Complete Session 1 of the Wellbeing Check-in to reflect on sleep & energy.",
            "3. Consult a Wellness Doctor or Counselor if fatigue persists across the week.",
        ],
        "breathing_mindfulness": [
            "1. Start the animated Breathing Orb + Soundscape right now in the Resource Hub.",
            "2. Answer the 2 reflection questions and move the calmness % scroller to log progress.",
            "3. Reach out to a human counselor or urgent mentor anytime you want to talk.",
        ],
    }
    default_steps = [
        "1. Try a 2-minute Visual & Sound Remedy in the Resource Hub and log your calmness %.",
        "2. Check your 100% Wellbeing Score & areas to improve in My Wellbeing.",
        "3. Take a short 3-Session Check-in or chat with a Mentor / Counselor.",
    ]
    default_actions = [
        {"label": "Visual & Sound Remedies", "url": "/resources"},
        {"label": "My Wellbeing & 100% Score", "url": "/dashboard"},
        {"label": "Start 3-Session Check-in", "url": "/assessments"},
        {"label": "Book Counselor / Urgent Care", "url": "/booking"},
        {"label": "MINDMATES & Group Chat", "url": "/community"},
    ]
    quick_replies = (
        [
            "परीक्षा का तनाव कम करने के लिए 3 कदम बताएं",
            "नींद सुधारने के लिए साउंड थेरेपी दिखाएं",
            "मुझे काउंसलर से बात करनी है",
            "अपनी वेलबीइंग जाँच कैसे शुरू करूँ?",
        ]
        if language == "hi"
        else [
            "Guide me step-by-step right now",
            "Open nature sound remedy for calm",
            "How do I check my 100% wellbeing score?",
            "Connect me with a counselor or doctor",
        ]
    )
    return {
        "reply": replies.get(intent, replies["general_support"]),
        "step_by_step_plan": steps_map.get(intent, default_steps),
        "suggested_actions": actions_map.get(intent, default_actions),
        "quick_replies": quick_replies,
    }


def generate_calmi_reply(
    user_message: str,
    language: str = "en",
    history: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    """Generate a supportive CALMI response with NLP signals and deterministic crisis override."""
    lang = "hi" if language == "hi" else "en"
    signals = detect_intent_and_emotion(user_message)

    # Mandatory deterministic safety override
    if signals["safety_alert"]:
        safety_text = (
            "आप जो महसूस कर रहे हैं उसके लिए मुझे खेद है, और आपकी सुरक्षा सबसे पहले आती है। मैं एक AI सहायक हूँ और तुरंत मानवीय सहायता की सलाह देता हूँ: कृपया अभी किसी विश्वसनीय व्यक्ति, कैंपस काउंसलर, या 24/7 हेल्पलाइन (Tele-MANAS: 14416 / 1-800-891-4416, KIRAN: 1800-599-0019) से बात करें।"
            if lang == "hi"
            else "I'm really glad you spoke up—your safety matters most, and you deserve real human support right now. Because I'm an AI companion and not a crisis counselor, please connect immediately with a counselor, a trusted friend/family member, or a 24/7 helpline (Tele-MANAS 14416 / 1-800-891-4416, KIRAN 1800-599-0019, AASRA +91-9820466726, or local emergency 112 / 988)."
        )
        return {
            "reply": safety_text,
            "provider_used": "safety_deterministic_override",
            "step_by_step_plan": [
                "1. Tap Urgent Care (<5 min) or call Tele-MANAS 14416 right now.",
                "2. Reach out to your trusted contact or campus counselor immediately.",
                "3. Stay with someone supportive while help connects.",
            ],
            "suggested_actions": [
                {"label": "Urgent 5-Min Doctor / Counselor", "url": "/booking?urgency=priority"},
                {"label": "Call Counselor / Helpline Now", "url": "/resources#support-directory"},
                {"label": "View 24/7 Crisis Helplines", "url": "/resources#crisis-support"},
            ],
            "quick_replies": ["Connect me with urgent support", "Show 24/7 helpline numbers"],
            "crisis_support": CRISIS_RESOURCES_INDIA_AND_GLOBAL,
            **signals,
        }

    llm_reply: Optional[str] = None
    provider_used = "rule_based_nlp"
    try:
        llm_reply = _call_external_llm(history or [], user_message, lang)
        if llm_reply:
            provider_used = get_settings().llm_provider.lower()
    except Exception as exc:  # pragma: no cover - external network resilience
        logger.warning("External LLM unavailable, falling back to structured engine: %s", exc)

    fallback = _rule_based_support_reply(signals["intent_label"], lang)
    return {
        "reply": llm_reply or fallback["reply"],
        "provider_used": provider_used,
        "step_by_step_plan": fallback["step_by_step_plan"],
        "suggested_actions": fallback["suggested_actions"],
        "quick_replies": fallback["quick_replies"],
        "crisis_support": None,
        **signals,
    }
