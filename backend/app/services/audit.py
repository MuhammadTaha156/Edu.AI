"""Generic audit logging helper (implementation_plan.md Phase 4) and the audit log reader for administrators.

Rules: writes are best effort (an audit failure never blocks the action it describes, but it is logged);
callers must never put passwords, tokens, token hashes or connection details in `meta`.
"""
from __future__ import annotations

import logging
from datetime import date, datetime, timedelta
from typing import Any

from app.core.clock import Clock
from app.repositories.collection import to_object_id
from app.repositories.container import Repositories
from app.services.common import date_to_datetime, invalid, jsonable, ref_user

logger = logging.getLogger("eduai.audit")

_FORBIDDEN_META_KEYS = {"password", "password_hash", "token", "token_hash", "access_token", "temporary_password", "secret"}


class AuditService:
    def __init__(self, *, repos: Repositories, clock: Clock) -> None:
        self.repos = repos
        self.clock = clock

    async def record(self, action: str, *, actor: dict | None = None, entity: str | None = None, entity_id: Any = None,
                     ip: str | None = None, meta: dict | None = None) -> None:
        safe_meta = _bson_safe({k: v for k, v in (meta or {}).items() if k.lower() not in _FORBIDDEN_META_KEYS})
        try:
            await self.repos.audit.add(
                {"actor_id": actor["_id"] if actor else None, "action": action, "entity": entity, "entity_id": entity_id,
                 "meta": safe_meta, "ip": ip, "created_at": self.clock()}
            )
        except Exception:  # noqa: BLE001
            logger.error("Audit write failed for action %s", action)

    async def list(self, *, action: str | None, actor_id: str | None, entity: str | None, entity_id: str | None,
                   date_from: date | None, date_to: date | None, skip: int, limit: int) -> tuple[list[dict], int]:
        actor_oid = None
        if actor_id:
            actor_oid = to_object_id(actor_id)
            if actor_oid is None:
                raise invalid("actor_id", "Not a valid id.")
        entity_value: Any = None
        if entity_id:
            entity_value = to_object_id(entity_id) or entity_id
        if date_from and date_to and date_to < date_from:
            raise invalid("date_to", "date_to must not be before date_from.")
        start = date_to_datetime(date_from) if date_from else None
        end = date_to_datetime(date_to) + timedelta(days=1) if date_to else None  # inclusive end date
        entries, total = await self.repos.audit.list(
            action=action, actor_id=actor_oid, entity=entity, entity_id=entity_value,
            date_from=start, date_to=end, skip=skip, limit=limit,
        )
        actors = await self.repos.users.get_many([e["actor_id"] for e in entries if e.get("actor_id")])
        items = []
        for e in entries:
            actor = actors.get(e.get("actor_id"))
            items.append({
                "id": str(e["_id"]),
                "action": e["action"],
                "entity": e.get("entity"),
                "entity_id": str(e["entity_id"]) if e.get("entity_id") is not None else None,
                "actor": ref_user(actor),
                "actor_id": str(e["actor_id"]) if e.get("actor_id") is not None else None,
                "ip": e.get("ip"),
                "meta": jsonable({k: v for k, v in (e.get("meta") or {}).items() if k.lower() not in _FORBIDDEN_META_KEYS}),
                "created_at": e["created_at"],
            })
        return items, total


def _bson_safe(value: Any) -> Any:
    """BSON stores datetimes but not bare calendar dates: write those as ISO strings ("2026-11-16").
    ObjectIds and datetimes are kept as they are, so existing audit entries keep the same types."""
    if isinstance(value, date) and not isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(k): _bson_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_bson_safe(v) for v in value]
    return value


def changed_fields(before: dict, after: dict, fields: tuple[str, ...]) -> dict:
    """{field: {"from": old, "to": new}} for audit entries, only for fields that changed."""
    out = {}
    for f in fields:
        if f in after and before.get(f) != after[f]:
            out[f] = {"from": jsonable(before.get(f)), "to": jsonable(after[f])}
    return out
