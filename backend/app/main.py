"""FastAPI application factory.

Run from the backend folder (settings are validated when the app is created, so a
missing required variable stops startup with a clear message):

    python -m uvicorn app.main:create_app --factory --port 8000
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.core import auth_policy as policy
from app.core.clock import Clock, utcnow
from app.core.config import Settings, get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.core.ratelimit import RateLimiter
from app.db.client import Database
from app.repositories.container import Repositories, build_mongo_repositories
from app.routers import academic, analytics, auth, health, records, settings as settings_router, students, users
from app.services.academic_records_service import AcademicRecordsService
from app.services.academic_service import AcademicService
from app.services.analytics_service import AnalyticsService
from app.services.assignments_service import AssignmentsService
from app.services.attendance_service import AttendanceService
from app.services.engagement_service import EngagementService
from app.services.students_service import StudentsService
from app.services.audit import AuditService
from app.services.auth_service import AuthService
from app.services.settings_service import SettingsService
from app.services.user_service import UserService
from app.utils.emailer import EmailBackend, build_email_backend

logger = logging.getLogger("eduai.app")


def build_limiters(clock: Clock) -> dict[str, RateLimiter]:
    return {
        "login_ip": RateLimiter("login_ip", *policy.RATE_LOGIN_IP, clock),
        "register_ip": RateLimiter("register_ip", *policy.RATE_REGISTER_IP, clock),
        "register_code": RateLimiter("register_code", *policy.RATE_REGISTER_CODE, clock),
        "forgot_ip": RateLimiter("forgot_ip", *policy.RATE_FORGOT_IP, clock),
        "forgot_email": RateLimiter("forgot_email", *policy.RATE_FORGOT_EMAIL, clock),
        "verify_ip": RateLimiter("verify_ip", *policy.RATE_VERIFY_IP, clock),
        "reset_ip": RateLimiter("reset_ip", *policy.RATE_RESET_IP, clock),
    }


def _wire_services(app: FastAPI, settings: Settings, repos: Repositories, email: EmailBackend, clock: Clock) -> None:
    app.state.repos = repos
    app.state.email = email
    app.state.limiters = build_limiters(clock)
    app.state.auth = AuthService(settings=settings, repos=repos, email=email, limiters=app.state.limiters, clock=clock)
    app.state.user_service = UserService(settings=settings, repos=repos, clock=clock)
    app.state.audit = AuditService(repos=repos, clock=clock)
    app.state.academic = AcademicService(repos=repos, audit=app.state.audit, clock=clock)
    app.state.settings_service = SettingsService(repos=repos, audit=app.state.audit, academic=app.state.academic, clock=clock)
    common = {"repos": repos, "audit": app.state.audit, "settings": app.state.settings_service, "clock": clock}
    app.state.students = StudentsService(**common, users=app.state.user_service)
    app.state.attendance = AttendanceService(**common)
    app.state.assignments = AssignmentsService(**common)
    app.state.academic_records = AcademicRecordsService(**common)
    app.state.engagement = EngagementService(**common)
    app.state.analytics = AnalyticsService(repos=repos, settings=app.state.settings_service, students=app.state.students, clock=clock)


def create_app(
    settings: Settings | None = None,
    *,
    repos: Repositories | None = None,
    email: EmailBackend | None = None,
    clock: Clock | None = None,
) -> FastAPI:
    """`repos`, `email` and `clock` can be injected (tests do). In normal runs MongoDB repositories are built at startup."""
    settings = settings or get_settings()
    configure_logging(settings.log_level)
    clock = clock or utcnow
    email_backend = email or build_email_backend(settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        db = Database()
        await db.connect(settings)
        app.state.db = db
        if repos is None:
            _wire_services(app, settings, build_mongo_repositories(db.db), email_backend, clock)
        summary = settings.safe_summary()
        logger.info("Edu.AI backend %s starting: %s", __version__, summary)
        if not settings.jwt_secret_is_strong:
            logger.warning(
                "JWT secret is shorter than 32 characters. This is NOT allowed in production and weakens "
                "token signing; replace it in backend/.env."
            )
        if email_backend.mode == "log_only":
            logger.warning("Email backend is 'log': verification and reset links are written to this log, not sent.")
        yield
        await db.close()
        logger.info("Edu.AI backend stopped")

    app = FastAPI(
        title="Edu.AI API",
        version=__version__,
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None,
        openapi_url=None if settings.is_production else "/openapi.json",
        lifespan=lifespan,
    )
    app.state.settings = settings
    if repos is not None:
        _wire_services(app, settings, repos, email_backend, clock)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,  # Bearer tokens in a header, no cookies
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Cache-Control", "no-store")  # API responses can carry tokens and personal data
        return response

    register_exception_handlers(app)
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(users.router)
    app.include_router(academic.router)
    app.include_router(settings_router.router)
    app.include_router(students.router)
    app.include_router(records.router)
    app.include_router(analytics.router)
    return app
