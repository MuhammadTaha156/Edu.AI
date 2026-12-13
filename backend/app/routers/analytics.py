"""Dashboards (implementation_plan.md 10.9): GET /api/v1/analytics/overview, scoped to the signed-in role by the server."""
from __future__ import annotations

from fastapi import APIRouter, Request

from app.core.deps import CurrentUser

router = APIRouter(prefix="/api/v1/analytics", tags=["analytics"])


@router.get("/overview")
async def overview(user: CurrentUser, request: Request):
    """Administrator: the institution. Teacher: assigned classes and their students. Student: own record only."""
    return await request.app.state.analytics.overview(user)