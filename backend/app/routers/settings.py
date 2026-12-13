from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.core.deps import AdminUser, CurrentUser, client_ip, get_audit_service, get_settings_service
from app.core.pagination import Paging
from app.schemas.audit import AuditPage
from app.schemas.settings import PublicSettingsOut, SettingsOut, SettingsUpdate
from app.services.audit import AuditService
from app.services.settings_service import SettingsService

router = APIRouter(prefix="/api/v1", tags=["settings and audit"])

Settings = Annotated[SettingsService, Depends(get_settings_service)]


@router.get("/settings", response_model=SettingsOut | PublicSettingsOut)
async def get_settings(user: CurrentUser, svc: Settings):
    """Administrators get the full settings. Teachers and students get the thresholds and the current term only."""
    if user["role"] == "admin":
        return SettingsOut(**await svc.admin_view())
    return PublicSettingsOut(**await svc.public_view())


@router.patch("/settings", response_model=SettingsOut)
async def update_settings(body: SettingsUpdate, request: Request, admin: AdminUser, svc: Settings):
    return await svc.update(actor=admin, data=body.model_dump(exclude_none=True), ip=client_ip(request))


@router.get("/audit-logs", response_model=AuditPage)
async def list_audit_logs(
    admin: AdminUser,
    audit: Annotated[AuditService, Depends(get_audit_service)],
    paging: Paging,
    action: Annotated[str | None, Query(max_length=60, pattern=r"^[a-z_]+(\.[a-z_]*)?$")] = None,
    actor_id: Annotated[str | None, Query(max_length=24)] = None,
    entity: Annotated[str | None, Query(max_length=40, pattern=r"^[a-z_]+$")] = None,
    entity_id: Annotated[str | None, Query(max_length=40)] = None,
    date_from: date | None = None,
    date_to: date | None = None,
):
    """Newest first. `action` may be a prefix ending in a dot, for example `user.` or `login.`."""
    items, total = await audit.list(action=action, actor_id=actor_id, entity=entity, entity_id=entity_id,
                                    date_from=date_from, date_to=date_to, skip=paging.skip, limit=paging.page_size)
    return {"items": items, "total": total, "page": paging.page, "page_size": paging.page_size}
