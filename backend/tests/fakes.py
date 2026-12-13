"""In-memory implementations of the repository interfaces, plus test doubles for time and email.

The same contract tests (tests/test_repository_contract.py) run against these and, when explicitly enabled,
against a real MongoDB throwaway database, so the fakes cannot drift from the real behaviour.
"""
from __future__ import annotations

import copy
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Iterable

from bson import ObjectId

from app.repositories.base import (
    AuditRepository,
    DuplicateKeyError,
    RevokedTokensRepository,
    StudentsRepository,
    UsersRepository,
)
from app.repositories.container import Repositories
from app.utils.emailer import EmailBackend, EmailMessage


def _get_path(doc: dict, path: str) -> Any:
    cur: Any = doc
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def _set_path(doc: dict, path: str, value: Any) -> None:
    parts = path.split(".")
    cur = doc
    for part in parts[:-1]:
        cur = cur.setdefault(part, {})
    cur[parts[-1]] = value


def _unset_path(doc: dict, path: str) -> None:
    parts = path.split(".")
    cur: Any = doc
    for part in parts[:-1]:
        cur = cur.get(part) if isinstance(cur, dict) else None
        if cur is None:
            return
    if isinstance(cur, dict):
        cur.pop(parts[-1], None)


def _oid(value: Any) -> ObjectId | None:
    if isinstance(value, ObjectId):
        return value
    try:
        return ObjectId(str(value))
    except Exception:  # noqa: BLE001
        return None


class MemoryUsersRepository(UsersRepository):
    def __init__(self) -> None:
        self.docs: dict[ObjectId, dict] = {}

    async def create(self, doc: dict) -> dict:
        if any(d["email"] == doc["email"] for d in self.docs.values()):
            raise DuplicateKeyError("users.email")
        stored = copy.deepcopy(doc)
        stored["_id"] = ObjectId()
        self.docs[stored["_id"]] = stored
        return copy.deepcopy(stored)

    async def get(self, user_id: str) -> dict | None:
        oid = _oid(user_id)
        return copy.deepcopy(self.docs.get(oid)) if oid else None

    async def get_by_email(self, email: str) -> dict | None:
        return next((copy.deepcopy(d) for d in self.docs.values() if d["email"] == email), None)

    async def get_by_reset_token_hash(self, token_hash: str) -> dict | None:
        return next((copy.deepcopy(d) for d in self.docs.values() if _get_path(d, "password_reset.token_hash") == token_hash), None)

    async def get_by_verification_token_hash(self, token_hash: str) -> dict | None:
        return next((copy.deepcopy(d) for d in self.docs.values() if _get_path(d, "email_verification.token_hash") == token_hash), None)

    async def update(self, user_id, set_fields=None, unset_fields: Iterable[str] = (), where=None) -> bool:
        oid = _oid(user_id)
        doc = self.docs.get(oid) if oid else None
        if doc is None:
            return False
        for path, expected in (where or {}).items():
            if _get_path(doc, path) != expected:
                return False
        for path, value in (set_fields or {}).items():
            _set_path(doc, path, copy.deepcopy(value))
        for path in unset_fields:
            _unset_path(doc, path)
        return True

    async def increment_failed_logins(self, user_id: str) -> int:
        doc = self.docs.get(_oid(user_id))
        if doc is None:
            return 0
        doc["failed_login_count"] = int(doc.get("failed_login_count", 0)) + 1
        return doc["failed_login_count"]

    async def list(self, *, role, status, q, skip, limit):
        items = list(self.docs.values())
        if role:
            items = [d for d in items if d["role"] == role]
        if status:
            items = [d for d in items if d["account_status"] == status]
        if q:
            pattern = re.compile(re.escape(q), re.IGNORECASE)
            items = [d for d in items if pattern.search(d["full_name"]) or pattern.search(d["email"])]
        items.sort(key=lambda d: (d.get("created_at") or datetime.min.replace(tzinfo=timezone.utc), str(d["_id"])), reverse=True)
        return [copy.deepcopy(d) for d in items[skip : skip + limit]], len(items)

    async def count_active_admins(self, exclude_id: str | None = None) -> int:
        exclude = _oid(exclude_id) if exclude_id else None
        return sum(1 for d in self.docs.values() if d["role"] == "admin" and d["account_status"] == "active" and d["_id"] != exclude)

    async def get_many(self, ids) -> dict:
        wanted = {o for o in (_oid(i) for i in ids) if o}
        return {k: copy.deepcopy(v) for k, v in self.docs.items() if k in wanted}


class MemoryStudentsRepository(StudentsRepository):
    """Phase 3 authentication view of the students collection. `docs` is the SAME dict the Phase 5 student records
    repository reads and writes (the in-memory `students` collection), so both always see the same students."""

    def __init__(self, docs: dict | None = None) -> None:
        self.docs: dict[ObjectId, dict] = docs if docs is not None else {}

    def add(self, *, student_code: str, email: str, full_name: str = "Test Student", status: str = "active", user_id=None) -> dict:
        doc = {"_id": ObjectId(), "student_code": student_code, "email": email, "full_name": full_name, "status": status, "user_id": user_id}
        self.docs[doc["_id"]] = doc
        return copy.deepcopy(doc)

    async def find_for_registration(self, student_code: str, email: str) -> dict | None:
        for d in self.docs.values():
            if d["student_code"] == student_code and d["email"] == email and d["status"] == "active" and d.get("user_id") is None:
                return copy.deepcopy(d)
        return None

    async def link_user(self, student_id, user_id) -> bool:
        doc = self.docs.get(student_id)
        if doc is None or doc.get("user_id") is not None:
            return False
        doc["user_id"] = user_id
        return True

    async def unlink_user(self, student_id, user_id) -> None:
        doc = self.docs.get(student_id)
        if doc is not None and doc.get("user_id") == user_id:
            doc["user_id"] = None

    async def get_by_user_id(self, user_id: str) -> dict | None:
        oid = _oid(user_id)
        return next((copy.deepcopy(d) for d in self.docs.values() if d.get("user_id") == oid), None)

    async def count_by_class(self, class_ids) -> dict:
        wanted = {o for o in (_oid(i) for i in class_ids) if o}
        counts: dict = {}
        for d in self.docs.values():
            if d.get("class_id") in wanted and d.get("status") == "active":
                counts[d["class_id"]] = counts.get(d["class_id"], 0) + 1
        return counts


class MemoryRevokedTokensRepository(RevokedTokensRepository):
    def __init__(self) -> None:
        self.docs: dict[str, dict] = {}
        self.fail = False  # when True every lookup raises, to test fail-closed behaviour

    async def revoke(self, jti, user_id, expires_at, reason, revoked_at) -> None:
        if self.fail:
            raise RuntimeError("database unavailable")
        self.docs.setdefault(jti, {"jti": jti, "user_id": user_id, "expires_at": expires_at, "reason": reason, "revoked_at": revoked_at})

    async def is_revoked(self, jti: str) -> bool:
        if self.fail:
            raise RuntimeError("database unavailable")
        return jti in self.docs


class MemoryAuditRepository(AuditRepository):
    def __init__(self) -> None:
        self.entries: list[dict] = []

    async def add(self, entry: dict) -> None:
        import bson

        stored = copy.deepcopy(entry)
        stored.setdefault("_id", ObjectId())
        bson.encode(stored)  # the real collection would refuse what BSON cannot encode
        self.entries.append(stored)

    async def list(self, *, action, actor_id, entity, entity_id, date_from, date_to, skip, limit):
        from app.repositories.mongo import audit_query
        from tests.memory_db import matches

        query = audit_query(action=action, actor_id=actor_id, entity=entity, entity_id=entity_id,
                            date_from=date_from, date_to=date_to)
        found = [e for e in self.entries if matches(e, query)]
        found.sort(key=lambda e: (e["created_at"], str(e["_id"])), reverse=True)
        return [copy.deepcopy(e) for e in found[skip : skip + limit]], len(found)

    async def recent(self, query: dict, limit: int) -> list[dict]:
        from tests.memory_db import matches

        found = sorted((e for e in self.entries if matches(e, query)), key=lambda e: (e["created_at"], str(e["_id"])), reverse=True)
        return [copy.deepcopy(e) for e in found[:limit]]


def build_memory_repositories() -> Repositories:
    from app.repositories.container import build_academic_repositories
    from tests.memory_db import MemoryDatabase

    db = MemoryDatabase()
    repos = Repositories(
        users=MemoryUsersRepository(),
        students=MemoryStudentsRepository(db["students"].docs),
        revoked_tokens=MemoryRevokedTokensRepository(),
        audit=MemoryAuditRepository(),
        **build_academic_repositories(db),
    )
    repos.memory_db = db  # type: ignore[attr-defined]  (tests inspect stored documents directly)
    return repos


class FakeClock:
    """Starts at the real current time and only moves when told to."""

    def __init__(self) -> None:
        self._now = datetime.now(timezone.utc).replace(microsecond=0)

    def __call__(self) -> datetime:
        return self._now

    def advance(self, **kwargs) -> None:
        self._now += timedelta(**kwargs)


class RecordingEmailBackend(EmailBackend):
    """Captures messages instead of sending. `mode` says log_only, as the real log backend does."""

    mode = "log_only"

    def __init__(self) -> None:
        self.sent: list[EmailMessage] = []
        self.fail_with: Exception | None = None

    async def send(self, message: EmailMessage) -> None:
        if self.fail_with:
            raise self.fail_with
        self.sent.append(message)

    def last_token(self) -> str:
        """The one-time token from the link in the most recent email."""
        match = re.search(r"token=([A-Za-z0-9_\-%]+)", self.sent[-1].body_text)
        assert match, "no token link in the last email"
        return match.group(1)
