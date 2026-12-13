"""GET /health: liveness plus database and model status. Public, returns no secrets."""
from __future__ import annotations

from fastapi import APIRouter, Request

from app import __version__

router = APIRouter(tags=["health"])

MODEL_PENDING = {
    "status": "pending",
    "detail": "No trained model yet. The ML runtime is blocked on this machine; ML work is pending (Phases 9-11).",
}


@router.get("/health")
async def health(request: Request) -> dict:
    settings = request.app.state.settings
    database = await request.app.state.db.ping()
    return {
        "status": "ok" if database["status"] == "ok" else "degraded",
        "service": "edu-ai-backend",
        "version": __version__,
        "environment": settings.app_env,
        "database": database,
        "model": MODEL_PENDING,
    }
