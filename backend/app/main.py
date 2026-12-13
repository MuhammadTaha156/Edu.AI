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
from app.core.config import Settings, get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.db.client import Database
from app.routers import health
from app.utils.emailer import build_email_backend

logger = logging.getLogger("eduai.app")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        db = Database()
        await db.connect(settings)
        app.state.db = db
        app.state.email = build_email_backend(settings)
        summary = settings.safe_summary()
        logger.info("Edu.AI backend %s starting: %s", __version__, summary)
        if not settings.jwt_secret_is_strong:
            logger.warning(
                "JWT secret is shorter than 32 characters. This is tolerated in %s but is NOT allowed in "
                "production and must be replaced before Phase 3 (authentication).",
                settings.app_env,
            )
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
        return response

    register_exception_handlers(app)
    app.include_router(health.router)
    return app
