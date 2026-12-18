"""Comprehensive unit and integration test suite for MINDSPACE."""

from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Use isolated test SQLite database before importing app
TEST_DB_PATH = BACKEND_DIR / "test_mindspace_suite.db"
if TEST_DB_PATH.exists():
    TEST_DB_PATH.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["ENVIRONMENT"] = "development"
os.environ["RATE_LIMIT_PER_MINUTE"] = "2000"
# Isolate test suite from live .env SMTP/OAuth secrets so tests never spam real Gmail or depend on local keys
os.environ["SMTP_PASSWORD"] = ""
os.environ["MAIL_WEBHOOK_URL"] = ""
os.environ["MAIL_WEBHOOK_SECRET"] = ""
os.environ["BREVO_API_KEY"] = ""
os.environ["RESEND_API_KEY"] = ""
os.environ["GOOGLE_CLIENT_ID"] = ""
os.environ["GOOGLE_CLIENT_SECRET"] = ""
os.environ["MICROSOFT_CLIENT_ID"] = ""
os.environ["MICROSOFT_CLIENT_SECRET"] = ""
os.environ["GITHUB_CLIENT_ID"] = ""
os.environ["GITHUB_CLIENT_SECRET"] = ""
os.environ["LLM_API_KEY"] = ""
os.environ["LLM_PROVIDER"] = "rule_based"

from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models.system import EmailOutbox  # noqa: E402
from app.services.seed import seed_database  # noqa: E402


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()

    with TestClient(app) as c:
        yield c

    engine.dispose()
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()


def _extract_token_from_outbox(email: str, marker: str) -> str:
    db = SessionLocal()
    try:
        row = (
            db.query(EmailOutbox)
            .filter(EmailOutbox.recipient_email == email.lower())
            .order_by(EmailOutbox.created_at.desc())
            .first()
        )
        assert row is not None
        for line in row.body_text.splitlines():
            if line.startswith(marker):
                return line.split(marker, 1)[1].strip()
        raise AssertionError(f"Marker '{marker}' not found in outbox email.")
    finally:
        db.close()


def test_health_and_honest_oauth_status(client: TestClient):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["calmi_backend"]["provider"] == "rule_based_nlp"

    # Unconfigured OAuth must return 503 with redirect URI rather than faking login
    for provider in ("google", "microsoft", "github"):
        oauth_res = client.get(f"/api/v1/auth/oauth/{provider}/start")
        assert oauth_res.status_code == 503
        detail = oauth_res.json()["detail"]
        assert detail["error"] == "provider_not_configured"
        assert "callback" in detail["required_redirect_uri"]


def test_individual_auth_verification_and_single_use_password_reset(client: TestClient):
    reg_payload = {
        "full_name": "Test Individual User",
        "username": "ind_tester_01",
        "email": "ind_tester@example.com",
        "password": "StrongPassword!123",
        "confirm_password": "StrongPassword!123",
        "age": 21,
        "age_confirmed_18_plus": True,
        "preferred_language": "en",
        "country": "India",
        "accept_privacy": True,
        "accept_terms": True,
    }
    res = client.post("/api/v1/auth/register/individual", json=reg_payload)
    assert res.status_code == 201
    session = res.json()
    assert session["user"]["role"] == "individual"
    token = session["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Email verification from local outbox
    verify_tok = _extract_token_from_outbox("ind_tester@example.com", "Verification token: ")
    v_res = client.post("/api/v1/auth/verify-email", json={"token": verify_tok})
    assert v_res.status_code == 200
    assert v_res.json()["verified"] is True

    # RBAC check: Individual cannot access organization admin endpoints
    assert client.get("/api/v1/organizations/members", headers=headers).status_code == 403
    assert client.get("/api/v1/analytics/organization", headers=headers).status_code == 403

    # Forgot & Reset password (single-use check)
    fp = client.post("/api/v1/auth/forgot-password", json={"email": "ind_tester@example.com"})
    assert fp.status_code == 200
    reset_tok = _extract_token_from_outbox("ind_tester@example.com", "Recovery token: ")
    rp = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": reset_tok,
            "new_password": "NewStrongPassword!456",
            "confirm_password": "NewStrongPassword!456",
        },
    )
    assert rp.status_code == 200

    # Reusing same token must fail
    rp_reuse = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": reset_tok,
            "new_password": "AnotherPassword!789",
            "confirm_password": "AnotherPassword!789",
        },
    )
    assert rp_reuse.status_code == 400

    # Login with new password works
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "ind_tester@example.com", "password": "NewStrongPassword!456"},
    )
    assert login_res.status_code == 200


def test_organization_registration_invitation_privacy_and_suppression(client: TestClient):
    org_otp_send = client.post(
        "/api/v1/auth/register/org/send-otp",
        json={"institution_email": "dean@sunrise.edu", "organization_name": "Sunrise College of Engineering"},
    )
    assert org_otp_send.status_code == 200
    org_otp_code = _extract_token_from_outbox("dean@sunrise.edu", "Organization OTP: ")
    org_otp_ver = client.post(
        "/api/v1/auth/register/org/verify-otp",
        json={"institution_email": "dean@sunrise.edu", "otp_code": org_otp_code},
    )
    assert org_otp_ver.status_code == 200
    org_v_tok = org_otp_ver.json()["org_otp_verified_token"]

    org_payload = {
        "organization_name": "Sunrise College of Engineering",
        "org_type": "College",
        "institution_email": "dean@sunrise.edu",
        "contact_person": "Dr. Kavita Rao",
        "designation": "Dean Wellbeing",
        "official_contact_number": "+91-9811112222",
        "address": "Campus Road, Bengaluru",
        "country": "India",
        "state": "Karnataka",
        "city": "Bengaluru",
        "logo_url": "/mindspace-poster-logo.png",
        "sender_email": "wellbeing@sunrise.edu",
        "org_otp_verified_token": org_v_tok,
        "password": "OrgAdminPassword!123",
        "confirm_password": "OrgAdminPassword!123",
        "accept_privacy": True,
        "accept_terms": True,
    }
    org_res = client.post("/api/v1/auth/register/organization", json=org_payload)
    assert org_res.status_code == 201
    admin_session = org_res.json()
    assert admin_session["user"]["role"] == "org_admin"
    assert admin_session["user"]["email_verified"] is True
    admin_headers = {"Authorization": f"Bearer {admin_session['access_token']}"}
    org_code = _extract_token_from_outbox("dean@sunrise.edu", "Unique Organization Code: ")
    assert org_code.startswith("MS-")

    # Listed in public org directory
    orgs_pub = client.get("/api/v1/organizations/public").json()
    assert any(o["name"] == "Sunrise College of Engineering" for o in orgs_pub)

    # Professor registration rejects missing photo / missing mentoring class, succeeds with required fields + org code
    bad_prof = client.post(
        "/api/v1/auth/register/org-member",
        json={
            "full_name": "Prof No Photo",
            "username": "prof_nophoto",
            "email": "profnp@sunrise.edu",
            "password": "ProfPassword!123",
            "confirm_password": "ProfPassword!123",
            "role": "professor",
            "organization_code": org_code,
            "department": "CSE",
            "preferred_language": "en",
            "country": "India",
            "age": 35,
            "accept_privacy": True,
            "accept_terms": True,
        },
    )
    assert bad_prof.status_code == 422

    good_prof = client.post(
        "/api/v1/auth/register/org-member",
        json={
            "full_name": "Prof Arvind Joshi",
            "username": "prof_arvind",
            "email": "arvind@sunrise.edu",
            "password": "ProfPassword!123",
            "confirm_password": "ProfPassword!123",
            "role": "professor",
            "organization_code": org_code,
            "department": "CSE",
            "mentoring_class": "TE-CSE-A",
            "org_subrole": "mentor",
            "profile_photo_url": "/assets/team/mentor_desk.png",
            "preferred_language": "en",
            "country": "India",
            "age": 36,
            "accept_privacy": True,
            "accept_terms": True,
        },
    )
    assert good_prof.status_code == 201

    # Invite a student
    inv_res = client.post(
        "/api/v1/organizations/invitations",
        headers=admin_headers,
        json={"email": "student1@sunrise.edu", "intended_role": "student", "department": "CSE"},
    )
    assert inv_res.status_code == 201
    invite_token = inv_res.json()["invitation_token"]

    # Student registers with invitation token (never able to self-select admin)
    stu_res = client.post(
        "/api/v1/auth/register/org-member",
        json={
            "full_name": "Rohan Kulkarni",
            "username": "rohan_sunrise",
            "email": "student1@sunrise.edu",
            "password": "StudentPassword!123",
            "confirm_password": "StudentPassword!123",
            "role": "student",
            "invitation_token": invite_token,
            "department": "CSE",
            "preferred_language": "en",
            "country": "India",
            "age": 20,
            "accept_privacy": True,
            "accept_terms": True,
        },
    )
    assert stu_res.status_code == 201
    stu_data = stu_res.json()
    assert stu_data["pending_approval"] is False
    stu_headers = {"Authorization": f"Bearer {stu_data['access_token']}"}

    # Student completes Session 1 including safety check-in trigger
    start_res = client.post(
        "/api/v1/assessments/start",
        headers=stu_headers,
        json={"track": "mindspace_informed", "semester_phase": "mid"},
    )
    assert start_res.status_code == 200
    assess = start_res.json()
    assess_id = assess["assessment"]["id"]
    session1_qs = [q for q in assess["questions"] if q["session_number"] == 1]
    assert len(session1_qs) == 6

    # Answer non-safety items and safety Q9 ("Yes, on a few occasions" -> immediate safety interrupt)
    for q in session1_qs:
        ans = client.post(
            f"/api/v1/assessments/{assess_id}/answer",
            headers=stu_headers,
            json={"question_id": q["id"], "choice_value": 1, "skipped": False},
        )
        assert ans.status_code == 200
        if q["is_safety_question"]:
            assert ans.json()["safety_triggered"] is True
            assert len(ans.json()["safety_response"]["crisis_support"]["helplines"]) >= 3

    comp = client.post(f"/api/v1/assessments/{assess_id}/complete-session/1", headers=stu_headers)
    assert comp.status_code == 200
    comp_data = comp.json()
    assert comp_data["is_diagnostic"] is False
    assert comp_data["support_routing"]["support_level"] == "HIGH_SAFETY_CONCERN"
    assert len(comp_data["pipeline_stages_executed"]) == 12

    # Admin analytics must suppress live distribution (cohort_size=1 < 5) and never expose individual answers
    org_analytics = client.get("/api/v1/analytics/organization", headers=admin_headers)
    assert org_analytics.status_code == 200
    oa = org_analytics.json()
    assert oa["live_wellbeing_distribution"]["suppressed"] is True
    assert "Rohan" not in str(oa)


def test_separate_original_custom_survey_and_calmi_chatbot(client: TestClient):
    login = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "student@horizon-demo.edu", "password": "MindSpaceDemo!2026"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Verify exact 5 Original Google Form questions load separately
    cs = client.get("/api/v1/assessments/custom-survey/questions", headers=headers)
    assert cs.status_code == 200
    cs_data = cs.json()
    assert len(cs_data["questions"]) == 5
    assert "juggling classes" in cs_data["questions"][0]["scenario_en"]

    ans = client.post(
        "/api/v1/assessments/custom-survey/answer",
        headers=headers,
        json={
            "cycle_id": cs_data["active_cycle_id"],
            "question_id": cs_data["questions"][0]["id"],
            "choice_value": 2,
            "skipped": False,
            "consent_accepted": True,
        },
    )
    assert ans.status_code == 200

    # History keeps custom survey separate from PHQ/GAD-informed checks
    hist = client.get("/api/v1/assessments/history/me", headers=headers)
    assert hist.status_code == 200
    assert len(hist.json()["custom_survey_history"]) >= 1

    # CALMI English (multi-option guidance & plan) + Hindi + Crisis override
    chat_en = client.post(
        "/api/v1/calmi/message",
        headers=headers,
        json={"message": "I am stressed about my upcoming exam deadlines", "language": "en"},
    )
    assert chat_en.status_code == 200
    c_en = chat_en.json()
    assert c_en["intent_label"] in {"exam_pressure", "study_stress"}
    assert len(c_en["suggested_actions"]) >= 4
    assert len(c_en["step_by_step_plan"]) >= 3

    chat_hi = client.post(
        "/api/v1/calmi/message",
        headers=headers,
        json={"message": "परीक्षा का बहुत तनाव लग रहा है", "language": "hi"},
    )
    assert chat_hi.status_code == 200
    assert len(chat_hi.json()["reply"]) > 10

    chat_safety = client.post(
        "/api/v1/calmi/message",
        headers=headers,
        json={"message": "I feel hopeless and want to hurt myself", "language": "en"},
    )
    assert chat_safety.status_code == 200
    assert chat_safety.json()["safety_alert"] is True
    assert chat_safety.json()["crisis_support"] is not None


def test_ml_benchmark_counseling_community_and_export(client: TestClient):
    login = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "individual@mindspace.demo", "password": "MindSpaceDemo!2026"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # ML benchmark & live inference
    bench = client.get("/api/v1/ml/benchmark", headers=headers)
    assert bench.status_code == 200
    bdata = bench.json()
    assert len(bdata["classification_comparison"]) == 11
    assert len(bdata["regression_comparison"]) == 3

    pred = client.post(
        "/api/v1/ml/predict/structured",
        headers=headers,
        json={"features": {"low_mood": 2, "sleep_disruption": 3, "feeling_tense": 2}},
    )
    assert pred.status_code == 200
    assert pred.json()["is_diagnostic"] is False

    # Counselor booking + double-book conflict + encrypted chat + reschedule
    counselors = client.get("/api/v1/counseling/counselors").json()
    assert len(counselors) >= 2
    slot = counselors[0]["availability_slots"][0]
    book = client.post(
        "/api/v1/counseling/appointments",
        headers=headers,
        json={
            "counselor_id": counselors[0]["id"],
            "appointment_type": "video",
            "scheduled_start": slot,
            "reason": "Exam sleep trouble",
        },
    )
    assert book.status_code == 201
    appt_id = book.json()["id"]

    conflict = client.post(
        "/api/v1/counseling/appointments",
        headers=headers,
        json={
            "counselor_id": counselors[0]["id"],
            "appointment_type": "video",
            "scheduled_start": slot,
        },
    )
    assert conflict.status_code == 409

    msg_post = client.post(
        f"/api/v1/counseling/appointments/{appt_id}/messages",
        headers=headers,
        json={"message": "Looking forward to our check-in."},
    )
    assert msg_post.status_code == 201
    assert len(client.get(f"/api/v1/counseling/appointments/{appt_id}/messages", headers=headers).json()) == 1

    # MINDMATES post, comment & export
    post_res = client.post(
        "/api/v1/community/posts",
        headers=headers,
        json={
            "category": "Study Balance",
            "title": "Evening walk before revising notes",
            "content": "A 15-minute walk without my phone completely refreshed my focus tonight.",
        },
    )
    assert post_res.status_code == 201

    export_res = client.get("/api/v1/users/me/export", headers=headers)
    assert export_res.status_code == 200
    assert "profile" in export_res.json()


def test_professor_pause_resume_moderation_logout_and_deletion(client: TestClient):
    # Professor announcement & privacy boundary
    prof_login = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "professor@horizon-demo.edu", "password": "MindSpaceDemo!2026"},
    )
    assert prof_login.status_code == 200
    prof_headers = {"Authorization": f"Bearer {prof_login.json()['access_token']}"}

    ann = client.post(
        "/api/v1/analytics/announcements",
        headers=prof_headers,
        json={
            "title": "Pre-Exam Focus & Calm Session",
            "description": "Join our open peer & counselor Q&A session this Friday.",
            "event_type": "workshop",
        },
    )
    assert ann.status_code == 201
    # Professor must not access org user management
    assert client.get("/api/v1/organizations/members", headers=prof_headers).status_code == 403

    # Counselor portal access
    c_login = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "counselor@mindspace.demo", "password": "MindSpaceDemo!2026"},
    )
    assert c_login.status_code == 200
    c_headers = {"Authorization": f"Bearer {c_login.json()['access_token']}"}
    assert client.get("/api/v1/counseling/counselor/portal", headers=c_headers).status_code == 200

    # New temporary individual: pause/resume assessment, logout token revocation, and account deletion
    reg = client.post(
        "/api/v1/auth/register/individual",
        json={
            "full_name": "Delete Me Tester",
            "username": "delete_tester_99",
            "email": "delete_tester_99@example.com",
            "password": "TempPassword!123",
            "confirm_password": "TempPassword!123",
            "age": 22,
            "age_confirmed_18_plus": True,
            "preferred_language": "hi",
            "country": "India",
            "accept_privacy": True,
            "accept_terms": True,
        },
    )
    assert reg.status_code == 201
    tok = reg.json()["access_token"]
    ref = reg.json()["refresh_token"]
    u_headers = {"Authorization": f"Bearer {tok}"}

    start = client.post("/api/v1/assessments/start", headers=u_headers, json={"track": "mindspace_informed"})
    assert start.status_code == 200
    aid = start.json()["assessment"]["id"]
    pause = client.post(f"/api/v1/assessments/{aid}/pause", headers=u_headers)
    assert pause.status_code == 200
    assert pause.json()["status"] == "paused"

    # Resume returns same assessment ID
    resumed = client.post("/api/v1/assessments/start", headers=u_headers, json={"track": "mindspace_informed"})
    assert resumed.json()["assessment"]["id"] == aid

    # Logout revokes refresh token
    out = client.post("/api/v1/auth/logout", headers=u_headers, json={"refresh_token": ref})
    assert out.status_code == 200
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": ref}).status_code == 401

    # Account deletion removes personal profile
    del_res = client.delete("/api/v1/users/me", headers=u_headers)
    assert del_res.status_code == 200
    assert del_res.json()["deleted"] is True

    # Public contact form works
    contact = client.post(
        "/api/v1/contact",
        json={
            "name": "Campus Coordinator",
            "email": "coord@example.edu",
            "topic": "Campus Onboarding",
            "message": "Interested in setting up MindSpace for our college.",
        },
    )
    assert contact.status_code == 201


def test_remedies_meet_link_breaks_urgent_cascade_leaves_and_hierarchy_workflow(client: TestClient):
    stu_login = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "student@horizon-demo.edu", "password": "MindSpaceDemo!2026"},
    ).json()
    stu_h = {"Authorization": f"Bearer {stu_login['access_token']}"}

    # 1. Visual/Audio remedy reflection (2 questions + calmness scroller %) & Care Support Directory
    res_list = client.get("/api/v1/resources").json()
    remedy = res_list[0]
    inter = client.post(
        f"/api/v1/resources/{remedy['id']}/interact",
        headers=stu_h,
        json={
            "interaction_type": "completed",
            "duration_seconds": 180,
            "mood_feeling_after": "Much calmer & lighter",
            "energy_or_relief_level": "4 - Calm & Refreshed",
            "calmness_percentage": 88,
        },
    )
    assert inter.status_code == 201
    prog = client.get("/api/v1/resources/progress/me", headers=stu_h).json()
    assert len(prog["recent_logs"]) >= 1 and prog["recent_logs"][0]["calmness_percentage"] == 88

    support_dir = client.get("/api/v1/resources/support-directory", headers=stu_h).json()
    assert len(support_dir) >= 2 and all("phone_number" in d for d in support_dir)

    # 2. Student books platform/demo counselor & Counselor shares Google Meet link
    counselors = client.get("/api/v1/counseling/counselors", headers=stu_h).json()
    c_meera = next((c for c in counselors if c.get("email") == "counselor@mindspace.demo"), counselors[0])
    slot = c_meera["availability_slots"][-1]
    book = client.post(
        "/api/v1/counseling/appointments",
        headers=stu_h,
        json={"counselor_id": c_meera["id"], "appointment_type": "video", "scheduled_start": slot, "reason": "Focus strategy"},
    )
    assert book.status_code == 201
    appt_id = book.json()["id"]

    c_login = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "counselor@mindspace.demo", "password": "MindSpaceDemo!2026"},
    ).json()
    c_h = {"Authorization": f"Bearer {c_login['access_token']}"}
    share = client.post(
        f"/api/v1/counseling/appointments/{appt_id}/share-meet-link",
        headers=c_h,
        json={"google_meet_link": "https://meet.google.com/mind-demo-room", "message": "Please join here"},
    )
    assert share.status_code == 200
    stu_appts = client.get("/api/v1/counseling/appointments", headers=stu_h).json()
    assert any(a["id"] == appt_id and a["external_meet_link"] == "https://meet.google.com/mind-demo-room" for a in stu_appts)

    # 3. Availability break toggles & Urgent 5-Minute Cascade + Doctor attend
    brk = client.patch("/api/v1/organizations/availability", headers=c_h, json={"availability_status": "lunch_break"})
    assert brk.status_code == 200 and brk.json()["availability_status"] == "lunch_break"
    urg = client.post(
        "/api/v1/counseling/urgent-request",
        headers=stu_h,
        json={"requested_role": "doctor", "preferred_counselor_id": c_meera["id"], "note": "Need urgent help"},
    )
    assert urg.status_code == 201
    urg_data = urg.json()
    assert urg_data["response_sla_minutes"] == 5
    assert urg_data["assigned_specialist"] is not None

    # Restore counselor availability and test direct attend within 5-minute SLA
    client.patch("/api/v1/organizations/availability", headers=c_h, json={"availability_status": "available"})
    urg_direct = client.post(
        "/api/v1/counseling/urgent-request",
        headers=stu_h,
        json={"requested_role": "counselor", "preferred_counselor_id": c_meera["id"], "note": "Direct urgent follow-up"},
    )
    assert urg_direct.status_code == 201
    att = client.patch(f"/api/v1/counseling/urgent-requests/{urg_direct.json()['id']}/attend", headers=c_h)
    assert att.status_code == 200 and att.json()["status"] == "accepted"

    # 4. Org Admin adds Campus Doctor (mandatory photo), Staff Leave -> Admin Approval
    org_admin_tok = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "admin@horizon-demo.edu", "password": "MindSpaceDemo!2026"},
    ).json()["access_token"]
    oa_h = {"Authorization": f"Bearer {org_admin_tok}"}
    doc_add = client.post(
        "/api/v1/organizations/staff",
        headers=oa_h,
        json={
            "full_name": "Dr. Payal Campus Test",
            "username": "Dr Payal Campus",
            "email": "payal.campus@horizon-demo.edu",
            "password": "DoctorPassword!123",
            "role": "doctor",
            "photo_url": "/assets/team/doctor_ananya.png",
            "phone_number": "",
            "department": "Computer Engineering",
            "experience_years": 10,
            "qualifications": "M.D. Student Wellness",
        },
    )
    assert doc_add.status_code == 201

    prof_tok = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "professor@horizon-demo.edu", "password": "MindSpaceDemo!2026"},
    ).json()["access_token"]
    prof_h = {"Authorization": f"Bearer {prof_tok}"}

    lv = client.post(
        "/api/v1/organizations/leaves",
        headers=prof_h,
        json={
            "leave_type": "personal_leave",
            "start_date": "2026-06-10",
            "end_date": "2026-06-11",
            "reason": "Family function",
        },
    )
    assert lv.status_code == 201
    assert lv.json()["target_authority"] == "org_admin"
    lv_id = lv.json()["id"]

    # HOD cannot decide campus leaves (must route to org_admin only)
    hod_tok = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "hod@horizon-demo.edu", "password": "MindSpaceDemo!2026"},
    ).json()["access_token"]
    hod_h = {"Authorization": f"Bearer {hod_tok}"}
    assert client.get("/api/v1/organizations/leaves", headers=hod_h).status_code == 403

    lv_dec = client.patch(f"/api/v1/organizations/leaves/{lv_id}", headers=oa_h, json={"status": "approved"})
    assert lv_dec.status_code == 200 and lv_dec.json()["status"] == "approved"

    # 5. Multi-Tier Hierarchy Supervision: Professor -> Counselor/Doctor Resolve -> HOD -> Principal -> Org Admin
    sup_prof = client.get("/api/v1/institutional/supervision?range=1y", headers=prof_h)
    assert sup_prof.status_code == 200
    assert len(sup_prof.json()["assigned_students"]) >= 1
    target_stu_id = sup_prof.json()["assigned_students"][0]["student_user_id"]

    esc = client.post(
        f"/api/v1/institutional/supervision/{target_stu_id}/escalate",
        headers=prof_h,
        json={"note": "Schedule supportive check-in before exams"},
    )
    assert esc.status_code == 200 and esc.json()["issue_status"] == "assigned_to_counselor"

    prin_tok = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "principal@horizon-demo.edu", "password": "MindSpaceDemo!2026"},
    ).json()["access_token"]
    prin_h = {"Authorization": f"Bearer {prin_tok}"}

    res_stu = client.post(
        f"/api/v1/institutional/supervision/{target_stu_id}/resolve",
        headers=prof_h,
        json={"resolution_summary": "Student met mentor and created a balanced revision timetable."},
    )
    assert res_stu.status_code == 200

    hod_rep = client.post(
        "/api/v1/institutional/hierarchy/reports",
        headers=hod_h,
        json={
            "target_tier": "principal",
            "report_type": "department_analytics",
            "title": "Computer Dept Mid-Term Cohort Health",
            "summary_text": "82% cohort healthy; counseling workshop requested.",
            "metrics_json": {"wellbeing_pct": 82},
        },
    )
    assert hod_rep.status_code == 201
    rep_id = hod_rep.json()["id"]

    fwd = client.patch(
        f"/api/v1/institutional/hierarchy/reports/{rep_id}/decide",
        headers=prin_h,
        json={"action": "forward_to_admin"},
    )
    assert fwd.status_code == 200 and fwd.json()["target_tier"] == "org_admin"

    # 6. Campus Survey & Common Group + Direct 1-on-1 Chat
    surv = client.post(
        "/api/v1/institutional/surveys",
        headers=oa_h,
        json={"title": "Campus Wellness Pulse", "description": "Weekly pulse", "questions": ["How manageable is your workload?"]},
    )
    assert surv.status_code == 201
    surv_sub = client.post(
        f"/api/v1/institutional/surveys/{surv.json()['id']}/submit",
        headers=stu_h,
        json={"answers": {"How manageable is your workload?": "Very manageable"}},
    )
    assert surv_sub.status_code == 201

    grp = client.post(
        "/api/v1/institutional/chat/group",
        headers=stu_h,
        json={"message": "Hello mentors and peers! Glad to connect."},
    )
    assert grp.status_code == 201
    contacts = client.get("/api/v1/institutional/chat/contacts", headers=stu_h).json()
    assert len(contacts) >= 1
    dm = client.post(
        f"/api/v1/institutional/chat/direct/{contacts[0]['user_id']}",
        headers=stu_h,
        json={"message": "Hi, can we discuss my weekly goals?"},
    )
    assert dm.status_code == 201


def test_otp_college_code_registration_app_team_dual_logins_and_leave_lifecycle(client: TestClient):
    # 1. Verify OTP step requires valid College Code before sending OTP
    bad_otp = client.post(
        "/api/v1/auth/register/send-otp",
        json={
            "email": "otp_student@horizon-demo.edu",
            "belongs_to_org": True,
            "organization_code": "WRONG999",
            "role": "student",
        },
    )
    assert bad_otp.status_code in (403, 404)

    ok_otp = client.post(
        "/api/v1/auth/register/send-otp",
        json={
            "email": "otp_student@horizon-demo.edu",
            "belongs_to_org": True,
            "organization_code": "HORIZON2026",
            "role": "student",
        },
    )
    assert ok_otp.status_code == 200
    otp_code = _extract_token_from_outbox("otp_student@horizon-demo.edu", "Registration OTP: ")

    v_res = client.post(
        "/api/v1/auth/register/verify-otp",
        json={
            "email": "otp_student@horizon-demo.edu",
            "otp_code": otp_code,
            "organization_code": "HORIZON2026",
        },
    )
    assert v_res.status_code == 200
    v_token = v_res.json()["otp_verified_token"]

    comp = client.post(
        "/api/v1/auth/register/complete",
        json={
            "otp_verified_token": v_token,
            "full_name": "Neha Patil",
            "email": "otp_student@horizon-demo.edu",
            "age": 20,
            "belongs_to_org": True,
            "organization_code": "HORIZON2026",
            "role": "student",
            "department": "Computer Engineering",
            "accept_privacy": True,
            "accept_terms": True,
        },
    )
    assert comp.status_code == 201
    cdata = comp.json()
    app_id = cdata["application_id"]
    assert app_id.startswith("MindSpace_HORIZON")

    emailed_pw = _extract_token_from_outbox("otp_student@horizon-demo.edu", "Default Password: ")
    assert len(emailed_pw) >= 8

    # Login with generated MindSpace Application ID + emailed default password & change password
    login_id = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": app_id, "password": emailed_pw},
    )
    assert login_id.status_code == 200
    stu_h = {"Authorization": f"Bearer {login_id.json()['access_token']}"}
    cpw = client.post(
        "/api/v1/users/me/change-password",
        headers=stu_h,
        json={
            "current_password": emailed_pw,
            "new_password": "StudentUpdated!2026",
            "confirm_password": "StudentUpdated!2026",
        },
    )
    assert cpw.status_code == 200

    # 2. Verify Application Team separate logins & dual logins (Kavita Doctor + Prof, Mokshada Counselor + Prof)
    yuvraj_tok = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "MindSpace_APP_OWNER_YUVRAJ_001", "password": "MindSpace@Yuvraj26!"},
    ).json()["access_token"]
    yuvraj_h = {"Authorization": f"Bearer {yuvraj_tok}"}

    kavita_doc = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "kavita.doctor@mindspace.platform", "password": "MindSpace@KavitaDoc26!"},
    )
    assert kavita_doc.status_code == 200 and kavita_doc.json()["user"]["role"] == "doctor"

    kavita_prof = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "kavita.prof@mindspace.platform", "password": "MindSpace@KavitaProf26!"},
    )
    assert kavita_prof.status_code == 200 and kavita_prof.json()["user"]["role"] == "professor"
    kp_h = {"Authorization": f"Bearer {kavita_prof.json()['access_token']}"}
    assert client.get("/api/v1/institutional/supervision?range=2w", headers=kp_h).status_code == 200

    mokshada_c = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "mokshada.counselor@mindspace.platform", "password": "MindSpace@MokshadaC26!"},
    )
    assert mokshada_c.status_code == 200 and mokshada_c.json()["user"]["role"] == "counselor"

    mokshada_p = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "mokshada.prof@mindspace.platform", "password": "MindSpace@MokshadaProf26!"},
    )
    assert mokshada_p.status_code == 200 and mokshada_p.json()["user"]["role"] == "professor"

    # 3. App Team leave -> reported to Yuvraj Patil -> Approved -> Set status On Leave -> Logout -> Resume Present
    app_lv = client.post(
        "/api/v1/organizations/leaves",
        headers=kp_h,
        json={
            "leave_type": "Casual Leave",
            "start_date": "2026-07-01",
            "end_date": "2026-07-02",
            "reason": "Attending wellness symposium",
        },
    )
    assert app_lv.status_code == 201
    assert app_lv.json()["target_authority"] == "app_admin"
    app_lv_id = app_lv.json()["id"]

    app_dec = client.patch(
        f"/api/v1/organizations/leaves/{app_lv_id}",
        headers=yuvraj_h,
        json={"status": "approved"},
    )
    assert app_dec.status_code == 200 and app_dec.json()["days_count"] == 2

    # Employee sets status to On Leave before logout, then resumes Present
    on_lv = client.patch(
        "/api/v1/organizations/availability",
        headers=kp_h,
        json={"availability_status": "on_leave"},
    )
    assert on_lv.status_code == 200 and on_lv.json()["availability_status"] == "on_leave"
    resumed_st = client.patch(
        "/api/v1/organizations/availability",
        headers=kp_h,
        json={"availability_status": "available"},
    )
    assert resumed_st.status_code == 200 and resumed_st.json()["availability_status"] == "available"


def test_app_admin_operations_duty_roster_resource_visuals_and_emergency_leave(client: TestClient):
    # 1. Verify Resource Hub returns image_url, visual_steps, and related_ids
    res_list = client.get("/api/v1/resources")
    assert res_list.status_code == 200
    resources = res_list.json()
    assert len(resources) >= 6
    for item in resources:
        assert item["image_url"].startswith("/assets/resources/")
        assert isinstance(item["visual_steps"], list) and len(item["visual_steps"]) >= 3
        assert isinstance(item["related_ids"], list) and len(item["related_ids"]) >= 1

    # 2. Both Administration Owners access /app-admin/overview with 7 executive graphs
    yuvraj = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "MindSpace_APP_OWNER_YUVRAJ_001", "password": "MindSpace@Yuvraj26!"},
    ).json()
    vidhi = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "vidhi.owner@mindspace.platform", "password": "MindSpace@Vidhi26!"},
    ).json()
    yuvraj_h = {"Authorization": f"Bearer {yuvraj['access_token']}"}
    vidhi_h = {"Authorization": f"Bearer {vidhi['access_token']}"}

    ov_y = client.get("/api/v1/organizations/app-admin/overview", headers=yuvraj_h)
    ov_v = client.get("/api/v1/organizations/app-admin/overview", headers=vidhi_h)
    assert ov_y.status_code == 200 and ov_v.status_code == 200
    ov = ov_y.json()
    assert len(ov["charts"]) == 7
    for chart_key in (
        "revenue_profit_trend",
        "efficiency_metrics",
        "members_by_org",
        "payment_status_pie",
        "feature_adoption",
        "team_status_pie",
        "org_coverage_bar",
    ):
        assert chart_key in ov["charts"]
    assert ov["kpis"]["total_organizations"] >= 1

    target_org_id = ov["organizations"][0]["id"]
    # Update payment status, plan & enabled modules
    patch_org = client.patch(
        f"/api/v1/organizations/app-admin/organizations/{target_org_id}",
        headers=vidhi_h,
        json={"payment_status": "paid", "is_live": True, "enabled_modules": ["calmi", "assessments", "counseling", "resource_hub"]},
    )
    assert patch_org.status_code == 200
    assert "resource_hub" in patch_org.json()["enabled_modules"]

    # 3. Assign Prof. Mokshada (Counselor) temp duty -> triggers Emergency Leave -> auto-transfers to Present peer
    mok_c = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "mokshada.counselor@mindspace.platform", "password": "MindSpace@MokshadaC26!"},
    ).json()
    mok_h = {"Authorization": f"Bearer {mok_c['access_token']}"}

    duty_res = client.post(
        "/api/v1/organizations/duty-assignments",
        headers=mok_h,
        json={"organization_id": target_org_id, "reason": "Coverage check"},
    )
    assert duty_res.status_code == 201

    emerg_lv = client.post(
        "/api/v1/organizations/leaves",
        headers=mok_h,
        json={
            "leave_type": "Emergency Leave",
            "start_date": "2026-08-10",
            "end_date": "2026-08-11",
            "reason": "Sudden family emergency requiring urgent duty transfer",
            "is_emergency": True,
        },
    )
    assert emerg_lv.status_code == 201
    edata = emerg_lv.json()
    assert edata["is_emergency"] is True
    assert edata["reassigned_duties_count"] >= 1
    assert edata["reassigned_to_name"] is not None

    # Restore Mokshada availability so later tests see clean state
    client.patch("/api/v1/organizations/availability", headers=mok_h, json={"availability_status": "available"})


def test_role_specific_codes_and_hierarchical_member_creation(client: TestClient):
    # 1. Register new college via OTP and collect ALL role-specific codes
    s_otp = client.post(
        "/api/v1/auth/register/org/send-otp",
        json={"institution_email": "admin@lotus.edu", "organization_name": "Lotus Institute"},
    )
    assert s_otp.status_code == 200
    otp_num = _extract_token_from_outbox("admin@lotus.edu", "Organization OTP: ")
    v_otp = client.post(
        "/api/v1/auth/register/org/verify-otp",
        json={"institution_email": "admin@lotus.edu", "otp_code": otp_num},
    )
    org_token = v_otp.json()["org_otp_verified_token"]

    org_res = client.post(
        "/api/v1/auth/register/organization",
        json={
            "organization_name": "Lotus Institute",
            "org_type": "College",
            "institution_email": "admin@lotus.edu",
            "contact_person": "Dr. Meena Rao",
            "designation": "Admin",
            "official_contact_number": "+91-9811122334",
            "address": "Lotus Campus Road",
            "country": "India",
            "state": "Maharashtra",
            "city": "Pune",
            "logo_url": "/mindspace-poster-logo.png",
            "org_otp_verified_token": org_token,
            "password": "LotusAdmin!2026",
            "confirm_password": "LotusAdmin!2026",
            "accept_privacy": True,
            "accept_terms": True,
        },
    )
    assert org_res.status_code == 201
    admin_data = org_res.json()
    role_codes = admin_data["user"]["organization_role_codes"]
    assert set(["student", "professor", "mentor", "counselor", "doctor", "hod", "principal", "org_admin"]).issubset(role_codes.keys())
    admin_h = {"Authorization": f"Bearer {admin_data['access_token']}"}

    # 2. Mismatched role code is rejected; matching Doctor role code succeeds for self-signup
    mismatch = client.post(
        "/api/v1/auth/register/send-otp",
        json={"email": "dr_wrong@lotus.edu", "belongs_to_org": True, "organization_code": role_codes["student"], "role": "doctor"},
    )
    assert mismatch.status_code == 403

    good_doc_otp = client.post(
        "/api/v1/auth/register/send-otp",
        json={"email": "dr_lotus@lotus.edu", "belongs_to_org": True, "organization_code": role_codes["doctor"], "role": "doctor"},
    )
    assert good_doc_otp.status_code == 200

    # 3. Hierarchy creation cascade: Admin -> Principal -> HOD -> Professor -> Student
    prin_res = client.post(
        "/api/v1/organizations/staff",
        headers=admin_h,
        json={
            "full_name": "Principal Rajesh Kulkarni",
            "email": "principal@lotus.edu",
            "role": "principal",
            "photo_url": "/assets/team/mentor_desk.png",
            "department": "Administration",
        },
    )
    assert prin_res.status_code == 201
    prin_tok = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": prin_res.json()["application_id"], "password": prin_res.json()["default_password"]},
    ).json()["access_token"]
    prin_h = {"Authorization": f"Bearer {prin_tok}"}

    # Principal cannot create org_admin, CAN create HOD
    assert client.post(
        "/api/v1/organizations/staff",
        headers=prin_h,
        json={"full_name": "Rogue Admin", "email": "rogue@lotus.edu", "role": "org_admin", "department": "CSE"},
    ).status_code == 403

    hod_res = client.post(
        "/api/v1/organizations/staff",
        headers=prin_h,
        json={
            "full_name": "HOD Prof. Sunita Verma",
            "email": "hod_cse@lotus.edu",
            "role": "hod",
            "photo_url": "/assets/team/counselor_meera.png",
            "department": "CSE",
        },
    )
    assert hod_res.status_code == 201
    hod_tok = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": hod_res.json()["application_id"], "password": hod_res.json()["default_password"]},
    ).json()["access_token"]
    hod_h = {"Authorization": f"Bearer {hod_tok}"}

    # HOD creates Professor AND Campus Doctor
    prof_res = client.post(
        "/api/v1/organizations/staff",
        headers=hod_h,
        json={
            "full_name": "Prof. Kunal Deshmukh",
            "email": "kunal.prof@lotus.edu",
            "role": "professor",
            "photo_url": "/assets/team/counselor_kabir.png",
            "department": "CSE",
            "mentoring_class": "TE-CSE-A",
        },
    )
    assert prof_res.status_code == 201
    doc_res = client.post(
        "/api/v1/organizations/staff",
        headers=hod_h,
        json={
            "full_name": "Dr. Sneha Joshi",
            "email": "sneha.doc@lotus.edu",
            "role": "doctor",
            "photo_url": "/assets/team/doctor_ananya.png",
            "department": "CSE",
        },
    )
    assert doc_res.status_code == 201

    prof_tok = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": prof_res.json()["application_id"], "password": prof_res.json()["default_password"]},
    ).json()["access_token"]
    prof_h = {"Authorization": f"Bearer {prof_tok}"}

    # Professor creates Student (photo not required!)
    stu_res = client.post(
        "/api/v1/organizations/staff",
        headers=prof_h,
        json={
            "full_name": "Ananya Pawar",
            "email": "ananya.stu@lotus.edu",
            "role": "student",
            "department": "CSE",
            "mentoring_class": "TE-CSE-A",
        },
    )
    assert stu_res.status_code == 201
    assert stu_res.json()["application_id"].startswith("MindSpace_LOTUS")

    # Organization Admin sees members and can update approval status
    members = client.get("/api/v1/organizations/members", headers=admin_h).json()
    target_stu = next(m for m in members if m["email"] == "ananya.stu@lotus.edu")
    assert client.patch(
        f"/api/v1/organizations/members/{target_stu['membership_id']}",
        headers=admin_h,
        json={"status": "approved"},
    ).status_code == 200


def test_dynamic_9_charts_emoji_and_authority_suggestions(client: TestClient):
    """Verify timeframe/academic-year/study-year dynamic analytics, 9 charts, authority-only actions & student mental fitness emojis."""
    admin_tok = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "admin@horizon-demo.edu", "password": "MindSpaceDemo!2026"},
    ).json()["access_token"]
    admin_h = {"Authorization": f"Bearer {admin_tok}"}

    principal_tok = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "principal@horizon-demo.edu", "password": "MindSpaceDemo!2026"},
    ).json()["access_token"]
    principal_h = {"Authorization": f"Bearer {principal_tok}"}

    prof_tok = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "professor@horizon-demo.edu", "password": "MindSpaceDemo!2026"},
    ).json()["access_token"]
    prof_h = {"Authorization": f"Bearer {prof_tok}"}

    stu_tok = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "student@horizon-demo.edu", "password": "MindSpaceDemo!2026"},
    ).json()["access_token"]
    stu_h = {"Authorization": f"Bearer {stu_tok}"}

    # 1. Authority organization analytics varies dynamically across range, academic_year & study_year
    r_1m = client.get(
        "/api/v1/analytics/organization?range=1m&view_mode=academic_year_wise&academic_year=2025-2026&study_year=TY",
        headers=principal_h,
    )
    assert r_1m.status_code == 200
    d_1m = r_1m.json()

    r_1w = client.get(
        "/api/v1/analytics/organization?range=1w&view_mode=year_wise&academic_year=2024-2025&study_year=FY",
        headers=admin_h,
    )
    assert r_1w.status_code == 200
    d_1w = r_1w.json()

    # Curve values and KPI numbers must change when filters change
    assert d_1m["timeframe_trend"] != d_1w["timeframe_trend"]
    assert len(d_1m["charts_9"]) == 9
    assert len(d_1m["charts_9"]["study_year_comparison"]) == 4  # First Year .. Last Year
    assert d_1m["plain_summary"]["easy_read"]
    assert isinstance(d_1m["authority_improvements"], list) and len(d_1m["authority_improvements"]) >= 1

    # Professor also receives authority analytics cleanly; Student is strictly forbidden (403)
    assert client.get("/api/v1/analytics/organization?range=1m", headers=prof_h).status_code == 200
    assert client.get("/api/v1/analytics/organization?range=1m", headers=stu_h).status_code == 403

    # 2. Institutional supervision supports 1m + study_year + academic_year dynamically
    sup_1m = client.get(
        "/api/v1/institutional/supervision?range=1m&academic_year=2024-2025&study_year=SY",
        headers=principal_h,
    )
    assert sup_1m.status_code == 200
    sup_json = sup_1m.json()
    assert "overall_wellbeing_pct" in sup_json["supervision_stats"]

    # 3. Student personal analytics includes Mental Fitness Emoji Badge, progress compare & pillar radar
    p_res = client.get("/api/v1/analytics/personal?range=1m", headers=stu_h)
    assert p_res.status_code == 200
    pj = p_res.json()
    badge = pj["mental_fitness_badge"]
    assert badge["emoji"] in {"😄", "🙂", "😐", "😔", "🆘"}
    assert "score_pct" in badge and "progress_delta_pct" in badge
    assert len(pj["personal_progress_compare"]) >= 3
    assert len(pj["pillar_radar"]) >= 5


def test_app_team_owner_portal_team_crud_and_owner_governance(client: TestClient):
    """Verify Primary Administration Owner can add/edit team names, designations & change other admin owners."""
    yuvraj_tok = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "yuvraj.owner@mindspace.platform", "password": "MindSpace@Yuvraj26!"},
    ).json()["access_token"]
    yuvraj_h = {"Authorization": f"Bearer {yuvraj_tok}"}

    vidhi_tok = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "vidhi.owner@mindspace.platform", "password": "MindSpace@Vidhi26!"},
    ).json()["access_token"]
    vidhi_h = {"Authorization": f"Bearer {vidhi_tok}"}

    # 1. Team roster lists seeded members with updated designations, @mindspace usernames & primary owner flag
    team_res = client.get("/api/v1/organizations/app-admin/team", headers=yuvraj_h)
    assert team_res.status_code == 200
    team_list = team_res.json()
    assert len(team_list) == 7
    yuv_row = next(m for m in team_list if m["user_id"] == "user-app-yuvraj")
    vidhi_row = next(m for m in team_list if m["user_id"] == "user-app-vidhi")
    payal_row = next(m for m in team_list if m["user_id"] == "user-app-payal")
    kav_doc_row = next(m for m in team_list if m["user_id"] == "user-app-kavita-doctor")
    mok_c_row = next(m for m in team_list if m["user_id"] == "user-app-mokshada-counselor")
    assert yuv_row["is_primary_owner"] is True
    assert yuv_row["designation"] == "Primary Administration Owner"
    assert yuv_row["username"] == "yuvraj001@mindspace_admin"
    assert vidhi_row["designation"] == "Manager" and vidhi_row["username"] == "vidhi002@mindspace_admin"
    assert payal_row["designation"] == "CEO" and payal_row["username"] == "payal003@mindspace_admin"
    assert kav_doc_row["designation"] == "Application Doctor" and kav_doc_row["username"] == "kavita004@mindspace_doctor"
    assert mok_c_row["designation"] == "Application Counselor" and mok_c_row["username"] == "mokshada006@mindspace_counselor"

    # Alphanumeric @mindspace_* username login works directly
    un_login = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "payal003@mindspace_admin", "password": "MindSpace@Payal26!"},
    )
    assert un_login.status_code == 200 and un_login.json()["user"]["designation"] == "CEO"

    # 2. Primary Owner adds a new Application Team specialist (auto-generates @mindspace_counselor username)
    created_res = client.post(
        "/api/v1/organizations/app-admin/team",
        headers=yuvraj_h,
        json={
            "full_name": "Rohan Deshmukh",
            "designation": "Lead Campus Liaison",
            "email": "rohan.team@mindspace.platform",
            "role": "counselor",
            "mobile_number": "+91-9820012345",
        },
    )
    assert created_res.status_code == 201
    created = created_res.json()
    new_uid = created["user_id"]
    new_pw = created["temporary_password"]
    assert created["designation"] == "Lead Campus Liaison"
    assert created["username"].endswith("@mindspace_counselor")

    # 3. Secondary Admin Owner CANNOT promote someone to app_admin or alter another owner (403)
    denied_promote = client.patch(
        f"/api/v1/organizations/app-admin/team/{new_uid}",
        headers=vidhi_h,
        json={"role": "app_admin"},
    )
    assert denied_promote.status_code == 403

    denied_modify_owner = client.patch(
        "/api/v1/organizations/app-admin/team/user-app-payal",
        headers=vidhi_h,
        json={"designation": "Blocked Edit"},
    )
    assert denied_modify_owner.status_code == 403

    # 4. Primary Owner updates member's name, designation & promotes to Administration Owner
    promoted = client.patch(
        f"/api/v1/organizations/app-admin/team/{new_uid}",
        headers=yuvraj_h,
        json={
            "full_name": "Rohan Deshmukh (Owner)",
            "designation": "Co-Administration Owner",
            "role": "app_admin",
        },
    )
    assert promoted.status_code == 200
    assert promoted.json()["role"] == "app_admin"
    assert promoted.json()["designation"] == "Co-Administration Owner"

    # Newly promoted Administration Owner can now sign in and access /app-admin/overview
    new_owner_login = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "rohan.team@mindspace.platform", "password": new_pw},
    )
    assert new_owner_login.status_code == 200
    new_owner_h = {"Authorization": f"Bearer {new_owner_login.json()['access_token']}"}
    assert client.get("/api/v1/organizations/app-admin/overview", headers=new_owner_h).status_code == 200

    # 5. Primary Owner changes another Admin Owner's role/designation cleanly
    demoted = client.patch(
        f"/api/v1/organizations/app-admin/team/{new_uid}",
        headers=yuvraj_h,
        json={"role": "professor", "designation": "Senior Wellness Advisor"},
    )
    assert demoted.status_code == 200
    assert demoted.json()["role"] == "professor"
    assert client.get("/api/v1/organizations/app-admin/overview", headers=new_owner_h).status_code == 403

    # Primary Owner cannot be deactivated or demoted
    assert client.patch(
        "/api/v1/organizations/app-admin/team/user-app-yuvraj",
        headers=yuvraj_h,
        json={"role": "counselor"},
    ).status_code == 400

    # 6. Primary Owner removes temporary test member cleanly
    del_res = client.delete(f"/api/v1/organizations/app-admin/team/{new_uid}", headers=yuvraj_h)
    assert del_res.status_code == 200


def test_public_landing_team_sync_and_deleted_counselor_exclusion(client: TestClient):
    """Verify Landing Page /public/team updates live with /app-admin edits and suspended/deleted counselors stay hidden."""
    yuvraj_tok = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "yuvraj001@mindspace_admin", "password": "MindSpace@Yuvraj26!"},
    ).json()["access_token"]
    yuvraj_h = {"Authorization": f"Bearer {yuvraj_tok}"}

    # 1. Public team reflects live active count and designations (never stale hardcoded Meera/Kabir)
    pub_before = client.get("/api/v1/organizations/public/team").json()
    assert len(pub_before) == 7
    assert not any("Meera" in m["full_name"] or "Kabir" in m["full_name"] for m in pub_before)

    # Add a new team specialist -> Landing Page count becomes 8 immediately
    added = client.post(
        "/api/v1/organizations/app-admin/team",
        headers=yuvraj_h,
        json={
            "full_name": "Sneha Deshmukh",
            "designation": "Student Wellness Lead",
            "email": "sneha.pubtest@mindspace.platform",
            "role": "counselor",
        },
    ).json()
    pub_after_add = client.get("/api/v1/organizations/public/team").json()
    assert len(pub_after_add) == 8
    assert any(m["full_name"] == "Sneha Deshmukh" and m["designation"] == "Student Wellness Lead" for m in pub_after_add)

    # Rename/edit designation -> immediately updates on Landing Page
    client.patch(
        f"/api/v1/organizations/app-admin/team/{added['user_id']}",
        headers=yuvraj_h,
        json={"full_name": "Sneha Kulkarni", "designation": "Senior Wellness Advisor"},
    )
    pub_after_edit = client.get("/api/v1/organizations/public/team").json()
    assert any(m["full_name"] == "Sneha Kulkarni" and m["designation"] == "Senior Wellness Advisor" for m in pub_after_edit)

    # Remove team member -> immediately vanishes from Landing Page, /counseling/counselors & /resources/support-directory
    client.delete(f"/api/v1/organizations/app-admin/team/{added['user_id']}", headers=yuvraj_h)
    pub_after_del = client.get("/api/v1/organizations/public/team").json()
    assert len(pub_after_del) == 7
    assert not any(m["user_id"] == added["user_id"] for m in pub_after_del)
    assert not any(c.get("user_id") == added["user_id"] for c in client.get("/api/v1/counseling/counselors").json())
    assert not any(d.get("email") == "sneha.pubtest@mindspace.platform" for d in client.get("/api/v1/resources/support-directory").json())

    # 2. Deleting an organization counselor via Org Admin removes them permanently & re-seeding never resurrects them
    admin_tok = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "admin@horizon-demo.edu", "password": "MindSpaceDemo!2026"},
    ).json()["access_token"]
    admin_h = {"Authorization": f"Bearer {admin_tok}"}
    members = client.get("/api/v1/organizations/members", headers=admin_h).json()
    meera_mem = next((m for m in members if m["email"] == "counselor@mindspace.demo"), None)
    assert meera_mem is not None
    del_mem = client.delete(f"/api/v1/organizations/members/{meera_mem['membership_id']}", headers=admin_h)
    assert del_mem.status_code == 200

    # Deleted counselor must be absent from booking list, support directory, and stay deleted after seed_database
    assert not any(c["email"] == "counselor@mindspace.demo" for c in client.get("/api/v1/counseling/counselors").json())
    assert not any(d["email"] == "counselor@mindspace.demo" for d in client.get("/api/v1/resources/support-directory").json())
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    assert not any(c["email"] == "counselor@mindspace.demo" for c in client.get("/api/v1/counseling/counselors").json())


def test_admin_landing_cms_contact_about_and_notice_board(client: TestClient):
    """Verify App Admin can update Overall Landing, About Us + email, Contact Us + 7262039577, and publish Notice Board items."""
    pub = client.get("/api/v1/site/public")
    assert pub.status_code == 200
    pub_json = pub.json()
    assert pub_json["config"]["contact_phone"] == "+91 7262039577"
    assert pub_json["config"]["contact_email"] == "work64994@gmail.com"
    assert pub_json["config"]["about_email"] == "work64994@gmail.com"
    assert len(pub_json["notices"]) >= 2

    yuv_tok = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "yuvraj001@mindspace_admin", "password": "MindSpace@Yuvraj26!"},
    ).json()["access_token"]
    yuv_h = {"Authorization": f"Bearer {yuv_tok}"}

    # 1. Update Overall, About Us & Email, Contact Us Email & Phone
    upd = client.patch(
        "/api/v1/site/admin/config",
        headers=yuv_h,
        json={
            "hero_title": "Updated MindSpace Campus Wellbeing Hub",
            "about_title": "About MindSpace Team & Mission",
            "about_email": "work64994@gmail.com",
            "contact_email": "work64994@gmail.com",
            "contact_phone": "+91 7262039577",
        },
    )
    assert upd.status_code == 200
    assert upd.json()["hero_title"] == "Updated MindSpace Campus Wellbeing Hub"

    # Non-admin student cannot edit Landing Page settings (403)
    stu_tok = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "student@horizon-demo.edu", "password": "MindSpaceDemo!2026"},
    ).json()["access_token"]
    assert client.patch("/api/v1/site/admin/config", headers={"Authorization": f"Bearer {stu_tok}"}, json={"hero_title": "No"}).status_code == 403

    # 2. Publish, unpin/hide, and delete Admin Notice Board post
    pub_n = client.post(
        "/api/v1/site/admin/notices",
        headers=yuv_h,
        json={"title": "Exam Stress Q&A Live Tonight", "message": "Join Prof. Mokshada at 6 PM.", "category": "Event", "is_pinned": True},
    )
    assert pub_n.status_code == 201
    nid = pub_n.json()["id"]

    live_site = client.get("/api/v1/site/public").json()
    assert live_site["config"]["hero_title"] == "Updated MindSpace Campus Wellbeing Hub"
    assert any(n["id"] == nid for n in live_site["notices"])

    client.patch(f"/api/v1/site/admin/notices/{nid}", headers=yuv_h, json={"is_active": False})
    assert not any(n["id"] == nid for n in client.get("/api/v1/site/public").json()["notices"])
    assert client.delete(f"/api/v1/site/admin/notices/{nid}", headers=yuv_h).status_code == 200


def test_colorful_html_emails_otp_org_table_and_welcome(client: TestClient):
    """Verify OTP, Org Role-Codes Tabular Email, and Welcome Credentials emit colorful HTML + emojis."""
    # 1. Organization OTP triggers colorful HTML email with spaced OTP + MindSpace footer
    org_email = "colorful.college@edu.example"
    r_otp = client.post(
        "/api/v1/auth/register/org/send-otp",
        json={"institution_email": org_email, "organization_name": "Colorful Campus Academy"},
    )
    assert r_otp.status_code == 200

    outbox = client.get("/api/v1/auth/outbox/dev-preview", params={"email": org_email}).json()
    assert len(outbox) >= 1
    otp_mail = outbox[0]
    assert otp_mail["body_html"] is not None
    assert "Confirm Your Email Address" in otp_mail["body_html"]
    assert "OTP is:" in otp_mail["body_html"]
    assert "work64994@gmail.com" in otp_mail["body_html"]
    assert "7262039577" in otp_mail["body_html"]

    # Extract 6-digit OTP & register organization
    import re
    m_otp = re.search(r"Organization OTP:\s*(\d{6})", otp_mail["body_text"])
    assert m_otp is not None
    verified_tok = client.post(
        "/api/v1/auth/register/org/verify-otp",
        json={"institution_email": org_email, "otp_code": m_otp.group(1)},
    ).json()["org_otp_verified_token"]

    reg_org = client.post(
        "/api/v1/auth/register/organization",
        json={
            "organization_name": "Colorful Campus Academy",
            "org_type": "College",
            "institution_email": org_email,
            "org_otp_verified_token": verified_tok,
            "contact_person": "Dr. Anjali Rao",
            "designation": "Director",
            "official_contact_number": "+91 7262039577",
            "address": "Campus Road",
            "country": "India",
            "state": "Maharashtra",
            "city": "Pune",
            "logo_url": "/assets/team/counselor_meera.png",
            "password": "CampusStrong!2026",
            "confirm_password": "CampusStrong!2026",
            "accept_privacy": True,
            "accept_terms": True,
        },
    )
    assert reg_org.status_code == 201
    role_codes = reg_org.json()["user"]["organization_role_codes"]

    org_mails = client.get("/api/v1/auth/outbox/dev-preview", params={"email": org_email}).json()
    org_cred_mail = next((e for e in org_mails if e["category"] == "organization_credentials"), None)
    assert org_cred_mail is not None
    html = org_cred_mail["body_html"]
    assert "🎉" in html and "Congratulations" in html
    assert "<table" in html and "<thead>" in html
    assert role_codes["student"] in html and role_codes["professor"] in html

    # 2. Student OTP & celebratory Welcome Email
    stu_email = "colorful.student@edu.example"
    r_s_otp = client.post(
        "/api/v1/auth/register/send-otp",
        json={
            "email": stu_email,
            "belongs_to_org": True,
            "organization_id": reg_org.json()["user"]["organization_id"],
            "organization_code": role_codes["student"],
            "role": "student",
        },
    )
    assert r_s_otp.status_code == 200
    s_outbox = client.get("/api/v1/auth/outbox/dev-preview", params={"email": stu_email}).json()
    s_otp_match = re.search(r"Registration OTP:\s*(\d{6})", s_outbox[0]["body_text"])
    assert s_otp_match is not None
    assert "OTP is:" in s_outbox[0]["body_html"]

    s_ver = client.post(
        "/api/v1/auth/register/verify-otp",
        json={"email": stu_email, "otp_code": s_otp_match.group(1), "organization_code": role_codes["student"]},
    ).json()["otp_verified_token"]

    s_comp = client.post(
        "/api/v1/auth/register/complete",
        json={
            "otp_verified_token": s_ver,
            "full_name": "Rohan Deshmukh",
            "email": stu_email,
            "belongs_to_org": True,
            "organization_id": reg_org.json()["user"]["organization_id"],
            "organization_code": role_codes["student"],
            "role": "student",
            "preferred_language": "en",
            "country": "India",
            "age": 20,
            "accept_privacy": True,
            "accept_terms": True,
        },
    )
    assert s_comp.status_code == 201
    s_welcome_mails = client.get("/api/v1/auth/outbox/dev-preview", params={"email": stu_email}).json()
    w_mail = next((e for e in s_welcome_mails if e["category"] == "registration_credentials"), None)
    assert w_mail is not None
    assert "🎉" in w_mail["body_html"] and "Welcome to MINDSPACE" in w_mail["body_html"]
    assert s_comp.json()["application_id"] in w_mail["body_html"]


def test_https_mail_bridge_brevo_and_failure_surfacing(client: TestClient, monkeypatch):
    """Verify HTTPS Gmail Apps Script Bridge, Brevo API, and honest 502 surfacing when OTP delivery fails."""
    from types import SimpleNamespace
    from app.core.config import Settings

    calls = []

    def fake_post_ok(url, **kwargs):
        calls.append((url, kwargs))
        return SimpleNamespace(status_code=200, json=lambda: {"ok": True})

    # 1. Test Gmail Apps Script HTTPS Bridge
    monkeypatch.setattr(
        "app.core.email.get_settings",
        lambda: Settings(
            mail_webhook_url="https://script.google.com/macros/s/demo/exec",
            mail_webhook_secret="bridge-secret",
            from_email="work64994@gmail.com",
            from_name="MindSpace Support",
        ),
    )
    monkeypatch.setattr("app.core.email.httpx.post", fake_post_ok)
    r1 = client.post(
        "/api/v1/auth/register/send-otp",
        json={"email": "https.bridge@edu.example", "belongs_to_org": False, "role": "individual"},
    )
    assert r1.status_code == 200
    assert r1.json()["delivery"]["mode"] == "gmail_https_bridge"
    assert r1.json()["delivery"]["status"] == "sent"
    assert calls[0][0] == "https://script.google.com/macros/s/demo/exec"
    assert calls[0][1]["follow_redirects"] is True
    assert calls[0][1]["json"]["secret"] == "bridge-secret"
    assert "Confirm Your Email Address" in calls[0][1]["json"]["body_html"]

    # 2. Failed mail delivery must raise 502 rather than claiming OTP sent
    monkeypatch.setattr(
        "app.core.email.httpx.post",
        lambda url, **kwargs: SimpleNamespace(status_code=200, json=lambda: {"ok": False, "error": "Quota exceeded"}),
    )
    r_fail = client.post(
        "/api/v1/auth/register/send-otp",
        json={"email": "https.fail@edu.example", "belongs_to_org": False, "role": "individual"},
    )
    assert r_fail.status_code == 502
    assert "Quota exceeded" in r_fail.json()["detail"]

    # 3. Test Brevo HTTPS API fallback
    calls.clear()
    monkeypatch.setattr(
        "app.core.email.get_settings",
        lambda: Settings(
            brevo_api_key="xkeysib-demo",
            from_email="work64994@gmail.com",
            from_name="MindSpace Support",
        ),
    )
    monkeypatch.setattr("app.core.email.httpx.post", fake_post_ok)
    r3 = client.post(
        "/api/v1/auth/register/send-otp",
        json={"email": "brevo.user@edu.example", "belongs_to_org": False, "role": "individual"},
    )
    assert r3.status_code == 200
    assert r3.json()["delivery"]["mode"] == "brevo"
    assert calls[0][0] == "https://api.brevo.com/v3/smtp/email"
    assert calls[0][1]["headers"]["api-key"] == "xkeysib-demo"






