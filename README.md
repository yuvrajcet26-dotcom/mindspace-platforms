# MINDSPACE — Where Technology Meets Emotional Support

MINDSPACE is a deploy-ready, privacy-first digital student mental wellbeing ecosystem built with **React + TypeScript + Tailwind CSS + Recharts**, **FastAPI + SQLAlchemy + Alembic + PostgreSQL**, and a modular **Scikit-learn + XGBoost + VADER NLP** machine learning backend.

> **Non-Diagnostic Commitment:** MINDSPACE is not a hospital system or diagnostic tool. Automated analytics, ML tiers, and CALMI reflections assist with self-awareness, self-help routing, and connecting students to qualified human counselors.

---

## 1. Repository Structure (GitHub & Multi-Cloud Ready)

```text
MINDSPACE implementation/
├── .github/workflows/ci.yml        # Automated GitHub Actions backend pytest + frontend build CI
├── backend/                        # FastAPI API, SQLAlchemy ORM, Alembic migrations & ML engine
│   ├── alembic/                    # Migrations 0001..0006 (PostgreSQL & SQLite compatible)
│   ├── app/                        # API v1 routers, core auth/mail/crypto, ML engine, 12-stage pipeline
│   ├── ml_artifacts/               # Trained & calibrated ML model bundle
│   ├── tests/                      # Full 12-test pytest integration suite
│   ├── Dockerfile                  # Cloud container build (runs alembic upgrade head + uvicorn)
│   ├── Procfile                    # Railway / Heroku web start command
│   └── requirements.txt
├── frontend/                       # React 18 + TypeScript + Vite + Recharts UI
│   ├── public/assets/              # Brand logo, CALMI illustrations, team portraits & remedy steps
│   ├── src/                        # Pages, components, 9-graph suite, 7-format exporter
│   ├── .env.example                # Frontend VITE_API_URL template
│   ├── Dockerfile                  # Nginx SPA container
│   ├── package.json
│   └── vercel.json                 # Frontend Vercel SPA rewrites
├── .env.example                    # Complete backend/OAuth/Mail/CALMI env template (team email: work64994@gmail.com)
├── docker-compose.yml              # Full stack Postgres 16 + FastAPI + Frontend Nginx
├── railway.toml                    # 1-click Railway backend + healthcheck blueprint
├── render.yaml                     # 1-click Render Web + Managed PostgreSQL blueprint
├── vercel.json                     # Root Vercel SPA config (builds frontend/ cleanly)
├── START_MINDSPACE.bat             # Windows 1-click double-click full startup launcher
├── STOP_MINDSPACE.bat              # Windows 1-click stop script
├── MINDSPACE_TEAM_CREDENTIALS_AND_GUIDE.md
└── README.md
```

---

## 2. One-Click Start on Windows (`START_MINDSPACE.bat`)

1. Open the `MINDSPACE implementation` folder on your Desktop.
2. **Double-click `START_MINDSPACE.bat`**.
3. It automatically creates `.env` (if needed), checks Python & Node dependencies, runs Alembic migrations, clears stale ports, starts **Backend (`http://127.0.0.1:8000`)** and **Frontend (`http://127.0.0.1:5173`)**, waits for readiness, and opens your browser.
4. Double-click **`STOP_MINDSPACE.bat`** anytime to cleanly stop both servers.

---

## 3. Manual Quick Start & Tests

```powershell
# Backend
cd backend
pip install -r requirements.txt
python -m alembic upgrade head
python -m pytest -v
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000

# Frontend (new terminal)
cd frontend
npm.cmd install
npm.cmd run build
npm.cmd run dev -- --host 127.0.0.1 --port 5173
```

---

## 4. Email OTP (`work64994@gmail.com`), Google OAuth 2.0 & API Keys

1. Copy `.env.example` to `.env` in the root folder (already pre-populated with `FROM_EMAIL=work64994@gmail.com`, `SMTP_HOST=smtp.gmail.com`, `SMTP_PORT=587`, `SMTP_USER=work64994@gmail.com`).
2. Add your **16-character Gmail App Password** for `work64994@gmail.com` to `SMTP_PASSWORD=...`.
3. Add **Google OAuth 2.0** (`GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, redirect URI `http://localhost:8000/api/v1/auth/oauth/google/callback`), optionally **Microsoft** & **GitHub**, and **CALMI LLM** (`LLM_PROVIDER=gemini`, `LLM_API_KEY=...`).
4. Verify live status at `http://127.0.0.1:8000/api/v1/auth/oauth/providers` and `http://127.0.0.1:8000/api/v1/calmi/status`.

---

## 5. GitHub & Multi-Cloud Deployment

1. **Push to GitHub:** `git init && git add . && git commit -m "Deploy-ready MINDSPACE platform"` (local `.env`, `node_modules/`, and `*.db*` files are excluded safely by `.gitignore`).
2. **Backend + PostgreSQL:**
   - **Render:** Connect repo → import `render.yaml` Blueprint → fill `sync: false` secrets (`SMTP_PASSWORD`, OAuth secrets, `LLM_API_KEY`, `FRONTEND_URL`, `CORS_ORIGINS`).
   - **Railway:** Connect repo → uses `railway.toml` + `backend/Dockerfile` → attach Managed PostgreSQL (`DATABASE_URL`) and add `.env` variables.
3. **Frontend (Vercel):** Import the GitHub repo in Vercel (works automatically via root `vercel.json` or with Root Directory = `frontend`) and set `VITE_API_URL=https://<your-backend-domain>/api/v1`.
4. **Docker Compose:** Run `docker compose up --build` to launch PostgreSQL 16 + FastAPI Backend + Nginx Frontend together.
