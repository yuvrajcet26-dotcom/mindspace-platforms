"""Idempotent startup seeding for questions, permissions, resources, and clearly labeled synthetic demo data."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password, utcnow
from app.models.analytics import AggregatedAnalytics, DailyCheckin
from app.models.community import CommunityComment, CommunityPost, ResourceLibrary
from app.models.counseling import CounselorProfile
from app.models.organization import Organization, OrganizationMembership
from app.models.system import AnnouncementEvent, ConsentRecord, LandingSiteConfig, Notification, PublicNotice
from app.models.user import RolePermission, User
from app.models.assessment import AssessmentQuestion
from app.services.id_generator import ensure_org_role_codes
from app.services.question_bank import ALL_QUESTIONS


ROLE_PERMISSION_SEEDS = [
    ("individual", "assessment:self", "Complete personal check-ins and view own history"),
    ("individual", "calmi:chat", "Converse with CALMI supportive assistant"),
    ("individual", "counselor:book", "Match and book counselor appointments"),
    ("individual", "community:participate", "Participate in MINDMATES peer support"),
    ("student", "assessment:self", "Complete personal check-ins and view own history"),
    ("student", "calmi:chat", "Converse with CALMI supportive assistant"),
    ("student", "counselor:book", "Book campus or remote counseling sessions"),
    ("student", "community:participate", "Participate in MINDMATES peer support"),
    ("professor", "analytics:anonymous_read", "View anonymized academic engagement overview"),
    ("professor", "announcements:manage", "Post awareness announcements and events"),
    ("professor", "resources:share", "Share self-help resources with classes"),
    ("hod", "department:supervise", "Supervise department mentors, counselors, doctors, and report to Principal"),
    ("principal", "campus:supervise", "Supervise all departments and forward reports to Organization Admin"),
    ("app_admin", "app:manage_team", "Administer platform application team, approve team leaves, and oversee analytics"),
    ("doctor", "counseling:session", "Conduct student wellness consultations and urgent checks"),
    ("org_admin", "org:manage_users", "Invite, approve, and manage student and professor accounts"),
    ("org_admin", "analytics:institutional_read", "View strictly anonymized institutional trends"),
    ("org_admin", "org:settings", "Configure organization settings and reports"),
    ("counselor", "appointments:manage", "Manage availability and student appointments"),
    ("counselor", "counseling:session", "Host secure online counseling sessions"),
]


RESOURCE_SEEDS = [
    {
        "id": "res_box_breathing",
        "title": "4-4-4-4 Box Breathing for Exam Calm",
        "title_hi": "परीक्षा शांति के लिए 4-4-4-4 बॉक्स ब्रीदिंग",
        "category": "Breathing Exercises",
        "format_type": "breathing",
        "summary": "A 4-minute paced breathing guide to steady your heart rate before exams, presentations, or tough study blocks.",
        "summary_hi": "परीक्षा या कठिन अध्ययन से पहले मन और सांस को स्थिर करने का 4 मिनट का आसान अभ्यास।",
        "content_body": "Sit comfortably with shoulders relaxed. Inhale slowly for 4 seconds, hold gently for 4 seconds, exhale smoothly for 4 seconds, and pause for 4 seconds. Repeat 6 cycles while keeping your attention on the sensation of air moving.",
        "duration_minutes": 4,
        "tags_json": ["exam-stress", "breathing", "quick-reset", "low-energy"],
        "language": "bilingual",
        "media_url": "/assets/resources/resource_breathing.jpg",
    },
    {
        "id": "res_sleep_winddown",
        "title": "Campus Sleep Hygiene & Screen Wind-Down",
        "title_hi": "बेहतर नींद और स्क्रीन विराम की दिनचर्या",
        "category": "Sleep Hygiene",
        "format_type": "article",
        "summary": "Practical steps for hostel or home routines to improve sleep regularity during assignment-heavy weeks.",
        "summary_hi": "असाइनमेंट वाले व्यस्त सप्ताह में नींद की गुणवत्ता सुधारने के व्यावहारिक तरीके।",
        "content_body": "1) Dim room lights and switch devices to warm mode 45 minutes before bed. 2) Write tomorrow's top 3 study tasks on paper so your brain stops rehearsing deadlines at midnight. 3) Keep wake-up time within a 45-minute window even on weekends.",
        "duration_minutes": 6,
        "tags_json": ["sleep", "routine", "fatigue", "hostel-friendly"],
        "language": "bilingual",
        "media_url": "/assets/resources/resource_sleep.jpg",
    },
    {
        "id": "res_desk_yoga",
        "title": "10-Minute Desk & Neck Release Yoga",
        "title_hi": "10 मिनट की डेस्क और गर्दन स्ट्रेचिंग योग",
        "category": "Yoga",
        "format_type": "yoga",
        "summary": "Gentle seated and standing stretches designed to release tension built up during long coding or reading sessions.",
        "summary_hi": "लंबे समय तक पढ़ाई या स्क्रीन पर काम करने के बाद शरीर का तनाव कम करने के लिए सरल योग।",
        "content_body": "Begin with 5 slow shoulder rolls backward, then seated cat-cow spinal stretches for 6 breaths, gentle neck side-tilts (hold 20s each side), and end with child's pose or forward fold to release lower back tension.",
        "duration_minutes": 10,
        "tags_json": ["yoga", "body-tension", "restlessness", "study-break"],
        "language": "bilingual",
        "media_url": "/assets/resources/resource_yoga.jpg",
    },
    {
        "id": "res_pomodoro_balance",
        "title": "Realistic Study-Life Balance & Anti-Overwhelm Planning",
        "title_hi": "अध्ययन-जीवन संतुलन और समय प्रबंधन मार्गदर्शिका",
        "category": "Study-Life Balance",
        "format_type": "article",
        "summary": "Break large syllabus goals into compassionate 25-minute sprints without burnout or perfectionism traps.",
        "summary_hi": "बड़े सिलेबस को बिना थकान के छोटे-ोटे प्रभावी चरणों में बाँटने की तकनीक।",
        "content_body": "Pick one concrete milestone (e.g., 'outline 2 pages' rather than 'finish unit'). Work 25 minutes, stand and hydrate for 5 minutes. Schedule at least one guilt-free 45-minute restorative break daily for movement, music, or calling a friend.",
        "duration_minutes": 7,
        "tags_json": ["time-management", "focus", "overwhelm", "academics"],
        "language": "bilingual",
        "media_url": "/assets/resources/resource_balance.jpg",
    },
    {
        "id": "res_grounding_audio",
        "title": "5-4-3-2-1 Sensory Grounding Guided Practice",
        "title_hi": "5-4-3-2-1 संवेदी ग्राउंडिंग अभ्यास (ऑडियो गाइड)",
        "category": "Mindfulness",
        "format_type": "audio",
        "summary": "Calm racing 'what-if' thoughts by gently anchoring attention to five sights, four sounds, and steady breathing.",
        "summary_hi": "मन की तेज़ चिंताओं को शांत करने के लिए वर्तमान क्षण से जुड़ने का सरल अभ्यास।",
        "content_body": "Notice 5 things you can see around you, 4 textures you can touch, 3 distinct sounds you hear, 2 calm scents, and 1 steady slow breath. Speak kindly to yourself: 'Right now, in this moment, I can take one small step.'",
        "duration_minutes": 5,
        "tags_json": ["mindfulness", "worries", "grounding", "audio"],
        "language": "bilingual",
        "media_url": "/assets/resources/resource_mindfulness.jpg",
    },
    {
        "id": "res_stress_science",
        "title": "Understanding Semester Burnout & Asking Early for Support",
        "title_hi": "सेमेस्टर थकान को समझना और समय पर सहायता लेना",
        "category": "Stress Management",
        "format_type": "video",
        "summary": "Short educational session exploring why mid-to-end semester pressure builds up and how peer + counselor support helps.",
        "summary_hi": "मिड और एंड-सेमेस्टर के दबाव को समझने और सहायता प्रणाली से जुड़ने की शैक्षिक सामग्री।",
        "content_body": "Semester workload shifts from excitement in Week 1 to overlapping mid-term deadlines and pre-exam fatigue. Recognizing early signals like sleep disruption or low motivation allows proactive micro-adjustments before burnout sets in.",
        "duration_minutes": 8,
        "tags_json": ["stress-management", "burnout", "semester", "psychoeducation"],
        "language": "bilingual",
        "media_url": "/assets/resources/resource_stress.jpg",
    },
    {
        "id": "res_video_exam_calm",
        "title": "Guided Pre-Exam Calm Video & Breath Reset",
        "title_hi": "परीक्षा से पहले मन शांत करने का वीडियो मार्गदर्शन",
        "category": "Breathing Exercises",
        "format_type": "video",
        "summary": "A visual 3-minute guided breath-and-posture video session to quiet test anxiety right before entering the exam hall.",
        "summary_hi": "परीक्षा हॉल से पहले घबराहट कम करने वाला 3 मिनट का दृश्य और श्वास वीडियो सत्र।",
        "content_body": "Relax your shoulders down, drop your gaze from harsh screens, and synchronize with the guided wave motion: inhale for 4 counts, soften jaw on a 6-count exhale, and affirm one realistic step forward.",
        "duration_minutes": 3,
        "tags_json": ["video", "exam-stress", "breathing", "pre-exam"],
        "language": "bilingual",
        "media_url": "/assets/resources/resource_breathing.jpg",
    },
    {
        "id": "res_video_yoga_flow",
        "title": "Seated Student Posture & Mindful Stretch Video",
        "title_hi": "छात्रों के लिए डेस्क योगा और स्ट्रेचिंग वीडियो",
        "category": "Yoga",
        "format_type": "video",
        "summary": "Follow visual animated posture cues for shoulder rolls, spinal lengthening, and eye relaxation between lectures.",
        "summary_hi": "लेक्चर के बीच कंधों, गर्दन और आँखों को आराम देने वाले सरल दृश्य योग अभ्यास।",
        "content_body": "Step 1: Look 20 feet away for 20 seconds to rest eyes. Step 2: Interlace fingers and reach upward for 2 slow breaths. Step 3: Gentle seated spinal twist left and right. Step 4: Drop shoulders and close with 3 calm breaths.",
        "duration_minutes": 6,
        "tags_json": ["video", "yoga", "posture", "eyes"],
        "language": "bilingual",
        "media_url": "/assets/resources/resource_yoga.jpg",
    },
]


def seed_application_team(db: Session) -> None:
    """Idempotently ensure the dedicated MindSpace Application & Support Team accounts exist with unique credentials."""
    now = utcnow().replace(minute=0, second=0, microsecond=0)
    slots_a = [
        (now + timedelta(days=1, hours=2)).isoformat(),
        (now + timedelta(days=1, hours=5)).isoformat(),
        (now + timedelta(days=2, hours=3)).isoformat(),
        (now + timedelta(days=3, hours=4)).isoformat(),
    ]
    app_team_accounts = [
        {
            "id": "user-app-yuvraj",
            "full_name": "Yuvraj Patil",
            "username": "yuvraj001@mindspace_admin",
            "old_usernames": {"yuvraj_patil_admin"},
            "application_id": "MindSpace_APP_OWNER_YUVRAJ_001",
            "email": "yuvraj.owner@mindspace.platform",
            "password": "MindSpace@Yuvraj26!",
            "role": "app_admin",
            "designation": "Primary Administration Owner",
            "old_designations": {None, ""},
            "mobile_number": "+91-7262039577",
            "profile_photo_url": "/assets/team/counselor_kabir.png",
            "handle": "AppOwner_Yuvraj",
        },
        {
            "id": "user-app-vidhi",
            "full_name": "Vidhi Patil",
            "username": "vidhi002@mindspace_admin",
            "old_usernames": {"vidhi_patil_admin"},
            "application_id": "MindSpace_APP_OWNER_VIDHI_002",
            "email": "vidhi.owner@mindspace.platform",
            "password": "MindSpace@Vidhi26!",
            "role": "app_admin",
            "designation": "Manager",
            "old_designations": {None, "", "Administration Owner"},
            "mobile_number": "+91-9820099001",
            "profile_photo_url": "/assets/team/mentor_desk.png",
            "handle": "AppOwner_Vidhi",
        },
        {
            "id": "user-app-payal",
            "full_name": "Payal Patil",
            "username": "payal003@mindspace_admin",
            "old_usernames": {"payal_patil_admin"},
            "application_id": "MindSpace_APP_OWNER_PAYAL_003",
            "email": "payal.owner@mindspace.platform",
            "password": "MindSpace@Payal26!",
            "role": "app_admin",
            "designation": "CEO",
            "old_designations": {None, "", "Administration Owner", "Administration CEO"},
            "mobile_number": "+91-9820099002",
            "profile_photo_url": "/assets/team/counselor_meera.png",
            "handle": "AppOwner_Payal",
        },
        {
            "id": "user-app-kavita-doctor",
            "full_name": "Prof. Dr. Kavita Patil",
            "username": "kavita004@mindspace_doctor",
            "old_usernames": {"kavita_app_doctor"},
            "application_id": "MindSpace_APP_DOCTOR_KAVITA_004",
            "email": "kavita.doctor@mindspace.platform",
            "password": "MindSpace@KavitaDoc26!",
            "role": "doctor",
            "designation": "Application Doctor",
            "old_designations": {None, "", "Application Support Doctor"},
            "mobile_number": "+91-9820099003",
            "profile_photo_url": "/assets/team/doctor_ananya.png",
            "handle": "AppDoctor_Kavita",
        },
        {
            "id": "user-app-kavita-prof",
            "full_name": "Prof. Dr. Kavita Patil (Professor)",
            "username": "kavita005@mindspace_professor",
            "old_usernames": {"kavita_app_prof"},
            "application_id": "MindSpace_APP_PROF_KAVITA_005",
            "email": "kavita.prof@mindspace.platform",
            "password": "MindSpace@KavitaProf26!",
            "role": "professor",
            "designation": "Application Professor",
            "old_designations": {None, "", "Application Support Professor"},
            "mobile_number": "+91-9820099003",
            "profile_photo_url": "/assets/team/doctor_ananya.png",
            "handle": "AppProf_Kavita",
        },
        {
            "id": "user-app-mokshada-counselor",
            "full_name": "Prof. Mokshada Kachwe",
            "username": "mokshada006@mindspace_counselor",
            "old_usernames": {"mokshada_app_counselor"},
            "application_id": "MindSpace_APP_COUNSELOR_MOKSHADA_006",
            "email": "mokshada.counselor@mindspace.platform",
            "password": "MindSpace@MokshadaC26!",
            "role": "counselor",
            "designation": "Application Counselor",
            "old_designations": {None, "", "Application Support Counselor"},
            "mobile_number": "+91-9820099004",
            "profile_photo_url": "/assets/team/counselor_meera.png",
            "handle": "AppCounselor_Mokshada",
        },
        {
            "id": "user-app-mokshada-prof",
            "full_name": "Prof. Mokshada Kachwe (Professor)",
            "username": "mokshada007@mindspace_professor",
            "old_usernames": {"mokshada_app_prof"},
            "application_id": "MindSpace_APP_PROF_MOKSHADA_007",
            "email": "mokshada.prof@mindspace.platform",
            "password": "MindSpace@MokshadaProf26!",
            "role": "professor",
            "designation": "Application Professor",
            "old_designations": {None, "", "Application Support Professor"},
            "mobile_number": "+91-9820099004",
            "profile_photo_url": "/assets/team/counselor_meera.png",
            "handle": "AppProf_Mokshada",
        },
    ]

    for spec in app_team_accounts:
        existing = (
            db.query(User)
            .filter((User.id == spec["id"]) | (User.email == spec["email"]) | (User.username == spec["username"]))
            .first()
        )
        if not existing:
            u = User(
                id=spec["id"],
                full_name=spec["full_name"],
                username=spec["username"],
                application_id=spec["application_id"],
                email=spec["email"],
                password_hash=hash_password(spec["password"]),
                role=spec["role"],
                designation=spec.get("designation"),
                is_app_team=True,
                availability_status="available",
                preferred_language="en",
                country="India",
                age=32,
                age_verified=True,
                mobile_number=spec["mobile_number"],
                profile_photo_url=spec["profile_photo_url"],
                pseudonymous_handle=spec["handle"],
                email_verified=True,
                is_active=True,
            )
            db.add(u)
            db.flush()
            db.add(ConsentRecord(user_id=u.id, consent_type="privacy_policy", version="1.0", accepted=True))
            db.add(ConsentRecord(user_id=u.id, consent_type="terms_and_conditions", version="1.0", accepted=True))
        else:
            if existing.username in spec.get("old_usernames", set()):
                if not db.query(User).filter(User.username == spec["username"], User.id != existing.id).first():
                    existing.username = spec["username"]
            if existing.designation in spec.get("old_designations", {None, ""}):
                existing.designation = spec["designation"]
            if existing.full_name.startswith("Principal Dr. Kavita") or existing.full_name.endswith(" (Doctor)") or existing.full_name.endswith(" (Counselor)"):
                existing.full_name = spec["full_name"]

    # Platform specialist profiles for App Doctor Kavita & App Counselor Mokshada
    cp_kavita = db.query(CounselorProfile).filter(CounselorProfile.id == "app-doctor-kavita").first()
    if not cp_kavita:
        db.add(
            CounselorProfile(
                id="app-doctor-kavita",
                user_id="user-app-kavita-doctor",
                organization_id=None,
                full_name="Prof. Dr. Kavita Patil",
                title="Application Doctor",
                role_category="doctor",
                photo_url="/assets/team/doctor_ananya.png",
                experience_years=12,
                qualifications="MD, Academic Leadership & Student Wellness Physician",
                hospital_or_clinic="MindSpace Application Support Team",
                phone_number="+91-9820099003",
                email="kavita.doctor@mindspace.platform",
                is_platform_team=True,
                availability_status="available",
                bio="Application Doctor assisting individual and escalated campus students with preventive wellness and urgent 5-minute triage.",
                specializations_json=["Urgent Wellness Triage", "Stress & Sleep Recovery", "Preventive Care"],
                languages_json=["English", "Hindi", "Marathi"],
                appointment_types_json=["video", "chat", "in_person"],
                availability_slots_json=slots_a,
                rating=4.9,
                is_accepting=True,
            )
        )
    else:
        if cp_kavita.full_name == "Principal Dr. Kavita Patil":
            cp_kavita.full_name = "Prof. Dr. Kavita Patil"
        if cp_kavita.title == "Application & Support Team Doctor":
            cp_kavita.title = "Application Doctor"

    cp_mok = db.query(CounselorProfile).filter(CounselorProfile.id == "app-counselor-mokshada").first()
    if not cp_mok:
        db.add(
            CounselorProfile(
                id="app-counselor-mokshada",
                user_id="user-app-mokshada-counselor",
                organization_id=None,
                full_name="Prof. Mokshada Kachwe",
                title="Application Counselor",
                role_category="counselor",
                photo_url="/assets/team/counselor_meera.png",
                experience_years=9,
                qualifications="M.Tech / Student Wellbeing Counselor & Faculty Guide",
                hospital_or_clinic="MindSpace Application Support Team",
                phone_number="+91-9820099004",
                email="mokshada.counselor@mindspace.platform",
                is_platform_team=True,
                availability_status="available",
                bio="Application Counselor providing calm bilingual guidance, exam stress planning, and Google Meet video sessions.",
                specializations_json=["Counseling Guidance", "Academic Balance", "Anxiety & Focus Support"],
                languages_json=["English", "Hindi", "Marathi"],
                appointment_types_json=["video", "chat", "in_person"],
                availability_slots_json=slots_a,
                rating=4.9,
                is_accepting=True,
            )
        )
    else:
        if cp_mok.title == "Application & Support Team Counselor":
            cp_mok.title = "Application Counselor"
    db.commit()


def seed_database(db: Session) -> None:
    """Populate static catalogs, Application Team, and synthetic demonstration fixtures idempotently."""
    # 1. Role permissions
    existing_perms = {(p.role, p.permission_key) for p in db.query(RolePermission).all()}
    for role, perm, desc in ROLE_PERMISSION_SEEDS:
        if (role, perm) not in existing_perms:
            db.add(RolePermission(role=role, permission_key=perm, description=desc))

    # 2. Assessment questions (keep tracks up-to-date idempotently)
    existing_q_ids = {q_id for (q_id,) in db.query(AssessmentQuestion.id).all()}
    for q in ALL_QUESTIONS:
        if q["id"] not in existing_q_ids:
            db.add(AssessmentQuestion(**q))

    # 3. Resource Hub library (insert missing and update media visuals cleanly)
    existing_resources = {row.id: row for row in db.query(ResourceLibrary).all()}
    for r in RESOURCE_SEEDS:
        if r["id"] not in existing_resources:
            db.add(ResourceLibrary(**r))
        else:
            row = existing_resources[r["id"]]
            if not row.media_url or not str(row.media_url).startswith("/assets/"):
                row.media_url = r["media_url"]

    # Ensure every existing non-platform organization has role-specific affiliation codes
    for org_row in db.query(Organization).filter(Organization.id != "org-platform-mindspace").all():
        ensure_org_role_codes(db, org_row)

    db.commit()

    # 4. Dedicated Application & Support Team accounts (always ensured idempotently)
    seed_application_team(db)

    # 4b. Seed Landing Page CMS Config (+91 7262039577 / work64994@gmail.com) & initial Notice Board items
    if not db.query(LandingSiteConfig).filter(LandingSiteConfig.id == "default").first():
        db.add(
            LandingSiteConfig(
                id="default",
                about_highlights_json=[
                    "One-question-at-a-time gentle check-ins",
                    "Bilingual English & हिन्दी CALMI guidance",
                    "Separate Original Custom Survey tracking",
                    "MINDMATES pseudonymous peer support",
                    "Private counselor video & chat booking",
                    "Strict non-diagnostic, privacy-first design",
                ],
                about_email="work64994@gmail.com",
                contact_email="work64994@gmail.com",
                contact_phone="+91 7262039577",
            )
        )
        db.commit()
    if db.query(PublicNotice).count() == 0:
        db.add_all(
            [
                PublicNotice(
                    title="Welcome to MindSpace — Official Support Channels Live",
                    message="Students and colleges can now verify via email OTP, connect on CALMI EN/HI, and reach our Application Team directly via work64994@gmail.com or +91 7262039577.",
                    category="Announcement",
                    author_name="Yuvraj Patil",
                    is_pinned=True,
                    is_active=True,
                ),
                PublicNotice(
                    title="Weekly 5-Min Urgent Care & Exam Stress Drop-In Hours",
                    message="Faculty-guided breathing, nature sound therapy remedies, and confidential counselor slots are active all week across all enrolled departments.",
                    category="Event",
                    author_name="Payal Patil (CEO)",
                    is_pinned=False,
                    is_active=True,
                ),
            ]
        )
        db.commit()

    # 5. Sandbox preview org & demo accounts (repaired idempotently whenever live API keys are NOT all active)
    if not get_settings().all_api_keys_active():
        _ensure_sandbox_preview_accounts(db)


def _ensure_sandbox_preview_accounts(db: Session) -> None:
    """Idempotently ensure Horizon Institute and all 8+ Campus Sandbox Preview Accounts work until live API keys are active."""
    demo_org = db.query(Organization).filter(Organization.id == "org-demo-mindspace-uni").first()
    if not demo_org:
        demo_org = Organization(
            id="org-demo-mindspace-uni",
            name="Horizon Institute of Technology (Synthetic Demo)",
            org_type="College",
            institution_email="wellbeing-admin@horizon-demo.edu",
            contact_person="Yuvraj Patil",
            designation="Administration Owner",
            official_contact_number="+91-9876543210",
            address="Academic Innovation Campus, Pune",
            country="India",
            state="Maharashtra",
            city="Pune",
            website="https://mindspace-demo.edu.example",
            logo_url="/mindspace-poster-logo.png",
            organization_code="HORIZON2026",
            sender_email="wellbeing@horizon-demo.edu",
            official_email_verified=True,
            auto_approve_domain=True,
        )
        db.add(demo_org)
        db.flush()
    ensure_org_role_codes(db, demo_org)

    demo_pw = hash_password("MindSpaceDemo!2026")
    sandbox_specs = [
        {
            "id": "user-demo-individual",
            "full_name": "Aarav Sharma (Synthetic Demo)",
            "username": "aarav_demo",
            "email": "individual@mindspace.demo",
            "role": "individual",
            "mobile_number": "+91-9811100001",
            "pseudonymous_handle": "CalmRiver_21",
            "age": 21,
            "photo": None,
            "trusted_name": "Riya Sharma",
            "trusted_phone": "+91-9000000001",
        },
        {
            "id": "user-demo-student",
            "full_name": "Priya Verma (Synthetic Demo)",
            "username": "priya_student",
            "email": "student@horizon-demo.edu",
            "role": "student",
            "mobile_number": "+91-9811100002",
            "pseudonymous_handle": "QuietBanyan_08",
            "age": 20,
            "photo": None,
            "trusted_name": "Campus Mentor Desk",
            "trusted_phone": "+91-9000000002",
        },
        {
            "id": "user-demo-professor",
            "full_name": "Prof. Rajesh Kulkarni (Synthetic Demo)",
            "username": "rajesh_prof",
            "email": "professor@horizon-demo.edu",
            "role": "professor",
            "mobile_number": "+91-9811100003",
            "pseudonymous_handle": "FacultyMentor_42",
            "age": 42,
            "photo": "/assets/team/counselor_kabir.png",
        },
        {
            "id": "user-demo-hod",
            "full_name": "Prof. Mokshada Kachwe (HOD Sandbox)",
            "username": "mokshada_hod",
            "email": "hod@horizon-demo.edu",
            "role": "hod",
            "mobile_number": "+91-9811100004",
            "pseudonymous_handle": "HOD_CSE_01",
            "age": 44,
            "photo": "/assets/team/doctor_ananya.png",
        },
        {
            "id": "user-demo-principal",
            "full_name": "Dr. Kavita Patil (Principal Sandbox)",
            "username": "kavita_principal",
            "email": "principal@horizon-demo.edu",
            "role": "principal",
            "mobile_number": "+91-9811100005",
            "pseudonymous_handle": "Principal_01",
            "age": 50,
            "photo": "/assets/team/counselor_meera.png",
        },
        {
            "id": "user-demo-admin",
            "full_name": "Yuvraj Patil (Org Admin Sandbox)",
            "username": "yuvraj_admin",
            "email": "admin@horizon-demo.edu",
            "role": "org_admin",
            "mobile_number": "+91-9811100006",
            "pseudonymous_handle": "WellbeingLead_01",
            "age": 28,
            "photo": "/assets/team/counselor_kabir.png",
        },
        {
            "id": "user-demo-counselor-1",
            "full_name": "Meera Nair, M.Phil Counseling",
            "username": "meera_counselor",
            "email": "counselor@mindspace.demo",
            "role": "counselor",
            "mobile_number": "+91-9820011223",
            "pseudonymous_handle": "CounselorMeera",
            "age": 34,
            "photo": "/assets/team/counselor_meera.png",
        },
        {
            "id": "user-demo-counselor-2",
            "full_name": "Kabir Joshi, Counseling Psychologist",
            "username": "kabir_counselor",
            "email": "kabir.counselor@mindspace.demo",
            "role": "counselor",
            "mobile_number": "+91-9820044556",
            "pseudonymous_handle": "CounselorKabir",
            "age": 36,
            "photo": "/assets/team/counselor_kabir.png",
            "lang": "hi",
        },
        {
            "id": "user-demo-doctor-1",
            "full_name": "Dr. Payal Patil, MBBS, MD (Doctor Sandbox)",
            "username": "dr_payal_patil",
            "email": "doctor@mindspace.demo",
            "role": "doctor",
            "mobile_number": "+91-9820077889",
            "pseudonymous_handle": "DoctorPayal",
            "age": 35,
            "photo": "/assets/team/doctor_ananya.png",
        },
        {
            "id": "user-demo-mentor-1",
            "full_name": "Prof. Vidhi Patil — Professor & Mentor",
            "username": "vidhi_mentor",
            "email": "mentor@mindspace.demo",
            "role": "counselor",
            "mobile_number": "+91-9820099001",
            "pseudonymous_handle": "MentorVidhi",
            "age": 26,
            "photo": "/assets/team/mentor_desk.png",
        },
    ]

    for spec in sandbox_specs:
        existing = (
            db.query(User)
            .filter((User.email == spec["email"]) | (User.id == spec["id"]))
            .first()
        )
        if not existing:
            existing = User(
                id=spec["id"],
                full_name=spec["full_name"],
                username=spec["username"],
                email=spec["email"],
                password_hash=demo_pw,
                role=spec["role"],
                preferred_language=spec.get("lang", "en"),
                country="India",
                age=spec["age"],
                age_verified=True,
                mobile_number=spec["mobile_number"],
                profile_photo_url=spec["photo"],
                pseudonymous_handle=spec["pseudonymous_handle"],
                email_verified=True,
                is_active=True,
                trusted_contact_name=spec.get("trusted_name"),
                trusted_contact_phone=spec.get("trusted_phone"),
            )
            db.add(existing)
            db.flush()
        else:
            existing.password_hash = demo_pw
            existing.role = spec["role"]
            existing.email_verified = True

    membership_specs = [
        ("student@horizon-demo.edu", "student", "Computer Engineering", "mid", "TE Computer - Div A", "Student"),
        ("professor@horizon-demo.edu", "professor", "Computer Engineering", "mid", "TE Computer - Div A", "Class Mentor & Counselor"),
        ("hod@horizon-demo.edu", "hod", "Computer Engineering", "mid", "All CSE Batches", "Head of Department"),
        ("principal@horizon-demo.edu", "principal", "Administration", "mid", "All Departments", "Campus Principal"),
        ("admin@horizon-demo.edu", "org_admin", "Student Wellbeing Cell", "mid", None, "Organization Admin"),
        ("counselor@mindspace.demo", "counselor", "Student Counseling", "mid", None, "Campus Counselor"),
        ("doctor@mindspace.demo", "doctor", "Campus Health & Wellness", "mid", None, "Campus Doctor"),
        ("mentor@mindspace.demo", "counselor", "Peer Desk Support", "mid", "TE Computer - Div A", "Desk Mentor"),
    ]
    for email_addr, role_org, dept, phase, m_class, subrole in membership_specs:
        u_row = db.query(User).filter(User.email == email_addr).first()
        if not u_row:
            continue
        has_mem = (
            db.query(OrganizationMembership)
            .filter(
                OrganizationMembership.organization_id == demo_org.id,
                OrganizationMembership.user_id == u_row.id,
            )
            .first()
        )
        if not has_mem:
            db.add(
                OrganizationMembership(
                    organization_id=demo_org.id,
                    user_id=u_row.id,
                    role_in_org=role_org,
                    status="approved",
                    department=dept,
                    mentoring_class=m_class,
                    org_subrole=subrole,
                    availability_status="available",
                    semester_phase=phase,
                    verified_via="demo_seed",
                )
            )
    db.commit()

    # Check whether extra fixture catalog (CounselorProfile / posts / analytics) needs initial seeding
    if db.query(CounselorProfile).filter(CounselorProfile.id == "counselor-meera").first():
        return

    demo_users = db.query(User).filter(User.email.in_([s["email"] for s in sandbox_specs])).all()

    # Consent records for seeded demo users
    for u in demo_users:
        db.add(ConsentRecord(user_id=u.id, consent_type="privacy_policy", version="1.0", accepted=True))
        db.add(ConsentRecord(user_id=u.id, consent_type="terms_and_conditions", version="1.0", accepted=True))

    # Counselors with open slots across upcoming days
    now = utcnow().replace(minute=0, second=0, microsecond=0)
    slots_1 = [
        (now + timedelta(days=1, hours=2)).isoformat(),
        (now + timedelta(days=1, hours=5)).isoformat(),
        (now + timedelta(days=2, hours=3)).isoformat(),
        (now + timedelta(days=3, hours=4)).isoformat(),
    ]
    slots_2 = [
        (now + timedelta(days=1, hours=4)).isoformat(),
        (now + timedelta(days=2, hours=1)).isoformat(),
        (now + timedelta(days=3, hours=2)).isoformat(),
        (now + timedelta(days=4, hours=3)).isoformat(),
    ]
    db.add(
        CounselorProfile(
            id="counselor-meera",
            user_id="user-demo-counselor-1",
            organization_id=demo_org.id,
            full_name="Meera Nair, M.Phil Counseling",
            title="Campus & Platform Student Wellbeing Counselor",
            role_category="counselor",
            photo_url="/assets/team/counselor_meera.png",
            experience_years=8,
            qualifications="M.Phil Clinical & Counseling Psychology, UGC-NET",
            hospital_or_clinic="Horizon Wellbeing Centre & MindSpace Care Team",
            phone_number="+91-9820011223",
            email="counselor@mindspace.demo",
            is_platform_team=True,
            availability_status="available",
            bio="8+ years supporting college students with exam anxiety, sleep disruption, homesickness, and study-life balance with warm CBT-informed guidance.",
            specializations_json=["Academic Stress", "Sleep Routine", "Time Management", "Adjustment Support"],
            languages_json=["English", "Hindi", "Malayalam"],
            appointment_types_json=["video", "chat", "in_person"],
            availability_slots_json=slots_1,
            rating=4.9,
            is_accepting=True,
        )
    )
    db.add(
        CounselorProfile(
            id="counselor-kabir",
            user_id="user-demo-counselor-2",
            organization_id=None,
            full_name="Kabir Joshi, Counseling Psychologist",
            title="MindSpace App Care Team Psychologist (EN/HI)",
            role_category="counselor",
            photo_url="/assets/team/counselor_kabir.png",
            experience_years=7,
            qualifications="M.A. Applied Psychology, Certified CBT Practitioner",
            hospital_or_clinic="MindSpace National Platform Care Team",
            phone_number="+91-9820044556",
            email="kabir.counselor@mindspace.demo",
            is_platform_team=True,
            availability_status="available",
            bio="Works collaboratively with individual and campus students on overthinking, peer confidence, and sustainable daily habits.",
            specializations_json=["Overthinking & Worry", "Peer Confidence", "Career Clarity", "Mindfulness"],
            languages_json=["Hindi", "English", "Marathi"],
            appointment_types_json=["video", "chat"],
            availability_slots_json=slots_2,
            rating=4.8,
            is_accepting=True,
        )
    )
    db.add(
        CounselorProfile(
            id="doctor-ananya",
            user_id="user-demo-doctor-1",
            organization_id=demo_org.id,
            full_name="Dr. Payal Patil, MBBS, MD",
            title="Application Team Doctor & Preventive Wellness Specialist",
            role_category="doctor",
            photo_url="/assets/team/doctor_ananya.png",
            experience_years=9,
            qualifications="MBBS, MD Student & Behavioral Health",
            hospital_or_clinic="MindSpace Application Care Team & Campus Health Desk",
            phone_number="+91-9820077889",
            email="doctor@mindspace.demo",
            is_platform_team=True,
            availability_status="available",
            bio="Application Team medical specialist advising students on sleep physiology, stress-related fatigue, wellness balance, and urgent 5-minute triage.",
            specializations_json=["Urgent Wellness Triage", "Sleep & Fatigue", "Burnout Recovery", "Medical Referral"],
            languages_json=["English", "Hindi", "Marathi"],
            appointment_types_json=["video", "chat", "in_person"],
            availability_slots_json=slots_1,
            rating=4.9,
            is_accepting=True,
        )
    )
    db.add(
        CounselorProfile(
            id="mentor-vidhi",
            user_id="user-demo-mentor-1",
            organization_id=demo_org.id,
            full_name="Prof. Vidhi Patil — Professor & Mentor",
            title="Application Team Professor & Student Desk Mentor",
            role_category="desk_mentor",
            photo_url="/assets/team/mentor_desk.png",
            experience_years=5,
            qualifications="M.Tech CSE, Certified MindSpace Faculty & Peer Mentor",
            hospital_or_clinic="MindSpace Application Care Team & Student Desk Hub",
            phone_number="+91-9820099001",
            email="mentor@mindspace.demo",
            is_platform_team=True,
            availability_status="available",
            bio="Guides first-to-final year students with semester workload pacing, lab viva nerves, and connecting smoothly to campus counselors.",
            specializations_json=["Peer Mentoring", "Lab & Exam Calm", "Time Management", "Hostel Adjustment"],
            languages_json=["English", "Hindi", "Marathi"],
            appointment_types_json=["chat", "video", "in_person"],
            availability_slots_json=slots_2,
            rating=4.9,
            is_accepting=True,
        )
    )

    from app.models.institutional import CampusSurvey, GroupChatMessage, StudentAssignment

    db.add(
        StudentAssignment(
            id="assign-demo-student-1",
            organization_id=demo_org.id,
            department="Computer Engineering",
            student_user_id="user-demo-student",
            professor_user_id="user-demo-professor",
            counselor_user_id="user-demo-counselor-1",
            doctor_user_id="user-demo-doctor-1",
            issue_status="steady",
            next_step_note="Encourage regular 4-4-4-4 breathing breaks and check in mid-week ahead of lab submissions.",
        )
    )
    db.add(
        CampusSurvey(
            id="survey-demo-midsem",
            organization_id=demo_org.id,
            created_by_user_id="user-demo-hod",
            title="Mid-Semester Workload & Support Feedback Survey",
            description="Short campus check-in by Horizon Institute to understand lab/exam schedules and arrange supportive Q&A sessions.",
            questions_json=[
                {"id": "q1", "prompt": "How manageable does your current weekly assignment schedule feel?"},
                {"id": "q2", "prompt": "Would a peer/counselor Q&A workshop before mid-sems help you?"},
            ],
            is_active=True,
        )
    )
    db.add(
        GroupChatMessage(
            organization_id=demo_org.id,
            sender_user_id="user-demo-professor",
            sender_name="Prof. Rajesh Kulkarni",
            sender_role="professor",
            content="Welcome to our Horizon Computer Engineering Wellbeing Group! Feel free to reach out here or message any mentor, counselor, or doctor 1-on-1 anytime.",
        )
    )

    # Synthetic daily check-ins for demo individual & student so trend charts have helpful baseline
    today = date.today()
    for uid in ("user-demo-individual", "user-demo-student"):
        for idx, offset in enumerate(range(6, -1, -1)):
            d = today - timedelta(days=offset)
            db.add(
                DailyCheckin(
                    user_id=uid,
                    mood_score=3 + (idx % 2),
                    energy_score=3 + ((idx + 1) % 3 == 0),
                    sleep_hours=6.5 + (idx % 3) * 0.5,
                    study_balance_score=3 + (idx % 2),
                    checkin_date=d,
                )
            )

    # Synthetic MINDMATES posts
    p1 = CommunityPost(
        id="post-demo-1",
        author_user_id="user-demo-student",
        organization_id=demo_org.id,
        pseudonym="QuietBanyan_08",
        category="Exam & Study Balance",
        title="How I stopped feeling guilty during 30-minute study breaks",
        content="During mid-semester submissions I used to sit at my desk for 6 hours straight without retaining anything. Switching to 25-minute focused blocks plus walking outside for 5 minutes actually helped me finish faster. Sharing in case anyone else feels stuck today.",
        upvotes=14,
    )
    p2 = CommunityPost(
        id="post-demo-2",
        author_user_id="user-demo-individual",
        organization_id=None,
        pseudonym="CalmRiver_21",
        category="Sleep & Routine",
        title="Late-night overthinking before lab vivas",
        content="Has anyone tried writing down tomorrow's checklist before sleeping? Doing a 3-minute brain dump + the 4-4-4-4 breathing guide in the Resource Hub made falling asleep much easier last night.",
        upvotes=9,
    )
    db.add(p1)
    db.add(p2)
    db.flush()

    db.add(
        CommunityComment(
            post_id=p1.id,
            author_user_id="user-demo-individual",
            pseudonym="CalmRiver_21",
            content="Thank you for sharing this! Guilt-free breaks genuinely help retention. Wishing you a calm week ahead.",
        )
    )

    # Synthetic Institutional Semester Benchmark Curves (matching Avishkar 2025 Poster survey findings, explicitly marked synthetic)
    semester_benchmarks = [
        ("Start of Semester", "start", 120, {"mild_pct": 60, "moderate_pct": 25, "elevated_pct": 15, "participation_rate": 74}),
        ("Mid-Semester", "mid", 128, {"mild_pct": 30, "moderate_pct": 45, "elevated_pct": 25, "participation_rate": 81}),
        ("End of Semester", "end", 134, {"mild_pct": 15, "moderate_pct": 50, "elevated_pct": 35, "participation_rate": 86}),
    ]
    for label, phase, cohort, metrics in semester_benchmarks:
        db.add(
            AggregatedAnalytics(
                organization_id=demo_org.id,
                period_label=label,
                semester_phase=phase,
                metric_name="semester_wellbeing_distribution",
                cohort_size=cohort,
                suppressed_for_privacy=False,
                metrics_json=metrics,
                is_synthetic_demo=True,
            )
        )

    # Awareness announcement & notification
    db.add(
        AnnouncementEvent(
            organization_id=demo_org.id,
            author_user_id="user-demo-professor",
            title="Mindful Study Strategies & Exam Calm Workshop",
            description="Open Q&A session and guided breathing workshop ahead of mid-semester reviews. Confidential, informal, and open to all departments.",
            event_type="workshop",
            event_date=now + timedelta(days=4),
            location_or_link="Seminar Hall B / Online Stream",
        )
    )
    db.add(
        Notification(
            user_id="user-demo-student",
            title="Welcome to MindSpace",
            message="Take your time with Session 1 of the MindSpace Wellbeing Check-in whenever you feel ready, or explore CALMI and the Resource Hub.",
            category="wellbeing",
            action_url="/assessments",
        )
    )

    db.commit()
