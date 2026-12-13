"""Phase 5 repository contract: the same aggregation pipelines, bulk upserts and validators against the in-memory
database (always) and a real MongoDB throwaway database (opt-in: EDUAI_RUN_MONGO_TESTS=1). The database name is
eduai_test_<random>; it is dropped afterwards and the real database is never touched."""
from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone

import pytest
from bson import ObjectId

from app.repositories.base import DuplicateKeyError
from app.repositories.container import build_academic_repositories
from tests.memory_db import MemoryDatabase

NOW = datetime(2026, 11, 18, 10, tzinfo=timezone.utc)
D = lambda y, m, d: datetime(y, m, d, tzinfo=timezone.utc)  # noqa: E731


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


IDS = {k: ObjectId() for k in ("s1", "s2", "subA", "subB", "cls", "term", "term2", "teacher", "dep")}


def att(student, subject, day, status, term="term"):
    return ({"student_id": IDS[student], "subject_id": IDS[subject], "date": day},
            {"$set": {"status": status, "class_id": IDS["cls"], "term_id": IDS[term], "recorded_by": IDS["teacher"], "recorded_at": NOW}})


def student_doc(code, email, **extra):
    return {"student_code": code, "full_name": "Test Student", "email": email, "department_id": IDS["dep"], "class_id": IDS["cls"],
            "program": "B.Tech", "semester": 5, "enrollment_date": D(2026, 8, 1), "status": "active", "user_id": None,
            "created_at": NOW, "updated_at": NOW, **extra}


async def test_attendance_bulk_upsert_and_status_counts(env):
    repo = env["repos"]["attendance"]
    ops = [att("s1", "subA", D(2026, 11, 2), "present"), att("s1", "subA", D(2026, 11, 3), "absent"),
           att("s1", "subB", D(2026, 10, 30), "leave"), att("s2", "subA", D(2026, 11, 2), "present")]
    result = await repo.bulk_upsert(ops)
    assert result["upserted"] == 4
    again = await repo.bulk_upsert([att("s1", "subA", D(2026, 11, 3), "present")])
    assert again == {"matched": 1, "modified": 1, "upserted": 0}
    assert await repo.count({}) == 4
    rows = await repo.status_counts({"student_id": IDS["s1"]}, ("subject_id",))
    got = sorted((r["subject_id"] == IDS["subA"], r["status"], r["n"]) for r in rows)
    assert got == [(False, "leave", 1), (True, "present", 2)]
    overall = await repo.status_counts({"student_id": {"$in": [IDS["s1"], IDS["s2"]]}}, ("student_id",))
    assert sum(r["n"] for r in overall) == 4
    months = sorted((r["month"], r["status"], r["n"]) for r in await repo.monthly_counts({"student_id": IDS["s1"]}))
    assert months == [("2026-10", "leave", 1), ("2026-11", "present", 2)]


async def test_attendance_unique_per_student_subject_day(env):
    repo = env["repos"]["attendance"]
    f, u = att("s1", "subA", D(2026, 11, 2), "present")
    await repo.insert({**f, **u["$set"]})
    with pytest.raises(DuplicateKeyError) as info:
        await repo.insert({**f, **u["$set"], "status": "absent"})
    assert info.value.index == "uq_attendance_student_subject_date"


async def test_assignment_score_stats(env):
    repo = env["repos"]["assignments"]
    base = {"class_id": IDS["cls"], "subject_id": IDS["subA"], "term_id": IDS["term"], "deadline": NOW, "created_by": IDS["teacher"],
            "created_at": NOW, "updated_at": NOW, "description": None}
    a = await repo.insert({**base, "title": "Lab", "maximum_marks": 20, "scores": [
        {"student_id": IDS["s1"], "marks_obtained": 10, "submitted_at": None, "graded_by": IDS["teacher"], "graded_at": NOW},
        {"student_id": IDS["s2"], "marks_obtained": 20, "submitted_at": NOW, "graded_by": IDS["teacher"], "graded_at": NOW}]})
    b = await repo.insert({**base, "title": "Empty", "maximum_marks": 10, "scores": []})
    stats = await repo.score_stats([a["_id"], b["_id"]])
    assert stats[a["_id"]]["scored"] == 2 and round(stats[a["_id"]]["avg_pct"], 6) == 75.0 and b["_id"] not in stats
    found = await repo.find({"scores.student_id": IDS["s2"]})
    assert [d["_id"] for d in found] == [a["_id"]]
    assert await repo.update_where({"_id": a["_id"], "updated_at": D(2000, 1, 1)}, {"$set": {"title": "x"}}) == 0


async def test_exam_sessions_and_averages(env):
    repo = env["repos"]["academic_records"]
    base = {"subject_id": IDS["subA"], "class_id": IDS["cls"], "term_id": IDS["term"], "semester": 5, "academic_year": "2026-27",
            "recorded_by": IDS["teacher"], "recorded_at": NOW}
    ops = [({"student_id": IDS["s1"], "exam_group_id": "g1" * 8}, {"$set": {**base, "exam_type": "quiz", "exam_title": "Quiz 1",
                                                                              "exam_date": D(2026, 10, 1), "total_marks": 10, "marks_obtained": 8}}),
           ({"student_id": IDS["s2"], "exam_group_id": "g1" * 8}, {"$set": {**base, "exam_type": "quiz", "exam_title": "Quiz 1",
                                                                              "exam_date": D(2026, 10, 1), "total_marks": 10, "marks_obtained": 6}}),
           ({"student_id": IDS["s1"], "exam_group_id": "g2" * 8}, {"$set": {**base, "exam_type": "final", "exam_title": "Final",
                                                                              "exam_date": D(2026, 11, 17), "total_marks": 100, "marks_obtained": 50}})]
    await repo.bulk_upsert(ops)
    sessions = await repo.exam_sessions({"class_id": IDS["cls"]})
    assert [(s["_id"], s["recorded"], round(s["avg_pct"], 6), s["exam_title"]) for s in sessions] == [
        ("g2" * 8, 1, 50.0, "Final"), ("g1" * 8, 2, 70.0, "Quiz 1")]
    per_student = await repo.average_pct({"student_id": {"$in": [IDS["s1"], IDS["s2"]]}}, "student_id")
    assert round(per_student[IDS["s1"]]["avg_pct"], 6) == 65.0 and per_student[IDS["s2"]]["n"] == 1
    doc = await repo.find_one({"student_id": IDS["s1"], "exam_group_id": "g1" * 8})
    with pytest.raises(DuplicateKeyError):
        await repo.insert({k: v for k, v in doc.items() if k != "_id"})


async def test_student_codes_and_rosters(env):
    repo = env["repos"]["student_records"]
    assert await repo.last_code(2026) is None
    await repo.insert(student_doc("STU-2026-0009", "a@x.test"))
    await repo.insert(student_doc("STU-2026-0010", "b@x.test", status="inactive"))
    await repo.insert(student_doc("STU-2025-0999", "c@x.test"))
    assert await repo.last_code(2026) == "STU-2026-0010"
    assert {s["student_code"] for s in await repo.roster(IDS["cls"])} == {"STU-2026-0009", "STU-2025-0999"}  # active only
    assert len(await repo.roster(IDS["cls"], status=None)) == 3
    with pytest.raises(DuplicateKeyError) as info:
        await repo.insert(student_doc("STU-2026-0011", "a@x.test"))
    assert info.value.index == "uq_students_email"
    # several unlinked students (user_id null) do not collide on the partial unique index
    await repo.insert(student_doc("STU-2026-0012", "d@x.test"))


async def test_engagement_unique_period_and_revision_increment(env):
    repo = env["repos"]["engagement"]
    key = {"student_id": IDS["s1"], "metric": "study_hours_per_week", "period_start": D(2026, 11, 16), "class_id": None, "subject_id": None}
    doc = {**key, "value": 10.0, "period_end": D(2026, 11, 22), "term_id": IDS["term"], "source": "student_self_report",
           "recorded_by": IDS["teacher"], "recorded_at": NOW, "updated_at": NOW, "revision": 1}
    stored = await repo.insert(doc)
    with pytest.raises(DuplicateKeyError) as info:
        await repo.insert({**doc})
    assert info.value.index == "uq_engagement_period"
    assert await repo.update_where({"_id": stored["_id"], "revision": 1}, {"$set": {"value": 12.0}, "$inc": {"revision": 1}}) == 1
    assert await repo.update_where({"_id": stored["_id"], "revision": 1}, {"$set": {"value": 13.0}, "$inc": {"revision": 1}}) == 0
    assert (await repo.get(stored["_id"]))["revision"] == 2


@pytest.mark.mongo
async def test_phase5_validators_reject_bad_documents(env):
    if env["name"] != "mongo":
        pytest.skip("real MongoDB only")
    from pymongo.errors import WriteError

    db = env["db"]
    bad = {
        "students": student_doc("BAD-CODE", "x@x.test"),
        "attendance": {"student_id": IDS["s1"], "class_id": IDS["cls"], "subject_id": IDS["subA"], "term_id": IDS["term"],
                       "date": NOW, "status": "late", "recorded_by": IDS["teacher"], "recorded_at": NOW},
        "academic_records": {"student_id": IDS["s1"], "subject_id": IDS["subA"], "class_id": IDS["cls"], "term_id": IDS["term"],
                             "semester": 5, "academic_year": "2026-27", "exam_type": "oral", "exam_title": "x1", "exam_date": NOW,
                             "exam_group_id": "g" * 32, "marks_obtained": 1, "total_marks": 10, "recorded_by": IDS["teacher"], "recorded_at": NOW},
        "student_engagement": {"student_id": IDS["s1"], "metric": "study_hours_per_week", "value": 5, "period_start": NOW, "period_end": NOW,
                               "term_id": IDS["term"], "source": "guess", "recorded_by": IDS["teacher"], "recorded_at": NOW,
                               "updated_at": NOW, "revision": 1},
        "assignments": {"title": "x1", "class_id": IDS["cls"], "subject_id": IDS["subA"], "term_id": IDS["term"], "maximum_marks": 0,
                        "deadline": NOW, "scores": [], "created_by": IDS["teacher"], "created_at": NOW, "updated_at": NOW},
    }
    for collection, doc in bad.items():
        with pytest.raises(WriteError):
            await db[collection].insert_one(doc)
