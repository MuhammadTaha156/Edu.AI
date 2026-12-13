"""Repository contract tests.

The same tests run against the in-memory repositories (always) and against a real MongoDB (opt-in), so the
in-memory fakes used by every other test cannot drift from the real behaviour.

Real-MongoDB run (writes to a THROWAWAY database named eduai_test_<random>, dropped afterwards; never to DB_NAME):
    $env:EDUAI_RUN_MONGO_TESTS = "1"; python -m pytest tests/test_repository_contract.py -m mongo
"""
from __future__ import annotations

import asyncio
import os
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Callable

import pytest
from bson import ObjectId

from app.repositories.base import DuplicateKeyError
from app.repositories.container import Repositories
from tests.fakes import build_memory_repositories

NOW = datetime(2026, 12, 14, 12, 0, 0, tzinfo=timezone.utc)


@dataclass
class Backend:
    name: str
    repos: Repositories
    add_student: Callable
    db: object | None = None


def user_doc(email: str, **extra) -> dict:
    return {"full_name": "Test User", "email": email, "password_hash": "$2b$04$x", "role": "teacher",
            "account_status": "active", "must_change_password": False, "failed_login_count": 0,
            "created_at": NOW, "updated_at": NOW, **extra}


@pytest.fixture(params=["memory", pytest.param("mongo", marks=pytest.mark.mongo)])
async def backend(request):
    if request.param == "memory":
        repos = build_memory_repositories()

        async def add_student(**kw):
            return repos.students.add(**kw)

        yield Backend("memory", repos, add_student)
        return

    if os.environ.get("EDUAI_RUN_MONGO_TESTS") != "1":
        pytest.skip("set EDUAI_RUN_MONGO_TESTS=1 to run against a real MongoDB throwaway database")
    from pymongo import AsyncMongoClient

    from app.core.config import load_settings
    from app.db.indexes import ensure_auth_indexes
    from app.repositories.container import build_mongo_repositories

    settings = load_settings()
    db_name = f"eduai_test_{uuid.uuid4().hex[:10]}"
    assert db_name.startswith("eduai_test_") and db_name != settings.db_name  # never touch the real database
    client = AsyncMongoClient(settings.mongodb_uri.get_secret_value(), serverSelectionTimeoutMS=8000, tz_aware=True)
    db = client[db_name]
    try:
        await ensure_auth_indexes(db)

        async def add_student(*, student_code, email, full_name="Test Student", status="active", user_id=None):
            doc = {"student_code": student_code, "email": email, "full_name": full_name, "status": status, "user_id": user_id}
            doc["_id"] = (await db["students"].insert_one(dict(doc))).inserted_id
            return doc

        yield Backend("mongo", build_mongo_repositories(db), add_student, db)
    finally:
        await client.drop_database(db_name)
        await client.close()


# ----------------------------------------------------------------- users
async def test_create_get_and_lookup(backend):
    users = backend.repos.users
    stored = await users.create(user_doc("a@example.test"))
    assert isinstance(stored["_id"], ObjectId)
    assert (await users.get(str(stored["_id"])))["email"] == "a@example.test"
    assert (await users.get_by_email("a@example.test"))["_id"] == stored["_id"]
    assert await users.get_by_email("missing@example.test") is None
    assert await users.get("not-an-object-id") is None
    assert await users.get(str(ObjectId())) is None


async def test_datetimes_round_trip_as_timezone_aware_utc(backend):
    stored = await backend.repos.users.create(user_doc("a@example.test", locked_until=NOW + timedelta(minutes=15)))
    fetched = await backend.repos.users.get(str(stored["_id"]))
    assert fetched["created_at"] == NOW and fetched["created_at"].tzinfo is not None
    assert fetched["locked_until"] == NOW + timedelta(minutes=15)


async def test_email_is_unique(backend):
    await backend.repos.users.create(user_doc("a@example.test"))
    with pytest.raises(DuplicateKeyError):
        await backend.repos.users.create(user_doc("a@example.test"))


async def test_update_set_unset_and_dotted_paths(backend):
    users = backend.repos.users
    u = await users.create(user_doc("a@example.test", email_verification={"token_hash": "h1", "attempts": 0}, temp="x"))
    uid = str(u["_id"])
    assert await users.update(uid, set_fields={"full_name": "New", "email_verification.attempts": 3}, unset_fields=["temp"])
    got = await users.get(uid)
    assert got["full_name"] == "New" and got["email_verification"] == {"token_hash": "h1", "attempts": 3} and "temp" not in got
    assert await users.update(uid, unset_fields=["email_verification"])
    assert "email_verification" not in await users.get(uid)
    assert not await users.update(str(ObjectId()), set_fields={"full_name": "x"})
    assert not await users.update("bad-id", set_fields={"full_name": "x"})


async def test_update_where_is_compare_and_set(backend):
    users = backend.repos.users
    u = await users.create(user_doc("a@example.test", password_reset={"token_hash": "abc"}))
    uid = str(u["_id"])
    assert not await users.update(uid, set_fields={"full_name": "no"}, where={"password_reset.token_hash": "different"})
    assert (await users.get(uid))["full_name"] == "Test User"
    assert await users.update(uid, set_fields={"full_name": "yes"}, unset_fields=["password_reset"], where={"password_reset.token_hash": "abc"})
    assert not await users.update(uid, set_fields={"full_name": "again"}, where={"password_reset.token_hash": "abc"})  # second use fails


async def test_token_hash_lookups(backend):
    users = backend.repos.users
    a = await users.create(user_doc("a@example.test", password_reset={"token_hash": "r1"}))
    b = await users.create(user_doc("b@example.test", email_verification={"token_hash": "v1"}))
    assert (await users.get_by_reset_token_hash("r1"))["_id"] == a["_id"]
    assert (await users.get_by_verification_token_hash("v1"))["_id"] == b["_id"]
    assert await users.get_by_reset_token_hash("nope") is None and await users.get_by_verification_token_hash("r1") is None


async def test_failed_login_counter_is_incremented_atomically(backend):
    users = backend.repos.users
    u = await users.create(user_doc("a@example.test"))
    uid = str(u["_id"])
    assert [await users.increment_failed_logins(uid) for _ in range(3)] == [1, 2, 3]
    results = await asyncio.gather(*[users.increment_failed_logins(uid) for _ in range(5)])
    assert sorted(results) == [4, 5, 6, 7, 8]


async def test_list_filters_search_pagination_and_regex_safety(backend):
    users = backend.repos.users
    for i in range(5):
        await users.create(user_doc(f"t{i}@example.test", full_name=f"Teacher {i}", created_at=NOW + timedelta(minutes=i)))
    await users.create(user_doc("s@example.test", full_name="Student One", role="student", account_status="pending_verification"))
    items, total = await users.list(role=None, status=None, q=None, skip=0, limit=4)
    assert total == 6 and len(items) == 4
    assert (await users.list(role="teacher", status=None, q=None, skip=0, limit=10))[1] == 5
    assert (await users.list(role=None, status="pending_verification", q=None, skip=0, limit=10))[1] == 1
    assert (await users.list(role=None, status=None, q="teacher 3", skip=0, limit=10))[1] == 1
    assert (await users.list(role=None, status=None, q=".*", skip=0, limit=10))[1] == 0  # not a regular expression
    page2, _ = await users.list(role=None, status=None, q=None, skip=4, limit=4)
    assert len(page2) == 2


async def test_count_active_admins(backend):
    users = backend.repos.users
    a = await users.create(user_doc("a@example.test", role="admin"))
    await users.create(user_doc("b@example.test", role="admin", account_status="inactive"))
    await users.create(user_doc("c@example.test", role="teacher"))
    assert await users.count_active_admins() == 1
    assert await users.count_active_admins(exclude_id=str(a["_id"])) == 0


# ----------------------------------------------------------------- students
async def test_find_for_registration_requires_exact_active_unlinked_match(backend):
    s = backend.repos.students
    await backend.add_student(student_code="STU-1", email="a@example.test")
    await backend.add_student(student_code="STU-2", email="b@example.test", status="inactive")
    await backend.add_student(student_code="STU-3", email="c@example.test", user_id=ObjectId())
    assert (await s.find_for_registration("STU-1", "a@example.test"))["student_code"] == "STU-1"
    assert await s.find_for_registration("STU-1", "other@example.test") is None
    assert await s.find_for_registration("STU-9", "a@example.test") is None
    assert await s.find_for_registration("STU-2", "b@example.test") is None
    assert await s.find_for_registration("STU-3", "c@example.test") is None


async def test_link_user_is_atomic_and_only_one_concurrent_link_wins(backend):
    s = backend.repos.students
    student = await backend.add_student(student_code="STU-1", email="a@example.test")
    first, second = ObjectId(), ObjectId()
    results = await asyncio.gather(s.link_user(student["_id"], first), s.link_user(student["_id"], second))
    assert sorted(results) == [False, True]
    winner = first if results[0] else second
    assert (await s.get_by_user_id(str(winner)))["student_code"] == "STU-1"
    assert await s.find_for_registration("STU-1", "a@example.test") is None


async def test_unlink_only_removes_the_given_user(backend):
    s = backend.repos.students
    student = await backend.add_student(student_code="STU-1", email="a@example.test")
    owner = ObjectId()
    assert await s.link_user(student["_id"], owner)
    await s.unlink_user(student["_id"], ObjectId())  # someone else: no effect
    assert await s.get_by_user_id(str(owner)) is not None
    await s.unlink_user(student["_id"], owner)
    assert await s.get_by_user_id(str(owner)) is None
    assert await s.find_for_registration("STU-1", "a@example.test") is not None


# ----------------------------------------------------------------- revoked tokens and audit
async def test_revoke_is_idempotent(backend):
    r = backend.repos.revoked_tokens
    assert not await r.is_revoked("jti-1")
    await r.revoke("jti-1", "u1", NOW + timedelta(hours=2), "logout", NOW)
    await r.revoke("jti-1", "u1", NOW + timedelta(hours=2), "logout", NOW)
    assert await r.is_revoked("jti-1") and not await r.is_revoked("jti-2")


async def test_audit_entries_are_stored(backend):
    await backend.repos.audit.add({"action": "x", "created_at": NOW, "meta": {}})


# ----------------------------------------------------------------- real-database only: indexes
@pytest.mark.mongo
async def test_indexes_exist_and_enforce_the_rules(backend):
    if backend.name != "mongo":
        pytest.skip("index behaviour exists only in MongoDB")
    db = backend.db
    revoked = await db["revoked_tokens"].index_information()
    assert revoked["ttl_revoked_expires"]["expireAfterSeconds"] == 0
    assert revoked["uq_revoked_jti"]["unique"] is True
    users = await db["users"].index_information()
    assert users["uq_users_email"]["unique"] is True
    assert "partialFilterExpression" in users["uq_users_reset_token"]

    # many students with user_id null/missing are allowed, two with the same real user_id are not
    await backend.add_student(student_code="STU-A", email="a@example.test")
    await backend.add_student(student_code="STU-B", email="b@example.test")
    uid = ObjectId()
    assert await backend.repos.students.link_user((await db["students"].find_one({"student_code": "STU-A"}))["_id"], uid)
    from pymongo.errors import DuplicateKeyError as MongoDup

    with pytest.raises(MongoDup):
        await db["students"].update_one({"student_code": "STU-B"}, {"$set": {"user_id": uid}})
    with pytest.raises(MongoDup):
        await backend.add_student(student_code="STU-A", email="new@example.test")  # duplicate student_code
    with pytest.raises(MongoDup):
        await backend.add_student(student_code="STU-C", email="a@example.test")  # duplicate student email

    # two accounts cannot share a verification or reset token hash
    await backend.repos.users.create(user_doc("x@example.test", password_reset={"token_hash": "same"}))
    with pytest.raises(DuplicateKeyError):
        await backend.repos.users.create(user_doc("y@example.test", password_reset={"token_hash": "same"}))
    # ...but any number of accounts may have no token at all
    await backend.repos.users.create(user_doc("z1@example.test"))
    await backend.repos.users.create(user_doc("z2@example.test"))
