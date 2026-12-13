"""Repositories for academic records (Phase 5): students, attendance, assignments, academic records, engagement.

Statistics are MongoDB aggregation pipelines that start with `$match` on indexed fields (implementation_plan.md 9.2,
9.3). The same pipelines run against the in-memory test database (tests/memory_db.py) and, in the opt-in
contract tests, against a real MongoDB throwaway database.
"""
from __future__ import annotations

from typing import Any, Iterable

from bson import ObjectId

from app.repositories.collection import CollectionRepository, to_object_id


def _oids(values: Iterable[Any]) -> list[ObjectId]:
    return list({oid for oid in (to_object_id(v) for v in values) if oid})


class StudentRecordsRepository(CollectionRepository):
    """Student CRUD. The Phase 3 `StudentsRepository` (registration linking) works on the same collection."""

    async def last_code(self, year: int) -> str | None:
        """Highest STU-<year>-NNNN code. Four-digit numbers sort correctly as text."""
        docs = await self.find({"student_code": {"$regex": f"^STU-{year}-[0-9]{{4}}$"}}, [("student_code", -1)], limit=1)
        return docs[0]["student_code"] if docs else None

    async def class_ids_of(self, student_ids: Iterable[Any]) -> dict[ObjectId, ObjectId]:
        docs = await self.find({"_id": {"$in": _oids(student_ids)}})
        return {d["_id"]: d["class_id"] for d in docs}

    async def roster(self, class_id: ObjectId, status: str | None = "active") -> list[dict]:
        query: dict[str, Any] = {"class_id": class_id}
        if status:
            query["status"] = status
        return await self.find(query, [("full_name", 1)])


class AttendanceRepository(CollectionRepository):
    async def status_counts(self, match: dict, by: tuple[str, ...]) -> list[dict]:
        """Rows of {**group fields, status, n} for records matching `match`, grouped by `by` + status."""
        group_id = {field: f"${field}" for field in by}
        group_id["status"] = "$status"
        rows = await self.aggregate([{"$match": match}, {"$group": {"_id": group_id, "n": {"$sum": 1}}}])
        return [{**row["_id"], "n": row["n"]} for row in rows]

    async def monthly_counts(self, match: dict) -> list[dict]:
        """Rows of {month: 'YYYY-MM', status, n}. Months are derived in Python from the dates (portable)."""
        rows = await self.aggregate([{"$match": match}, {"$group": {"_id": {"date": "$date", "status": "$status"}, "n": {"$sum": 1}}}])
        out: dict[tuple[str, str], int] = {}
        for row in rows:
            key = (row["_id"]["date"].strftime("%Y-%m"), row["_id"]["status"])
            out[key] = out.get(key, 0) + row["n"]
        return [{"month": m, "status": s, "n": n} for (m, s), n in out.items()]


class AssignmentsRepository(CollectionRepository):
    async def score_stats(self, assignment_ids: Iterable[Any]) -> dict[ObjectId, dict]:
        """{assignment id: {scored, avg_pct}} from the embedded scores."""
        rows = await self.aggregate([
            {"$match": {"_id": {"$in": _oids(assignment_ids)}}},
            {"$unwind": "$scores"},
            {"$group": {"_id": "$_id", "scored": {"$sum": 1},
                        "avg_pct": {"$avg": {"$multiply": [{"$divide": ["$scores.marks_obtained", "$maximum_marks"]}, 100]}}}},
        ])
        return {r["_id"]: {"scored": r["scored"], "avg_pct": r["avg_pct"]} for r in rows}


class AcademicRecordsRepository(CollectionRepository):
    async def exam_sessions(self, match: dict) -> list[dict]:
        """One row per exam session (exam_group_id) with the number of results and the average percentage."""
        return await self.aggregate([
            {"$match": match},
            {"$group": {
                "_id": "$exam_group_id",
                "class_id": {"$first": "$class_id"}, "subject_id": {"$first": "$subject_id"}, "term_id": {"$first": "$term_id"},
                "exam_type": {"$first": "$exam_type"}, "exam_title": {"$first": "$exam_title"},
                "exam_date": {"$first": "$exam_date"}, "total_marks": {"$first": "$total_marks"},
                "semester": {"$first": "$semester"}, "academic_year": {"$first": "$academic_year"},
                "recorded": {"$sum": 1},
                "avg_pct": {"$avg": {"$multiply": [{"$divide": ["$marks_obtained", "$total_marks"]}, 100]}},
                "recorded_by": {"$first": "$recorded_by"},
            }},
            {"$sort": {"exam_date": -1, "_id": 1}},
        ])

    async def average_pct(self, match: dict, by: str) -> dict[Any, dict]:
        """{group value: {avg_pct, n}} of marks_obtained / total_marks x 100."""
        rows = await self.aggregate([
            {"$match": match},
            {"$group": {"_id": f"${by}", "n": {"$sum": 1},
                        "avg_pct": {"$avg": {"$multiply": [{"$divide": ["$marks_obtained", "$total_marks"]}, 100]}}}},
        ])
        return {r["_id"]: {"avg_pct": r["avg_pct"], "n": r["n"]} for r in rows}


class EngagementRepository(CollectionRepository):
    pass

