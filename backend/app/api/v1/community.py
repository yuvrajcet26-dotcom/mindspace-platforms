"""MINDMATES peer support community (pseudonymous posting, moderation, reporting, blocking) and Resource Hub."""

from __future__ import annotations

import re
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.community import (
    CommunityComment,
    CommunityPost,
    CommunityReport,
    ResourceInteraction,
    ResourceLibrary,
    UserBlock,
)
from app.models.organization import OrganizationMembership
from app.models.user import User

router = APIRouter(tags=["MINDMATES Community & Resource Hub"])

_UNSAFE_POST_RE = re.compile(r"(how to hurt|suicide method|self[- ]?harm instruction|kill yourself)", re.IGNORECASE)

_CATEGORY_IMAGE_MAP = {
    "Breathing Exercises": "/assets/resources/resource_breathing.jpg",
    "Sleep Hygiene": "/assets/resources/resource_sleep.jpg",
    "Yoga": "/assets/resources/resource_yoga.jpg",
    "Study-Life Balance": "/assets/resources/resource_balance.jpg",
    "Mindfulness": "/assets/resources/resource_mindfulness.jpg",
    "Stress Management": "/assets/resources/resource_stress.jpg",
}

_RESOURCE_MEDIA_EXTRAS = {
    "res_box_breathing": {
        "sound_preset": "ocean_wave",
        "youtube_id": "a7uQXDkxEtM",
        "youtube_title": "Box Breathing for Focus and Anxiety (Headspace)",
        "youtube_url": "https://www.youtube.com/watch?v=a7uQXDkxEtM",
        "visual_steps": [
            {"step": "1. Inhale Deeply (4s)", "caption": "Breathe slowly in through your nose for 4 seconds.", "caption_hi": "नाक से धीरे-धीरे 4 सेकंड साँस अंदर लें।", "duration_sec": 16, "thumb_url": "/assets/resources/steps/breath_1_inhale.svg"},
            {"step": "2. Calm Hold (4s)", "caption": "Hold gently for 4 seconds without tensing shoulders.", "caption_hi": "कंधों को ढीला रखते हुए 4 सेकंड साँस रोकें।", "duration_sec": 16, "thumb_url": "/assets/resources/steps/breath_2_hold.svg"},
            {"step": "3. Smooth Exhale (4s)", "caption": "Exhale steadily through your mouth for 4 seconds.", "caption_hi": "4 सेकंड में धीरे-धीरे साँस बाहर छोड़ें।", "duration_sec": 16, "thumb_url": "/assets/resources/steps/breath_3_exhale.svg"},
            {"step": "4. Quiet Pause (4s)", "caption": "Rest softly for 4 seconds before starting the next cycle.", "caption_hi": "अगले चक्र से पहले 4 सेकंड शांत विराम लें।", "duration_sec": 16, "thumb_url": "/assets/resources/steps/breath_4_rest.svg"},
        ],
        "related_ids": ["res_video_exam_calm", "res_grounding_audio", "res_sleep_winddown"],
    },
    "res_sleep_winddown": {
        "sound_preset": "forest_rain",
        "youtube_id": "fk-_SwHhLLc",
        "youtube_title": "Sleep Hygiene: Train Your Brain to Fall Asleep Better (Therapy in a Nutshell)",
        "youtube_url": "https://www.youtube.com/watch?v=fk-_SwHhLLc",
        "visual_steps": [
            {"step": "1. Dim Screens", "caption": "Switch screens to warm night mode 45 min before sleep.", "caption_hi": "सोने से 45 मिनट पहले स्क्रीन की रोशनी कम करें।", "duration_sec": 15, "thumb_url": "/assets/resources/steps/sleep_1_lights.svg"},
            {"step": "2. Paper Task Dump", "caption": "Write tomorrow's top 3 study tasks on paper so thoughts settle.", "caption_hi": "कल के 3 मुख्य कार्य कागज़ पर लिख दें।", "duration_sec": 20, "thumb_url": "/assets/resources/steps/sleep_2_journal.svg"},
            {"step": "3. Herbal Tea / Water", "caption": "Sip warm caffeine-free drink away from study notes.", "caption_hi": "गर्म हर्बल चाय या पानी लें और किताबें बंद रखें।", "duration_sec": 15, "thumb_url": "/assets/resources/steps/sleep_3_tea.svg"},
            {"step": "4. Steady Wake Window", "caption": "Keep wake times within a consistent 45-min daily window.", "caption_hi": "प्रतिदिन एक निश्चित समय के आसपास जागने की आदत रखें।", "duration_sec": 10, "thumb_url": "/assets/resources/steps/sleep_4_clock.svg"},
        ],
        "related_ids": ["res_box_breathing", "res_grounding_audio", "res_pomodoro_balance"],
    },
    "res_desk_yoga": {
        "sound_preset": "singing_bowl",
        "youtube_id": "X3-gKPNyrTA",
        "youtube_title": "Yoga For Neck, Shoulders, Upper Back — 10-Min Quickie (Yoga With Adriene)",
        "youtube_url": "https://www.youtube.com/watch?v=X3-gKPNyrTA",
        "visual_steps": [
            {"step": "1. Shoulder Rolls", "caption": "Roll both shoulders backward 5 slow circles.", "caption_hi": "कंधों को धीरे-धीरे 5 बार पीछे घुमाएं।", "duration_sec": 15, "thumb_url": "/assets/resources/steps/yoga_1_shoulders.svg"},
            {"step": "2. Neck Side Tilt", "caption": "Tilt ear gently toward shoulder for 20s each side.", "caption_hi": "गर्दन को दोनों ओर 20-20 सेकंड धीरे झुकाएं।", "duration_sec": 20, "thumb_url": "/assets/resources/steps/yoga_2_neck.svg"},
            {"step": "3. Seated Cat-Cow", "caption": "Arch and round upper spine slowly with 6 deep breaths.", "caption_hi": "साँस के साथ रीढ़ को धीरे ऊपर-नीचे स्ट्रेच करें।", "duration_sec": 20, "thumb_url": "/assets/resources/steps/yoga_3_catcow.svg"},
            {"step": "4. Overhead Reach", "caption": "Interlace fingers overhead and rest eyes from screens.", "caption_hi": "हाथ ऊपर तानें और आँखों को स्क्रीन से आराम दें।", "duration_sec": 15, "thumb_url": "/assets/resources/steps/yoga_4_overhead.svg"},
        ],
        "related_ids": ["res_video_yoga_flow", "res_pomodoro_balance", "res_box_breathing"],
    },
    "res_pomodoro_balance": {
        "sound_preset": "focus_528",
        "youtube_id": "LvA4Pp-y3uU",
        "youtube_title": "Pomodoro 25-5 Deep Focus Study Session",
        "youtube_url": "https://www.youtube.com/watch?v=LvA4Pp-y3uU",
        "visual_steps": [
            {"step": "1. Single Milestone", "caption": "Choose one concrete 25-min study task (e.g., outline 2 pages).", "caption_hi": "25 मिनट के लिए एक स्पष्ट छोटा लक्ष्य चुनें।", "duration_sec": 15, "thumb_url": "/assets/resources/steps/study_1_goal.svg"},
            {"step": "2. 25-Min Calm Focus", "caption": "Work gently in a quiet 25-minute block.", "caption_hi": "नोटिफिकेशन बंद कर 25 मिनट एकाग्रता से पढ़ें।", "duration_sec": 20, "thumb_url": "/assets/resources/steps/study_2_focus.svg"},
            {"step": "3. Stand & Hydrate", "caption": "Take a 5-min stretch and hydration break.", "caption_hi": "5 मिनट उठकर पानी पिएं और स्ट्रेच करें।", "duration_sec": 15, "thumb_url": "/assets/resources/steps/study_3_break.svg"},
            {"step": "4. Guilt-Free Rest", "caption": "Reserve 45 min daily for a walk, music, or friends.", "caption_hi": "दिन में 45 मिनट बिना अपराधबोध के विश्राम रखें।", "duration_sec": 15, "thumb_url": "/assets/resources/steps/study_4_rest.svg"},
        ],
        "related_ids": ["res_stress_science", "res_sleep_winddown", "res_desk_yoga"],
    },
    "res_grounding_audio": {
        "sound_preset": "forest_rain",
        "youtube_id": "c1Ndym-IsQg",
        "youtube_title": "Mini Meditation: Let Go of Stress (Headspace)",
        "youtube_url": "https://www.youtube.com/watch?v=c1Ndym-IsQg",
        "visual_steps": [
            {"step": "5 Calm Sights", "caption": "Notice 5 calm shapes or colors around your study desk.", "caption_hi": "अपने आसपास दिखने वाली 5 शांत चीज़ें देखें।", "duration_sec": 12, "thumb_url": "/assets/resources/steps/ground_1_see.svg"},
            {"step": "4 Textures", "caption": "Feel 4 surfaces: chair, sleeve, desk, warm mug.", "caption_hi": "4 अलग सतहों का स्पर्श महसूस करें।", "duration_sec": 12, "thumb_url": "/assets/resources/steps/ground_2_touch.svg"},
            {"step": "3 Sounds & 2 Scents", "caption": "Listen to 3 quiet sounds and notice 2 comforting scents.", "caption_hi": "बारिश या आसपास की 3 आवाज़ें और 2 सुगंध महसूस करें।", "duration_sec": 18, "thumb_url": "/assets/resources/steps/ground_3_sound.svg"},
            {"step": "1 Slow Breath", "caption": "Take 1 slow breath: only one step is needed right now.", "caption_hi": "1 गहरी साँस लें — अभी केवल एक छोटा कदम काफी है।", "duration_sec": 18, "thumb_url": "/assets/resources/steps/ground_4_breath.svg"},
        ],
        "related_ids": ["res_box_breathing", "res_video_exam_calm", "res_sleep_winddown"],
    },
    "res_stress_science": {
        "sound_preset": "ocean_wave",
        "youtube_id": "bfMw8OAGXTg",
        "youtube_title": "Exam Skills: 6 Tips for Dealing With Study Stress (BBC Learning English)",
        "youtube_url": "https://www.youtube.com/watch?v=bfMw8OAGXTg",
        "visual_steps": [
            {"step": "1. Start-of-Sem Rhythm", "caption": "Fresh energy builds early habits and realistic goals.", "caption_hi": "सेमेस्टर की शुरुआत में संतुलित दिनचर्या बनाएं।", "duration_sec": 15, "thumb_url": "/assets/resources/steps/stress_1_week1.svg"},
            {"step": "2. Mid-Sem Check", "caption": "Notice early signs of fatigue when deadlines overlap.", "caption_hi": "मिड-सेमेस्टर दबाव के शुरुआती संकेतों को पहचानें।", "duration_sec": 15, "thumb_url": "/assets/resources/steps/stress_2_midsem.svg"},
            {"step": "3. Shared Support", "caption": "Connect early with MINDMATES, Mentors, or Counselors.", "caption_hi": "MINDMATES, मेंटर या काउंसलर से समय पर बात करें।", "duration_sec": 15, "thumb_url": "/assets/resources/steps/stress_3_care.svg"},
        ],
        "related_ids": ["res_pomodoro_balance", "res_video_exam_calm", "res_grounding_audio"],
    },
    "res_video_exam_calm": {
        "sound_preset": "ocean_wave",
        "youtube_id": "-ZIgyKdCMe8",
        "youtube_title": "Calming Guided Breathing Method (Pocket Breath Coach)",
        "youtube_url": "https://www.youtube.com/watch?v=-ZIgyKdCMe8",
        "visual_steps": [
            {"step": "1. Steady Inhale", "caption": "Feet flat on the floor; inhale deeply for 4 slow counts.", "caption_hi": "पैर ज़मीन पर टिकाकर 4 सेकंड गहरी साँस अंदर लें।", "duration_sec": 15, "thumb_url": "/assets/resources/steps/breath_1_inhale.svg"},
            {"step": "2. Soft Hold", "caption": "Hold gently for 4s while dropping your shoulders.", "caption_hi": "कंधे ढीले रखकर 4 सेकंड साँस रोकें।", "duration_sec": 15, "thumb_url": "/assets/resources/steps/breath_2_hold.svg"},
            {"step": "3. Long Exhale", "caption": "Exhale smoothly for 6s to quiet exam nerves.", "caption_hi": "परीक्षा की घबराहट शांत करने को 6 सेकंड साँस छोड़ें।", "duration_sec": 18, "thumb_url": "/assets/resources/steps/breath_3_exhale.svg"},
        ],
        "related_ids": ["res_box_breathing", "res_grounding_audio", "res_stress_science"],
    },
    "res_video_yoga_flow": {
        "sound_preset": "singing_bowl",
        "youtube_id": "KQ4UMDbDH9M",
        "youtube_title": "10 Min Yoga Stretch Without Mat — Office & Desk Break (Yoga with Uliana)",
        "youtube_url": "https://www.youtube.com/watch?v=KQ4UMDbDH9M",
        "visual_steps": [
            {"step": "1. 20-20-20 Eye Break", "caption": "Look 20 feet away for 20 seconds to relax eye strain.", "caption_hi": "आँखों के आराम के लिए 20 सेकंड दूर देखें।", "duration_sec": 15, "thumb_url": "/assets/resources/steps/yoga_5_eyes.svg"},
            {"step": "2. Overhead Stretch", "caption": "Lift palms upward gently on a slow deep inhale.", "caption_hi": "गहरी साँस के साथ हाथ ऊपर की ओर तानें।", "duration_sec": 15, "thumb_url": "/assets/resources/steps/yoga_4_overhead.svg"},
            {"step": "3. Gentle Spinal Twist", "caption": "Turn smoothly right then left in your chair.", "caption_hi": "कुर्सी पर धीरे से दाएं और फिर बाएं कमर मोड़ें।", "duration_sec": 20, "thumb_url": "/assets/resources/steps/yoga_6_twist.svg"},
        ],
        "related_ids": ["res_desk_yoga", "res_pomodoro_balance", "res_sleep_winddown"],
    },
}


class CreatePostRequest(BaseModel):
    category: str = Field(default="Study Balance", max_length=60)
    title: str = Field(..., min_length=4, max_length=200)
    content: str = Field(..., min_length=10, max_length=2000)


class CreateCommentRequest(BaseModel):
    content: str = Field(..., min_length=2, max_length=1000)


class ReportContentRequest(BaseModel):
    post_id: Optional[str] = None
    comment_id: Optional[str] = None
    reason: str = Field(..., min_length=5, max_length=500)


class BlockUserRequest(BaseModel):
    post_id: str


class ModerationDecisionRequest(BaseModel):
    action: Literal["hide", "restore"]


class ResourceInteractRequest(BaseModel):
    interaction_type: Literal["viewed", "completed", "bookmarked"] = "viewed"
    duration_seconds: int = Field(default=120, ge=0, le=7200)
    mood_feeling_after: Optional[str] = Field(default=None, max_length=80)
    energy_or_relief_level: Optional[str] = Field(default=None, max_length=80)
    calmness_percentage: Optional[int] = Field(default=None, ge=0, le=100)


# ==========================================
# MINDMATES COMMUNITY
# ==========================================


@router.get("/community/posts")
def list_community_posts(
    category: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    blocked_ids = {
        b.blocked_user_id
        for b in db.query(UserBlock).filter(UserBlock.blocker_user_id == current_user.id).all()
    }
    q = db.query(CommunityPost).filter(CommunityPost.is_hidden.is_(False))
    if category and category != "All":
        q = q.filter(CommunityPost.category == category)
    posts = q.order_by(CommunityPost.created_at.desc()).limit(40).all()

    visible_posts = [p for p in posts if p.author_user_id not in blocked_ids]
    post_ids = [p.id for p in visible_posts]
    comments = (
        db.query(CommunityComment)
        .filter(CommunityComment.post_id.in_(post_ids), CommunityComment.is_hidden.is_(False))
        .order_by(CommunityComment.created_at.asc())
        .all()
        if post_ids
        else []
    )
    comments_by_post: dict[str, list] = {}
    for c in comments:
        if c.author_user_id in blocked_ids:
            continue
        comments_by_post.setdefault(c.post_id, []).append(
            {
                "id": c.id,
                "pseudonym": c.pseudonym,
                "content": c.content,
                "created_at": c.created_at,
            }
        )

    return [
        {
            "id": p.id,
            "pseudonym": p.pseudonym,
            "category": p.category,
            "title": p.title,
            "content": p.content,
            "upvotes": p.upvotes,
            "is_own_post": p.author_user_id == current_user.id,
            "is_moderated_flagged": p.is_moderated_flagged,
            "comments": comments_by_post.get(p.id, []),
            "created_at": p.created_at,
        }
        for p in visible_posts
    ]


@router.post("/community/posts", status_code=201)
def create_community_post(
    payload: CreatePostRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    flagged = bool(_UNSAFE_POST_RE.search(f"{payload.title} {payload.content}"))
    if flagged:
        raise HTTPException(
            status_code=400,
            detail="For community safety, posts referencing self-harm instructions cannot be published. Please reach out via CALMI or our 24/7 crisis support helplines.",
        )
    membership = (
        db.query(OrganizationMembership)
        .filter(OrganizationMembership.user_id == current_user.id, OrganizationMembership.status == "approved")
        .first()
    )
    post = CommunityPost(
        author_user_id=current_user.id,
        organization_id=membership.organization_id if membership else None,
        pseudonym=current_user.pseudonymous_handle,
        category=payload.category.strip(),
        title=payload.title.strip(),
        content=payload.content.strip(),
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return {
        "id": post.id,
        "pseudonym": post.pseudonym,
        "category": post.category,
        "title": post.title,
        "content": post.content,
        "upvotes": post.upvotes,
        "comments": [],
        "created_at": post.created_at,
    }


@router.post("/community/posts/{post_id}/upvote")
def upvote_post(
    post_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = db.query(CommunityPost).filter(CommunityPost.id == post_id, CommunityPost.is_hidden.is_(False)).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found.")
    post.upvotes += 1
    db.commit()
    return {"id": post.id, "upvotes": post.upvotes}


@router.post("/community/posts/{post_id}/comments", status_code=201)
def add_comment(
    post_id: str,
    payload: CreateCommentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = db.query(CommunityPost).filter(CommunityPost.id == post_id, CommunityPost.is_hidden.is_(False)).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found.")
    comment = CommunityComment(
        post_id=post.id,
        author_user_id=current_user.id,
        pseudonym=current_user.pseudonymous_handle,
        content=payload.content.strip(),
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return {
        "id": comment.id,
        "pseudonym": comment.pseudonym,
        "content": comment.content,
        "created_at": comment.created_at,
    }


@router.post("/community/reports", status_code=201)
def report_community_content(
    payload: ReportContentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not payload.post_id and not payload.comment_id:
        raise HTTPException(status_code=400, detail="Specify post_id or comment_id.")
    report = CommunityReport(
        reporter_user_id=current_user.id,
        post_id=payload.post_id,
        comment_id=payload.comment_id,
        reason=payload.reason.strip(),
    )
    db.add(report)
    if payload.post_id:
        post = db.query(CommunityPost).filter(CommunityPost.id == payload.post_id).first()
        if post:
            post.is_moderated_flagged = True
            post.moderation_reason = payload.reason.strip()[:250]
    db.commit()
    return {"reported": True, "report_id": report.id}


@router.post("/community/block")
def block_pseudonym(
    payload: BlockUserRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = db.query(CommunityPost).filter(CommunityPost.id == payload.post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found.")
    if post.author_user_id == current_user.id:
        raise HTTPException(status_code=400, detail="You cannot block your own pseudonym.")
    existing = (
        db.query(UserBlock)
        .filter(
            UserBlock.blocker_user_id == current_user.id,
            UserBlock.blocked_user_id == post.author_user_id,
        )
        .first()
    )
    if not existing:
        db.add(
            UserBlock(
                blocker_user_id=current_user.id,
                blocked_user_id=post.author_user_id,
                blocked_pseudonym=post.pseudonym,
            )
        )
        db.commit()
    return {"blocked": True, "pseudonym": post.pseudonym}


@router.get("/community/moderation/reports")
def list_moderation_reports(
    current_user: User = Depends(require_roles(["org_admin", "app_admin", "counselor"])),
    db: Session = Depends(get_db),
):
    rows = db.query(CommunityReport).order_by(CommunityReport.created_at.desc()).limit(30).all()
    posts = {p.id: p for p in db.query(CommunityPost).all()}
    return [
        {
            "id": r.id,
            "post_id": r.post_id,
            "post_title": posts[r.post_id].title if r.post_id in posts else None,
            "post_hidden": posts[r.post_id].is_hidden if r.post_id in posts else False,
            "reason": r.reason,
            "status": r.status,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.patch("/community/moderation/posts/{post_id}")
def moderate_post(
    post_id: str,
    payload: ModerationDecisionRequest,
    current_user: User = Depends(require_roles(["org_admin", "app_admin", "counselor"])),
    db: Session = Depends(get_db),
):
    post = db.query(CommunityPost).filter(CommunityPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found.")
    post.is_hidden = payload.action == "hide"
    db.query(CommunityReport).filter(CommunityReport.post_id == post_id).update({"status": "resolved"})
    db.commit()
    return {"post_id": post.id, "is_hidden": post.is_hidden}


# ==========================================
# RESOURCE HUB
# ==========================================


@router.get("/resources")
def list_resources(
    category: Optional[str] = Query(default=None),
    format_type: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    """Public & member Resource Hub listing self-help guides, yoga, breathing, audio, and videos."""
    q = db.query(ResourceLibrary)
    if category and category != "All":
        q = q.filter(ResourceLibrary.category == category)
    if format_type and format_type != "All":
        q = q.filter(ResourceLibrary.format_type == format_type)
    rows = q.order_by(ResourceLibrary.duration_minutes.asc()).all()
    return [
        {
            "id": r.id,
            "title": r.title,
            "title_hi": r.title_hi,
            "category": r.category,
            "format_type": r.format_type,
            "summary": r.summary,
            "summary_hi": r.summary_hi,
            "content_body": r.content_body,
            "duration_minutes": r.duration_minutes,
            "tags": r.tags_json,
            "language": r.language,
            "media_url": r.media_url,
            "image_url": (
                r.media_url
                if r.media_url and str(r.media_url).startswith("/")
                else _CATEGORY_IMAGE_MAP.get(r.category, "/assets/resources/resource_breathing.jpg")
            ),
            "sound_preset": _RESOURCE_MEDIA_EXTRAS.get(r.id, {}).get("sound_preset", "ocean_wave"),
            "youtube_id": _RESOURCE_MEDIA_EXTRAS.get(r.id, {}).get("youtube_id"),
            "youtube_title": _RESOURCE_MEDIA_EXTRAS.get(r.id, {}).get("youtube_title"),
            "youtube_url": _RESOURCE_MEDIA_EXTRAS.get(r.id, {}).get("youtube_url"),
            "visual_steps": _RESOURCE_MEDIA_EXTRAS.get(r.id, {}).get("visual_steps", []),
            "related_ids": _RESOURCE_MEDIA_EXTRAS.get(r.id, {}).get("related_ids", []),
        }
        for r in rows
    ]


@router.post("/resources/{resource_id}/interact", status_code=201)
def record_resource_interaction(
    resource_id: str,
    payload: ResourceInteractRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    res = db.query(ResourceLibrary).filter(ResourceLibrary.id == resource_id).first()
    if not res:
        raise HTTPException(status_code=404, detail="Resource not found.")
    inter = ResourceInteraction(
        user_id=current_user.id,
        resource_id=resource_id,
        interaction_type=payload.interaction_type,
        duration_seconds=payload.duration_seconds,
        mood_feeling_after=payload.mood_feeling_after,
        energy_or_relief_level=payload.energy_or_relief_level,
        calmness_percentage=payload.calmness_percentage,
    )
    db.add(inter)
    db.commit()
    return {
        "recorded": True,
        "resource_id": resource_id,
        "interaction_type": payload.interaction_type,
        "calmness_percentage": payload.calmness_percentage,
        "mood_feeling_after": payload.mood_feeling_after,
    }


@router.get("/resources/progress/me")
def get_my_remedy_progress(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return per-remedy practice count, calmness percentage ratings, and chronological progress."""
    rows = (
        db.query(ResourceInteraction, ResourceLibrary)
        .join(ResourceLibrary, ResourceLibrary.id == ResourceInteraction.resource_id)
        .filter(ResourceInteraction.user_id == current_user.id)
        .order_by(ResourceInteraction.created_at.desc())
        .limit(50)
        .all()
    )
    by_remedy: dict[str, dict] = {}
    history = []
    for inter, res in rows:
        entry = by_remedy.setdefault(
            res.id,
            {
                "resource_id": res.id,
                "title": res.title,
                "category": res.category,
                "sessions_completed": 0,
                "latest_calmness_pct": None,
                "latest_mood": None,
            },
        )
        if inter.interaction_type == "completed":
            entry["sessions_completed"] += 1
        if inter.calmness_percentage is not None and entry["latest_calmness_pct"] is None:
            entry["latest_calmness_pct"] = inter.calmness_percentage
            entry["latest_mood"] = inter.mood_feeling_after
        if inter.calmness_percentage is not None or inter.interaction_type == "completed":
            history.append(
                {
                    "id": inter.id,
                    "resource_id": res.id,
                    "title": res.title,
                    "mood_feeling_after": inter.mood_feeling_after,
                    "energy_or_relief_level": inter.energy_or_relief_level,
                    "calmness_percentage": inter.calmness_percentage,
                    "created_at": inter.created_at,
                }
            )
    return {"by_remedy": list(by_remedy.values()), "recent_logs": history[:20]}


@router.get("/resources/support-directory")
def get_support_call_directory(db: Session = Depends(get_db)):
    """Publicly accessible active Counselor, Doctor, and Desk Mentor contact directory with click-to-call numbers."""
    from app.models.counseling import CounselorProfile

    rows = db.query(CounselorProfile).filter(CounselorProfile.is_accepting.is_(True)).all()
    user_ids = [c.user_id for c in rows if c.user_id]
    active_uids = {
        u.id
        for u in db.query(User.id)
        .filter(User.id.in_(user_ids), User.is_active.is_(True), User.is_deleted.is_(False))
        .all()
    }
    rows = [c for c in rows if (not c.user_id) or (c.user_id in active_uids)]
    return [
        {
            "id": c.id,
            "full_name": c.full_name,
            "title": c.title,
            "role_category": c.role_category,
            "photo_url": c.photo_url,
            "experience_years": c.experience_years,
            "qualifications": c.qualifications,
            "hospital_or_clinic": c.hospital_or_clinic,
            "phone_number": c.phone_number,
            "email": c.email,
            "languages": c.languages_json,
            "availability_status": c.availability_status,
            "is_platform_team": c.is_platform_team,
        }
        for c in rows
    ]
