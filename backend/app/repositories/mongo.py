"""MongoDB implementations of the authentication repositories (PyMongo async)."""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Iterable

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError as PyMongoDuplicateKeyError

from app.repositories.base import (
    AuditRepository,
    DuplicateKeyError,
    RevokedTokensRepository,
    StudentsRepository,
    UsersRepository,
)


def to_object_id(value: Any) -> ObjectId | None:
    if isinstance(value, ObjectId):
        return value
    try:
        return ObjectId(str(value))
    except (InvalidId, TypeError):
        return None


class MongoUsersRepository(UsersRepository):
    def __init__(self, db: Any) -> None:
        self._c = db["users"]

    async def create(self, doc: dict) -> dict:
        try:
            result = await self._c.insert_one(dict(doc))
        except PyMongoDuplicateKeyError:
            raise DuplicateKeyError("users.email") from None
        stored = dict(doc)
        stored["_id"] = result.inserted_id
        return stored

    async def get(self, user_id: str) -> dict | None:
        oid = to_object_id(user_id)
        return await self._c.find_one({"_id": oid}) if oid else None

    async def get_by_email(self, email: str) -> dict | None:
        return await self._c.find_one({"email": email})

    async def get_by_reset_token_hash(self, token_hash: str) -> dict | None:
        return await self._c.find_one({"password_reset.token_hash": token_hash})

    async def get_by_verification_token_hash(self, token_hash: str) -> dict | None:
        return await self._c.find_one({"email_verification.token_hash": token_hash})

    async def update(self, user_id, set_fields=None, unset_fields: Iterable[str] = (), where=None) -> bool:
        oid = to_object_id(user_id)
        if oid is None:
            return False
        update: dict[str, Any] = {}
        if set_fields:
            update["$set"] = set_fields
        unset = {f: "" for f in unset_fields}
        if unset:
            update["$unset"] = unset
        if not update:
            return True
        query = {"_id": oid, **(where or {})}
        result = await self._c.update_one(query, update)
        return result.matched_count == 1

    async def increment_failed_logins(self, user_id: str) -> int:
        oid = to_object_id(user_id)
        doc = await self._c.find_one_and_update(
            {"_id": oid}, {"$inc": {"failed_login_count": 1}}, return_document=ReturnDocument.AFTER
        )
        return int(doc.get("failed_login_count", 0)) if doc else 0

    async def list(self, *, role, status, q, skip, limit):
        query: dict[str, Any] = {}
        if role:
            query["role"] = role
        if status:
            query["account_status"] = status
        if q:
            pattern = {"$regex": re.escape(q), "$options": "i"}  # escaped: user input is never a regex
            query["$or"] = [{"full_name": pattern}, {"email": pattern}]
        total = await self._c.count_documents(query)
        cursor = self._c.find(query).sort([("created_at", -1), ("_id", -1)]).skip(skip).limit(limit)
        return await cursor.to_list(length=limit), total

    async def count_active_admins(self, exclude_id: str | None = None) -> int:
        query: dict[str, Any] = {"role": "admin", "account_status": "active"}
        oid = to_object_id(exclude_id) if exclude_id else None
        if oid:
            query["_id"] = {"$ne": oid}
        return await self._c.count_documents(query)


class MongoStudentsRepository(StudentsRepository):
    def __init__(self, db: Any) -> None:
        self._c = db["students"]

    async def find_for_registration(self, student_code: str, email: str) -> dict | None:
        return await self._c.find_one(
            {"student_code": student_code, "email": email, "status": "active", "user_id": None}  # None matches null or missing
        )

    async def link_user(self, student_id: Any, user_id: Any) -> bool:
        result = await self._c.update_one({"_id": student_id, "user_id": None}, {"$set": {"user_id": user_id}})
        return result.modified_count == 1

    async def unlink_user(self, student_id: Any, user_id: Any) -> None:
        await self._c.update_one({"_id": student_id, "user_id": user_id}, {"$set": {"user_id": None}})

    async def get_by_user_id(self, user_id: str) -> dict | None:
        oid = to_object_id(user_id)
        return await self._c.find_one({"user_id": oid}) if oid else None


class MongoRevokedTokensRepository(RevokedTokensRepository):
    def __init__(self, db: Any) -> None:
        self._c = db["revoked_tokens"]

    async def revoke(self, jti: str, user_id: str, expires_at: datetime, reason: str, revoked_at: datetime) -> None:
        await self._c.update_one(
            {"jti": jti},
            {"$setOnInsert": {"jti": jti, "user_id": user_id, "expires_at": expires_at, "reason": reason, "revoked_at": revoked_at}},
            upsert=True,
        )

    async def is_revoked(self, jti: str) -> bool:
        return await self._c.find_one({"jti": jti}, {"_id": 1}) is not None


class MongoAuditRepository(AuditRepository):
    def __init__(self, db: Any) -> None:
        self._c = db["audit_logs"]

    async def add(self, entry: dict) -> None:
        await self._c.insert_one(dict(entry))
