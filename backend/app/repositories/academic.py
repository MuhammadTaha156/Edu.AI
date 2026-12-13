"""Repositories for the academic structure (Phase 4): departments, subjects, academic terms, classes, settings."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from bson import ObjectId

from app.repositories.base import DuplicateKeyError
from app.repositories.collection import CollectionRepository, index_name_from, to_object_id
from pymongo.errors import DuplicateKeyError as PyMongoDuplicateKeyError


class DepartmentsRepository(CollectionRepository):
    pass


class SubjectsRepository(CollectionRepository):
    pass


class TermsRepository(CollectionRepository):
    async def overlapping(self, start: datetime, end: datetime, exclude_id: Any = None) -> dict | None:
        """Another term whose [start_date, end_date] range overlaps the given one (end dates are inclusive)."""
        query: dict[str, Any] = {"start_date": {"$lte": end}, "end_date": {"$gte": start}}
        oid = to_object_id(exclude_id) if exclude_id is not None else None
        if oid:
            query["_id"] = {"$ne": oid}
        return await self.find_one(query)

    async def current(self) -> dict | None:
        return await self.find_one({"is_current": True})

    async def make_current(self, term_id: ObjectId, now: datetime) -> None:
        """Clear the flag everywhere else, then set it here. The partial unique index guarantees there is never
        more than one current term, even if two administrators do this at the same moment (the loser gets a
        DuplicateKeyError and can simply retry)."""
        await self._c.update_many({"is_current": True, "_id": {"$ne": term_id}}, {"$set": {"is_current": False, "updated_at": now}})
        try:
            await self._c.update_one({"_id": term_id}, {"$set": {"is_current": True, "updated_at": now}})
        except PyMongoDuplicateKeyError as exc:
            raise DuplicateKeyError(index_name_from(exc)) from None

    async def covering(self, day: datetime) -> dict | None:
        """The term whose date range includes `day` (terms never overlap, so there is at most one)."""
        return await self.find_one({"start_date": {"$lte": day}, "end_date": {"$gte": day}})

    async def academic_year_exists(self, academic_year: str) -> bool:
        return await self.exists({"academic_year": academic_year})


class ClassesRepository(CollectionRepository):
    async def teaches(self, class_id: Any, teacher_id: Any) -> bool:
        oid, tid = to_object_id(class_id), to_object_id(teacher_id)
        if not oid or not tid:
            return False
        return await self.exists({"_id": oid, "teacher_ids": tid})


SETTINGS_ID = "global"


class SettingsRepository(CollectionRepository):
    """The single `system_settings` document (_id "global")."""

    async def get_settings(self) -> dict | None:
        return await self._c.find_one({"_id": SETTINGS_ID})

    async def save(self, *, changes: dict, defaults: dict, now: datetime, actor_id: Any) -> dict:
        """Apply `changes` (top-level groups). On first save the remaining groups are filled from `defaults`, so the
        stored document is always complete (the collection validator requires every group)."""
        set_fields = {**changes, "updated_at": now, "updated_by": actor_id}
        on_insert = {k: v for k, v in defaults.items() if k not in set_fields}
        update: dict[str, Any] = {"$set": set_fields}
        if on_insert:
            update["$setOnInsert"] = on_insert
        await self._c.update_one({"_id": SETTINGS_ID}, update, upsert=True)
        return await self.get_settings()
