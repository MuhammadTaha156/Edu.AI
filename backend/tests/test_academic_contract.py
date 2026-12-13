"""Schema definition checks and repository contract tests for the Phase 4 collections.

Contract tests run against the in-memory collections (always) and against a real MongoDB throwaway database
(opt-in, never DB_NAME):  $env:EDUAI_RUN_MONGO_TESTS = "1"; python -m pytest tests/test_academic_contract.py
"""
from __future__ import annotations

import asyncio
import os
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from bson import ObjectId

from app.db.indexes import ALL_INDEXES, COLLECTIONS, VALIDATORS
from app.repositories.base import DuplicateKeyError
from app.repositories.container import build_academic_repositories
from app.services.settings_service import DEFAULT_SETTINGS
from tests.memory_db import MemoryDatabase

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)
D = lambda y, m, d: datetime(y, m, d, tzinfo=timezone.utc)  # noqa: E731


# ============================================================================ static schema checks
def test_exactly_the_sixteen_approved_collections():
    assert set(COLLECTIONS) == {
        "users", "students", "classes", "academic_records", "attendance", "assignments", "predictions", "interventions",
        "departments", "subjects", "academic_terms", "student_engagement", "notifications", "audit_logs",
        "system_settings", "revoked_tokens",
    }


def test_every_index_named_in_section_9_is_defined():
    names = {c: {m.document["name"] for m in models} for c, models in ALL_INDEXES.items()}
    expected = {
        "users": {"uq_users_email", "ix_users_role_status", "uq_users_reset_token", "uq_users_verification_token"},
        "students": {"uq_students_code", "uq_students_email", "uq_students_user_id", "ix_students_class_status",
                     "ix_students_department_semester", "tx_students_name_code"},
        "departments": {"uq_departments_name", "uq_departments_code"},
        "subjects": {"uq_subjects_code", "ix_subjects_department"},
        "academic_terms": {"uq_terms_year_term", "uq_terms_single_current"},
        "classes": {"uq_classes_name_section_year", "ix_classes_teachers", "ix_classes_department"},
        "attendance": {"uq_attendance_student_subject_date", "ix_attendance_class_subject_date", "ix_attendance_student_term"},
        "assignments": {"ix_assignments_class_deadline", "ix_assignments_subject", "ix_assignments_score_student"},
        "academic_records": {"uq_records_student_exam", "ix_records_class_exam", "ix_records_student_subject_year", "ix_records_subject_year"},
        "student_engagement": {"uq_engagement_period", "ix_engagement_student_term_metric"},
        "predictions": {"ix_predictions_student_recent", "ix_predictions_risk_recent", "ix_predictions_model"},
        "interventions": {"ix_interventions_student_recent", "ix_interventions_teacher_status", "ix_interventions_follow_up"},
        "notifications": {"ix_notifications_user_unread", "ttl_notifications_180d"},
        "audit_logs": {"ix_audit_recent", "ix_audit_actor"},
        "revoked_tokens": {"uq_revoked_jti", "ttl_revoked_expires"},
    }
    for collection, required in expected.items():
        assert required <= names[collection], f"{collection} is missing {required - names[collection]}"


def test_ttl_indexes_have_the_documented_lifetimes():
    ttl = {m.document["name"]: m.document.get("expireAfterSeconds") for models in ALL_INDEXES.values() for m in models}
    assert ttl["ttl_revoked_expires"] == 0 and ttl["ttl_notifications_180d"] == 180 * 24 * 3600


def test_validators_exist_only_for_academic_collections_so_existing_auth_documents_are_never_rejected():
    assert set(VALIDATORS) == {"departments", "subjects", "academic_terms", "classes", "system_settings",
                               "students", "attendance", "assignments", "academic_records", "student_engagement"}
    assert not {"users", "revoked_tokens", "audit_logs"} & set(VALIDATORS)


def test_default_settings_satisfy_the_validator_shape():
    req = VALIDATORS["system_settings"]["$jsonSchema"]["required"]
    assert set(req) - {"_id"} <= set(DEFAULT_SETTINGS)


# ============================================================================ backends
@pytest.fixture(params=["memory", pytest.param("mongo", marks=pytest.mark.mongo)])
async def env(request):
    if request.param == "memory":
        db = MemoryDatabase()
        yield {"name": "memory", "db": db, "repos": build_academic_repositories(db)}
        return
    if os.environ.get("EDUAI_RUN_MONGO_TESTS") != "1":
        pytest.skip("set EDUAI_RUN_MONGO_TESTS=1 to run against a real MongoDB throwaway database")
    from pymongo import AsyncMongoClient

    from app.core.config import load_settings
    from app.db.indexes import ensure_schema

    settings = load_settings()
    name = f"eduai_test_{uuid.uuid4().hex[:10]}"
    assert name.startswith("eduai_test_") and name != settings.db_name
    client = AsyncMongoClient(settings.mongodb_uri.get_secret_value(), serverSelectionTimeoutMS=8000, tz_aware=True)
    db = client[name]
    try:
        await ensure_schema(db)
        yield {"name": "mongo", "db": db, "repos": build_academic_repositories(db)}
    finally:
        await client.drop_database(name)
        await client.close()


def dep_doc(name="Computer Science", code="CS", **extra):
    return {"name": name, "code": code, "status": "active", "head_user_id": None, "created_at": NOW, "updated_at": NOW, **extra}


def term_doc(year="2025-26", term="Fall", start=D(2025, 8, 1), end=D(2025, 12, 20), current=False):
    return {"academic_year": year, "term": term, "label": f"{term} {year}", "start_date": start, "end_date": end,
            "is_current": current, "created_at": NOW, "updated_at": NOW}


def class_doc(dep_id, name="CS-301", section="A", year="2025-26", teachers=(), subjects=()):
    return {"class_name": name, "section": section, "department_id": dep_id, "semester": 5, "academic_year": year,
            "teacher_ids": list(teachers), "subject_ids": list(subjects), "status": "active", "created_at": NOW, "updated_at": NOW}


# ============================================================================ contract
async def test_department_uniqueness_is_case_insensitive_for_names(env):
    deps = env["repos"]["departments"]
    await deps.insert(dep_doc())
    with pytest.raises(DuplicateKeyError) as info:
        await deps.insert(dep_doc(name="COMPUTER science", code="CSE"))
    assert info.value.index == "uq_departments_name"
    with pytest.raises(DuplicateKeyError) as info:
        await deps.insert(dep_doc(name="Cyber", code="CS"))
    assert info.value.index == "uq_departments_code"


async def test_update_reports_duplicates_and_where_is_compare_and_set(env):
    deps = env["repos"]["departments"]
    await deps.insert(dep_doc())
    other = await deps.insert(dep_doc(name="Mathematics", code="MATH"))
    with pytest.raises(DuplicateKeyError):
        await deps.update(other["_id"], set_fields={"code": "CS"})
    assert not await deps.update(other["_id"], set_fields={"name": "x"}, where={"status": "inactive"})
    assert await deps.update(other["_id"], set_fields={"name": "Maths"}, where={"status": "active"})
    assert (await deps.get(other["_id"]))["name"] == "Maths"
    assert await deps.get("bad-id") is None and not await deps.update("bad-id", set_fields={"name": "x"})


async def test_list_sort_skip_limit_count_and_get_many(env):
    deps = env["repos"]["departments"]
    ids = []
    for name, code in [("Physics", "PHY"), ("Chemistry", "CHEM"), ("Biology", "BIO"), ("Art", "ART")]:
        ids.append((await deps.insert(dep_doc(name=name, code=code)))["_id"])
    items, total = await deps.list({}, [("name", 1)], 1, 2)
    assert total == 4 and [d["name"] for d in items] == ["Biology", "Chemistry"]
    from app.repositories.collection import contains_text

    items, total = await deps.list({"$or": [{"name": contains_text("ys")}, {"code": contains_text("ys")}]}, [("name", 1)], 0, 10)
    assert [d["name"] for d in items] == ["Physics"]
    assert (await deps.list({"name": contains_text(".*")}, [("name", 1)], 0, 10))[1] == 0
    found = await deps.get_many([ids[0], str(ids[1]), "junk", ObjectId()])
    assert set(found) == {ids[0], ids[1]}


async def test_single_current_term_is_enforced_by_the_database(env):
    terms = env["repos"]["terms"]
    fall = await terms.insert(term_doc(current=True))
    with pytest.raises(DuplicateKeyError) as info:
        await terms.insert(term_doc(term="Spring", start=D(2026, 1, 10), end=D(2026, 5, 30), current=True))
    assert info.value.index == "uq_terms_single_current"
    spring = await terms.insert(term_doc(term="Spring", start=D(2026, 1, 10), end=D(2026, 5, 30)))
    await terms.make_current(spring["_id"], NOW)
    assert (await terms.current())["_id"] == spring["_id"] and (await terms.get(fall["_id"]))["is_current"] is False
    many_not_current = [term_doc(year="2027-28", term=t, start=D(2027, m, 1), end=D(2027, m, 20)) for t, m in (("Fall", 9), ("Spring", 1))]
    for doc in many_not_current:
        await terms.insert(doc)  # any number of non-current terms


async def test_term_identity_is_unique_and_overlap_query_is_inclusive(env):
    terms = env["repos"]["terms"]
    fall = await terms.insert(term_doc())
    with pytest.raises(DuplicateKeyError):
        await terms.insert(term_doc(start=D(2026, 1, 1), end=D(2026, 2, 1)))
    assert (await terms.overlapping(D(2025, 12, 20), D(2026, 1, 5)))["_id"] == fall["_id"]  # touches the last day
    assert await terms.overlapping(D(2025, 12, 21), D(2026, 1, 5)) is None
    assert await terms.overlapping(D(2025, 9, 1), D(2025, 10, 1), exclude_id=fall["_id"]) is None
    assert await terms.academic_year_exists("2025-26") and not await terms.academic_year_exists("2030-31")


async def test_classes_uniqueness_ignores_case_and_teacher_lookup_uses_the_array(env):
    classes = env["repos"]["classes"]
    dep, t1, t2 = ObjectId(), ObjectId(), ObjectId()
    c = await classes.insert(class_doc(dep, teachers=[t1]))
    with pytest.raises(DuplicateKeyError) as info:
        await classes.insert(class_doc(dep, name="cs-301", section="a"))
    assert info.value.index == "uq_classes_name_section_year"
    await classes.insert(class_doc(dep, section="B", teachers=[t1, t2]))
    await classes.insert(class_doc(dep, year="2026-27"))
    assert await classes.teaches(c["_id"], t1) and not await classes.teaches(c["_id"], t2)
    assert (await classes.list({"teacher_ids": t1}, [("section", 1)], 0, 10))[1] == 2
    assert (await classes.list({"teacher_ids": t2}, [], 0, 10))[1] == 1


async def test_settings_upsert_creates_a_complete_document_once(env):
    settings = env["repos"]["settings"]
    assert await settings.get_settings() is None
    actor = ObjectId()
    doc = await settings.save(changes={"attendance": {"threshold": 70.0, "target": 85.0}}, defaults=DEFAULT_SETTINGS, now=NOW, actor_id=actor)
    assert doc["_id"] == "global" and doc["attendance"]["threshold"] == 70.0
    assert doc["category_thresholds"] == DEFAULT_SETTINGS["category_thresholds"] and doc["updated_by"] == actor
    doc = await settings.save(changes={"category_thresholds": {"at_risk_below": 45.0, "good_from": 75.0}}, defaults=DEFAULT_SETTINGS,
                              now=NOW + timedelta(minutes=1), actor_id=actor)
    assert doc["attendance"]["threshold"] == 70.0 and doc["category_thresholds"]["at_risk_below"] == 45.0  # earlier change kept


# ============================================================================ real MongoDB only
@pytest.mark.mongo
async def test_schema_setup_is_idempotent_and_creates_all_collections(env):
    if env["name"] != "mongo":
        pytest.skip("real MongoDB only")
    from app.db.indexes import ensure_schema

    again = await ensure_schema(env["db"])  # second run
    assert again["collections_created"] == []
    names = set(await env["db"].list_collection_names())
    assert set(COLLECTIONS) <= names
    for collection, models in ALL_INDEXES.items():
        present = set((await env["db"][collection].index_information()).keys())
        assert {m.document["name"] for m in models} <= present, collection


@pytest.mark.mongo
async def test_validators_reject_malformed_documents_written_directly(env):
    if env["name"] != "mongo":
        pytest.skip("real MongoDB only")
    from pymongo.errors import WriteError

    db = env["db"]
    bad = [
        ("departments", {"name": "X", "code": "cs", "status": "active", "created_at": NOW, "updated_at": NOW}),
        ("departments", {"name": "Computer Science", "code": "CS", "status": "deleted", "created_at": NOW, "updated_at": NOW}),
        ("subjects", {"code": "CS301", "name": "DS", "department_id": "not-an-objectid", "status": "active", "created_at": NOW, "updated_at": NOW}),
        ("academic_terms", {**term_doc(), "term": "Winter"}),
        ("academic_terms", {**term_doc(), "start_date": "2025-08-01"}),
        ("classes", {**class_doc(ObjectId()), "semester": 13}),
        ("classes", {**class_doc(ObjectId()), "teacher_ids": ["abc"]}),
        ("system_settings", {"_id": "other", **DEFAULT_SETTINGS}),
        ("system_settings", {"_id": "global", "attendance": {"threshold": 1, "target": 2}}),
    ]
    for collection, doc in bad:
        with pytest.raises(WriteError):
            await db[collection].insert_one(doc)
    await db["departments"].insert_one(dep_doc())  # a well-formed document is accepted
    await db["academic_terms"].insert_one(term_doc())
    await db["classes"].insert_one(class_doc(ObjectId()))


@pytest.mark.mongo
async def test_concurrent_make_current_never_leaves_two_current_terms(env):
    if env["name"] != "mongo":
        pytest.skip("real MongoDB only")
    terms = env["repos"]["terms"]
    ids = []
    for i, (t, m) in enumerate((("Fall", 8), ("Spring", 1), ("Summer", 6))):
        year = "2025-26"
        start = D(2025 if t == "Fall" else 2026, m, 1)
        ids.append((await terms.insert(term_doc(year=year, term=t, start=start, end=start + timedelta(days=40))))["_id"])
    results = await asyncio.gather(*[terms.make_current(i, NOW) for i in ids], return_exceptions=True)
    assert all(r is None or isinstance(r, DuplicateKeyError) for r in results)
    assert await env["db"]["academic_terms"].count_documents({"is_current": True}) <= 1
