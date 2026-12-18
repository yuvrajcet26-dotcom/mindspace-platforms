"""FastAPI application entrypoint for MINDSPACE."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.ml.models_benchmark import load_or_train_bundle
from app.services.seed import seed_database

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("mindspace.app")

settings = get_settings()
limiter = Limiter(key_func=get_remote_address, default_limits=[f"{settings.rate_limit_per_minute}/minute"])


def _ensure_dev_schema_columns() -> None:
    """Safely add newly introduced columns on existing local dev SQLite DBs."""
    from sqlalchemy import inspect, text

    insp = inspect(engine)
    existing_tables = set(insp.get_table_names())
    alter_statements = [
        ("users", "date_of_birth", "DATE"),
        ("users", "mobile_number", "VARCHAR(40)"),
        ("users", "profile_photo_url", "TEXT"),
        ("users", "application_id", "VARCHAR(120)"),
        ("users", "designation", "VARCHAR(120)"),
        ("users", "is_app_team", "BOOLEAN DEFAULT 0 NOT NULL"),
        ("users", "availability_status", "VARCHAR(30) DEFAULT 'available' NOT NULL"),
        ("leave_requests", "target_authority", "VARCHAR(30) DEFAULT 'org_admin' NOT NULL"),
        ("leave_requests", "reviewer_name", "VARCHAR(150)"),
        ("leave_requests", "is_emergency", "BOOLEAN DEFAULT 0 NOT NULL"),
        ("leave_requests", "reassigned_to_name", "VARCHAR(150)"),
        ("organizations", "subscription_plan", "VARCHAR(60) DEFAULT 'Campus Pro' NOT NULL"),
        ("organizations", "monthly_fee_inr", "INTEGER DEFAULT 15000 NOT NULL"),
        ("organizations", "payment_status", "VARCHAR(30) DEFAULT 'paid' NOT NULL"),
        ("organizations", "is_live", "BOOLEAN DEFAULT 1 NOT NULL"),
        ("organizations", "enabled_modules_json", "TEXT DEFAULT '[\"calmi\", \"assessments\", \"mindmates\", \"counseling\", \"urgent_care\", \"surveys\"]' NOT NULL"),
        ("organizations", "role_codes_json", "TEXT DEFAULT '{}' NOT NULL"),
        ("organization_memberships", "mentoring_class", "VARCHAR(150)"),
        ("organization_memberships", "org_subrole", "VARCHAR(100)"),
        ("organization_memberships", "availability_status", "VARCHAR(30) DEFAULT 'available' NOT NULL"),
        ("counselor_profiles", "role_category", "VARCHAR(40) DEFAULT 'counselor' NOT NULL"),
        ("counselor_profiles", "photo_url", "TEXT DEFAULT '/assets/team/counselor_meera.png' NOT NULL"),
        ("counselor_profiles", "experience_years", "INTEGER DEFAULT 5 NOT NULL"),
        ("counselor_profiles", "qualifications", "VARCHAR(255) DEFAULT 'M.Phil Counseling Psychology' NOT NULL"),
        ("counselor_profiles", "hospital_or_clinic", "VARCHAR(200)"),
        ("counselor_profiles", "phone_number", "VARCHAR(40) DEFAULT '+91-9820011223' NOT NULL"),
        ("counselor_profiles", "email", "VARCHAR(255) DEFAULT 'care@mindspace.edu.example' NOT NULL"),
        ("counselor_profiles", "is_platform_team", "BOOLEAN DEFAULT 1 NOT NULL"),
        ("counselor_profiles", "availability_status", "VARCHAR(30) DEFAULT 'available' NOT NULL"),
        ("appointments", "external_meet_link", "VARCHAR(512)"),
        ("appointments", "meet_link_shared_at", "DATETIME"),
        ("resource_interactions", "mood_feeling_after", "VARCHAR(80)"),
        ("resource_interactions", "energy_or_relief_level", "VARCHAR(80)"),
        ("resource_interactions", "calmness_percentage", "INTEGER"),
        ("email_outbox", "body_html", "TEXT"),
    ]
    with engine.begin() as conn:
        for table, col, ddl in alter_statements:
            if table in existing_tables:
                cols = {c["name"] for c in insp.get_columns(table)}
                if col not in cols:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}"))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize schema, idempotent seed catalog, and ML bundle on startup."""
    import app.models  # noqa: F401 - register models

    Base.metadata.create_all(bind=engine)
    _ensure_dev_schema_columns()
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()

    try:
        load_or_train_bundle()
    except Exception as exc:  # pragma: no cover
        logger.warning("ML bundle preload skipped or deferred: %s", exc)
    yield


app = FastAPI(
    title="MINDSPACE API",
    description="Where Technology Meets Emotional Support — AI-driven Student Wellbeing Platform API",
    version="1.0.0",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(self), camera=(self)"
    if request.url.scheme == "https":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, exc: Exception):
    logger.exception("Unhandled error: %s", exc)
    return JSONResponse(status_code=500, content={"detail": "An unexpected internal error occurred."})


app.include_router(api_router)


@app.get("/", tags=["System"])
def root():
    return {
        "name": "MINDSPACE",
        "tagline": "Where Technology Meets Emotional Support",
        "docs": "/docs",
        "health": "/api/v1/health",
    }
