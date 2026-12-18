# MINDSPACE — Complete Application Team Credentials, Architecture & Setup Guide

> **Security Reminder:** Application & Support Team credentials are kept exclusively in private operational documentation and **never displayed on the public landing page or sign-in screens**. Every user can update their email, username (`@` supported), and password anytime inside **Profile & Settings (`/settings`)**.

---

## 1. Application & Support Team Credentials (`@mindspace_*` Usernames & Fixed Passwords)

Sign in at `http://127.0.0.1:5173/login` using **Username**, **Email**, or **MindSpace Login ID (`MindSpace_...`)**.

| Team Member | Role | Updated Designation | Alphanumeric Username | MindSpace Login ID | Email (Editable After Login) | Unique Fixed Password | Portal Route |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Yuvraj Patil** *(Primary Owner)* | `app_admin` | **Primary Administration Owner** | `yuvraj001@mindspace_admin` | `MindSpace_APP_OWNER_YUVRAJ_001` | `yuvraj.owner@mindspace.platform` | `MindSpace@Yuvraj26!` | `/app-admin` |
| **Vidhi Patil** | `app_admin` | **Manager** | `vidhi002@mindspace_admin` | `MindSpace_APP_OWNER_VIDHI_002` | `vidhi.owner@mindspace.platform` | `MindSpace@Vidhi26!` | `/app-admin` |
| **Payal Patil** | `app_admin` | **CEO** | `payal003@mindspace_admin` | `MindSpace_APP_OWNER_PAYAL_003` | `payal.owner@mindspace.platform` | `MindSpace@Payal26!` | `/app-admin` |
| **Prof. Dr. Kavita Patil** *(Login 1)* | `doctor` | **Application Doctor** | `kavita004@mindspace_doctor` | `MindSpace_APP_DOCTOR_KAVITA_004` | `kavita.doctor@mindspace.platform` | `MindSpace@KavitaDoc26!` | `/counselor/portal` |
| **Prof. Dr. Kavita Patil** *(Login 2)* | `professor` | **Application Professor** | `kavita005@mindspace_professor` | `MindSpace_APP_PROF_KAVITA_005` | `kavita.prof@mindspace.platform` | `MindSpace@KavitaProf26!` | `/professor` |
| **Prof. Mokshada Kachwe** *(Login 1)* | `counselor` | **Application Counselor** | `mokshada006@mindspace_counselor` | `MindSpace_APP_COUNSELOR_MOKSHADA_006` | `mokshada.counselor@mindspace.platform` | `MindSpace@MokshadaC26!` | `/counselor/portal` |
| **Prof. Mokshada Kachwe** *(Login 2)* | `professor` | **Application Professor** | `mokshada007@mindspace_professor` | `MindSpace_APP_PROF_MOKSHADA_007` | `mokshada.prof@mindspace.platform` | `MindSpace@MokshadaProf26!` | `/professor` |

### Application Team & Administrator Owner Portal Governance (`/app-admin`)
- Inside `/app-admin` (**Application Team & Administrator Owner Portal Access**), the **Primary Administration Owner (`Yuvraj Patil`)** can:
  - Add new Application Team members or Administrator Owners (auto-generating `<name><num>@mindspace_<role>` usernames, MindSpace IDs, and unique passwords).
  - Edit any team member's **Full Name**, **Designation**, **Username**, **Email**, **Mobile**, **Active status**, and **Password**.
  - Promote or change **other Administrator Owners** (`app_admin`), while Primary Owner itself is protected from accidental demotion or removal.

---

## 2. Official MindSpace Email & OTP Delivery (`work64994@gmail.com`)

MindSpace is pre-configured to send OTPs, organization role codes, and student/staff registration credentials (Username, MindSpace ID & unique Default Password) via **`work64994@gmail.com`**:
1. Enable 2-Step Verification on `work64994@gmail.com` → generate a 16-character **Google App Password**.
2. Open `.env` (in the project root) and set `SMTP_PASSWORD=<16-char-app-password>`.
3. Double-click **`START_MINDSPACE.bat`** (or restart Uvicorn) — `mail.mode` switches from `local_outbox` to live `smtp`.

---

## 3. OAuth 2.0 (Google / Microsoft / GitHub) & CALMI AI Keys

In root `.env`:
- **Google OAuth 2.0:** Set `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, and keep `GOOGLE_REDIRECT_URI=http://localhost:8000/api/v1/auth/oauth/google/callback` (registered in Google Cloud Console under Web Application OAuth Client).
- **Microsoft & GitHub OAuth 2.0:** Set `MICROSOFT_CLIENT_ID`/`SECRET` and `GITHUB_CLIENT_ID`/`SECRET` with matching `/api/v1/auth/oauth/{provider}/callback` URLs.
- **CALMI AI LLM:** Set `LLM_PROVIDER=gemini` (or `openai` / `anthropic` / `ollama`), `LLM_MODEL=gemini-2.0-flash`, `LLM_API_KEY=<key>`.

When all Mail, LLM, Google, Microsoft, and GitHub keys are active, `/api/v1/auth/oauth/providers` sets `all_api_keys_active: true`, automatically hiding sandbox quick-demo buttons from `/login`.

---

## 4. Leave Routing, Dynamic 9-Graph Analytics & Resource Hub

- **Leave Routing:** All Application Team leaves route exclusively to Yuvraj/App Owners (`/app-admin`), while College Staff leaves route exclusively to their Organization Admin (`/org/users`).
- **Dynamic 9-Graph Analytics, Emojis & 7 Exports:** Every dashboard dynamically updates 9 Recharts visualizations across **Time Window** (`Live`..`All Time`), **Grouping Mode** (`Academic Year-Wise`, `Year-Wise`, `Semester-Wise`, `Month-Wise Progress`), **Academic Year**, and **Study Year (`FE`..`Final`)**, includes Student Mental Fitness Emojis (`😄`..`🆘`), Authority-Only recommendations, and 7 export formats (`PDF`, `Word .doc`, `JSON`, `PNG`, `JPG`, `SVG`, `WebP`).
