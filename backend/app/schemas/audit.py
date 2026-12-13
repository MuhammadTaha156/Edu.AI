from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel

from app.schemas.academic import UserRef


class AuditEntryOut(BaseModel):
    id: str
    action: str
    entity: str | None = None
    entity_id: str | None = None
    actor: UserRef | None = None
    actor_id: str | None = None
    ip: str | None = None
    meta: dict[str, Any]
    created_at: datetime


class AuditPage(BaseModel):
    items: list[AuditEntryOut]
    total: int
    page: int
    page_size: int
