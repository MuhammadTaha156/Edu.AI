"""Generic repository over one MongoDB collection.

The same code runs against PyMongo's AsyncCollection in production and against the in-memory test collection
(tests/memory_db.py), which supports the same subset of the API: insert_one, find_one, find().sort().skip().limit()
.to_list(), count_documents, update_one (with upsert) and update_many.
"""
from __future__ import annotations

import re
from typing import Any, Iterable

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import UpdateOne
from pymongo.errors import BulkWriteError
from pymongo.errors import DuplicateKeyError as PyMongoDuplicateKeyError

from app.repositories.base import DuplicateKeyError


def to_object_id(value: Any) -> ObjectId | None:
    if isinstance(value, ObjectId):
        return value
    try:
        return ObjectId(str(value))
    except (InvalidId, TypeError):
        return None


def index_name_from(exc: PyMongoDuplicateKeyError) -> str:
    """The name of the unique index that was violated (from the server error message)."""
    match = re.search(r"index: (\S+)", str(exc))
    return match.group(1) if match else ""


def contains_text(value: str) -> dict:
    """Case-insensitive 'contains' match on user input. The input is escaped, so it is never a regular expression."""
    return {"$regex": re.escape(value), "$options": "i"}


class CollectionRepository:
    def __init__(self, collection: Any) -> None:
        self._c = collection

    async def get(self, doc_id: Any) -> dict | None:
        oid = to_object_id(doc_id)
        return await self._c.find_one({"_id": oid}) if oid else None

    async def get_many(self, ids: Iterable[Any]) -> dict[ObjectId, dict]:
        oids = list({oid for oid in (to_object_id(i) for i in ids) if oid})
        if not oids:
            return {}
        docs = await self._c.find({"_id": {"$in": oids}}).to_list(length=len(oids))
        return {d["_id"]: d for d in docs}

    async def find_one(self, query: dict) -> dict | None:
        return await self._c.find_one(query)

    async def exists(self, query: dict) -> bool:
        return await self._c.find_one(query) is not None

    async def count(self, query: dict) -> int:
        return await self._c.count_documents(query)

    async def list(self, query: dict, sort: list[tuple[str, int]], skip: int, limit: int) -> tuple[list[dict], int]:
        total = await self._c.count_documents(query)
        cursor = self._c.find(query).sort(sort + [("_id", 1)]).skip(skip).limit(limit)
        return await cursor.to_list(length=limit), total

    async def insert(self, doc: dict) -> dict:
        try:
            result = await self._c.insert_one(dict(doc))
        except PyMongoDuplicateKeyError as exc:
            raise DuplicateKeyError(index_name_from(exc)) from None
        stored = dict(doc)
        stored["_id"] = result.inserted_id
        return stored

    async def find(self, query: dict, sort: list[tuple[str, int]] | None = None, limit: int = 0) -> list[dict]:
        cursor = self._c.find(query)
        if sort:
            cursor = cursor.sort(sort + [("_id", 1)])
        if limit:
            cursor = cursor.limit(limit)
        return await cursor.to_list(length=limit or None)

    async def aggregate(self, pipeline: list[dict]) -> list[dict]:
        cursor = await self._c.aggregate(pipeline)
        return [row async for row in cursor]

    async def bulk_upsert(self, operations: list[tuple[dict, dict]]) -> dict[str, int]:
        """One round trip for many `(filter, update)` upserts (an attendance sheet, a marks grid)."""
        if not operations:
            return {"matched": 0, "modified": 0, "upserted": 0}
        try:
            result = await self._c.bulk_write([UpdateOne(f, u, upsert=True) for f, u in operations], ordered=True)
        except BulkWriteError as exc:
            first = (exc.details.get("writeErrors") or [{}])[0]
            if first.get("code") == 11000:
                match = re.search(r"index: (\S+)", first.get("errmsg", ""))
                raise DuplicateKeyError(match.group(1) if match else "") from None
            raise
        except PyMongoDuplicateKeyError as exc:
            raise DuplicateKeyError(index_name_from(exc)) from None
        return {"matched": result.matched_count, "modified": result.modified_count, "upserted": result.upserted_count}

    async def update_where(self, query: dict, update: dict) -> int:
        """Raw update_one with any update document ($set, $inc, $push ...). Returns the number matched."""
        try:
            result = await self._c.update_one(query, update)
        except PyMongoDuplicateKeyError as exc:
            raise DuplicateKeyError(index_name_from(exc)) from None
        return result.matched_count

    async def update(self, doc_id: Any, set_fields: dict | None = None, unset_fields: Iterable[str] = (),
                     where: dict | None = None) -> bool:
        oid = to_object_id(doc_id)
        if oid is None:
            return False
        update: dict[str, Any] = {}
        if set_fields:
            update["$set"] = set_fields
        unset = {f: "" for f in unset_fields}
        if unset:
            update["$unset"] = unset
        if not update:
            return await self.exists({"_id": oid, **(where or {})})
        try:
            result = await self._c.update_one({"_id": oid, **(where or {})}, update)
        except PyMongoDuplicateKeyError as exc:
            raise DuplicateKeyError(index_name_from(exc)) from None
        return result.matched_count == 1
