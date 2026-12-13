"""Examinations and academic records (PRD FR-04; implementation_plan.md 9.1 `academic_records`, 10.6; D-18 condition 7).

There is no examinations collection (exam scheduling is not part of v1). An "exam session" is the set of records that
share one `exam_group_id`, which the server creates when results for a session are first entered.

Rules
- A teacher assigned to the class enters results, for one of the class's subjects. The term must belong to the
  class's academic year. The exam date may not be in the future and, except for `previous` (earlier examination
  marks), must fall inside the term.
- 0 <= marks_obtained <= total_marks. Each student appears once per session (unique index), must be enrolled in the
  class and active when a result is first entered.
- Results are never deleted. Changing an existing mark is a correction: allowed for an assigned teacher or an
  administrator, recorded in the audit log with the old and new value.
- Session status is derived: `completed` when every active student of the class has a result, otherwise `grading`.
"""
from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from bson import ObjectId

from app.core.clock import Clock
from app.core.errors import AppError
from app.repositories.base import DuplicateKeyError
from app.repositories.container import Repositories
from app.services.audit import AuditService
from app.services.common import date_to_datetime, datetime_to_date, invalid, jsonable, not_found, oid_or_404, ref_subject, ref_user
from app.services.metrics import category, latest_today, round1
from app.services.scope import Scope, forbidden
from app.services.settings_service import SettingsService
from app.services.students_service import ref_class, ref_student, ref_term

EXAM_TYPES = ("quiz", "midterm", "final", "previous")


class AcademicRecordsService:
    def __init__(self, *, repos: Repositories, audit: AuditService, settings: SettingsService, clock: Clock) -> None:
        self.repos = repos
        self.audit = audit
        self.settings = settings
        self.clock = clock
        self.scope = Scope(repos)

    async def _thresholds(self) -> dict:
        effective, _ = await self.settings.effective()
        return effective["category_thresholds"]

    async def _check_students(self, cls: dict, entries: list[dict], total_marks: float, existing: set[ObjectId]) -> list[ObjectId]:
        ids = [ObjectId(e["student_id"]) for e in entries]
        if len(set(ids)) != len(ids):
            raise invalid("records", "Each student can appear only once.")
        students = await self.repos.student_records.get_many(ids)
        for i, (sid, e) in enumerate(zip(ids, entries)):
            if e["marks_obtained"] > total_marks:
                raise invalid(f"records.{i}.marks_obtained", f"Marks cannot be more than {total_marks:g}.")
            if sid in existing:
                continue
            s = students.get(sid)
            if s is None or s["class_id"] != cls["_id"]:
                raise invalid(f"records.{i}.student_id", "This student is not enrolled in the class.")
            if s["status"] != "active":
                raise invalid(f"records.{i}.student_id", f"{s['full_name']} is inactive.")
        return ids

    # ================================================================== enter a session
    async def create_session(self, *, actor: dict, data: dict, ip: str) -> dict:
        cls = await self.scope.teaching_class(actor, data["class_id"])
        if cls["status"] != "active":
            raise invalid("class_id", "That class is inactive.")
        subject_oid = oid_or_404(data["subject_id"], "Subject")
        subject = await self.repos.subjects.get(subject_oid)
        if subject is None or subject_oid not in cls["subject_ids"]:
            raise invalid("subject_id", "That subject is not taught in this class.")
        if subject["status"] != "active":
            raise invalid("subject_id", "That subject is inactive.")
        term = await self.repos.terms.get(oid_or_404(data["term_id"], "Academic term"))
        if term is None:
            raise invalid("term_id", "Academic term not found.")
        if term["academic_year"] != cls["academic_year"]:
            raise invalid("term_id", f"{term['label']} is not in the class's academic year {cls['academic_year']}.")
        exam_date: date = data["exam_date"]
        if exam_date > latest_today(self.clock()):
            raise invalid("exam_date", "Results cannot be entered for a future exam date.")
        if data["exam_type"] != "previous" and not (datetime_to_date(term["start_date"]) <= exam_date <= datetime_to_date(term["end_date"])):
            raise invalid("exam_date", f"The exam date must fall within {term['label']}.")
        ids = await self._check_students(cls, data["records"], data["total_marks"], set())
        group_id = uuid.uuid4().hex
        now = self.clock()
        base = {"subject_id": subject_oid, "class_id": cls["_id"], "term_id": term["_id"], "semester": cls["semester"],
                "academic_year": cls["academic_year"], "exam_type": data["exam_type"], "exam_title": data["exam_title"],
                "exam_date": date_to_datetime(exam_date), "exam_group_id": group_id, "total_marks": data["total_marks"],
                "recorded_by": actor["_id"], "recorded_at": now}
        ops = [({"student_id": sid, "exam_group_id": group_id}, {"$set": {**base, "marks_obtained": e["marks_obtained"]}})
               for sid, e in zip(ids, data["records"])]
        try:
            await self.repos.academic_records.bulk_upsert(ops)
        except DuplicateKeyError:
            raise AppError(409, "CONFLICT", "These results conflict with existing ones. Reload and try again.") from None
        await self.audit.record("exam.create", actor=actor, entity="exam_session", entity_id=group_id, ip=ip,
                                meta={"class_id": cls["_id"], "subject_id": subject_oid, "term_id": term["_id"],
                                      "exam_type": data["exam_type"], "exam_title": data["exam_title"], "exam_date": exam_date,
                                      "total_marks": data["total_marks"], "results": len(ids)})
        return {"exam_group_id": group_id, "saved": len(ids), **(await self.session_detail(actor=actor, exam_group_id=group_id))}

    async def _session_docs(self, exam_group_id: str) -> list[dict]:
        docs = await self.repos.academic_records.find({"exam_group_id": exam_group_id})
        if not docs:
            raise not_found("Exam session")
        return docs

    async def save_session_records(self, *, actor: dict, exam_group_id: str, entries: list[dict], ip: str) -> dict:
        """Add results for students not yet recorded, and correct changed marks (each correction is audited)."""
        docs = await self._session_docs(exam_group_id)
        first = docs[0]
        cls = await self.scope.teaching_class(actor, first["class_id"])
        existing = {d["student_id"]: d for d in docs}
        ids = await self._check_students(cls, entries, first["total_marks"], set(existing))
        now = self.clock()
        base = {k: first[k] for k in ("subject_id", "class_id", "term_id", "semester", "academic_year", "exam_type", "exam_title",
                                       "exam_date", "exam_group_id", "total_marks")}
        ops, added, corrected = [], [], []
        for sid, e in zip(ids, entries):
            old = existing.get(sid)
            if old is None:
                ops.append(({"student_id": sid, "exam_group_id": exam_group_id},
                            {"$set": {**base, "marks_obtained": e["marks_obtained"], "recorded_by": actor["_id"], "recorded_at": now}}))
                added.append({"student_id": sid, "to": e["marks_obtained"]})
            elif old["marks_obtained"] != e["marks_obtained"]:
                ops.append(({"_id": old["_id"]}, {"$set": {"marks_obtained": e["marks_obtained"], "corrected_by": actor["_id"],
                                                             "corrected_at": now}}))
                corrected.append({"record_id": old["_id"], "student_id": sid, "from": old["marks_obtained"], "to": e["marks_obtained"]})
        if ops:
            await self.repos.academic_records.bulk_upsert(ops)
        if added:
            await self.audit.record("exam.results_added", actor=actor, entity="exam_session", entity_id=exam_group_id, ip=ip,
                                    meta=jsonable({"added": added}))
        for c in corrected:
            await self.audit.record("academic_record.correct", actor=actor, entity="academic_record", entity_id=c["record_id"], ip=ip,
                                    meta=jsonable({"exam_group_id": exam_group_id, "student_id": c["student_id"],
                                                   "marks_obtained": {"from": c["from"], "to": c["to"]}}))
        return {"saved": {"added": len(added), "corrected": len(corrected)},
                **(await self.session_detail(actor=actor, exam_group_id=exam_group_id))}

    async def correct(self, *, actor: dict, record_id: str, marks_obtained: float, reason: str | None, ip: str) -> dict:
        doc = await self.repos.academic_records.get(oid_or_404(record_id, "Academic record"))
        if doc is None:
            raise not_found("Academic record")
        if actor["role"] == "teacher":
            await self.scope.teaching_class(actor, doc["class_id"])
        elif actor["role"] != "admin":
            raise forbidden()
        if marks_obtained > doc["total_marks"]:
            raise invalid("marks_obtained", f"Marks cannot be more than {doc['total_marks']:g}.")
        if marks_obtained != doc["marks_obtained"]:
            now = self.clock()
            await self.repos.academic_records.update(doc["_id"], set_fields={"marks_obtained": marks_obtained,
                                                                              "corrected_by": actor["_id"], "corrected_at": now})
            await self.audit.record("academic_record.correct", actor=actor, entity="academic_record", entity_id=doc["_id"], ip=ip,
                                    meta=jsonable({"exam_group_id": doc["exam_group_id"], "student_id": doc["student_id"],
                                                   "marks_obtained": {"from": doc["marks_obtained"], "to": marks_obtained},
                                                   "reason": reason}))
        return (await self.record_views([await self.repos.academic_records.get(doc["_id"])]))[0]

    # ================================================================== reading
    async def record_views(self, docs: list[dict]) -> list[dict]:
        thresholds = await self._thresholds()
        students = await self.repos.student_records.get_many([d["student_id"] for d in docs])
        subjects = await self.repos.subjects.get_many([d["subject_id"] for d in docs])
        classes = await self.repos.classes.get_many([d["class_id"] for d in docs])
        terms = await self.repos.terms.get_many([d["term_id"] for d in docs])
        out = []
        for d in docs:
            pct = round1(d["marks_obtained"] / d["total_marks"] * 100)
            out.append({"id": str(d["_id"]), "student": ref_student(students.get(d["student_id"])),
                        "subject": ref_subject(subjects.get(d["subject_id"])), "class": ref_class(classes.get(d["class_id"])),
                        "term": ref_term(terms.get(d["term_id"])), "semester": d["semester"], "academic_year": d["academic_year"],
                        "exam_type": d["exam_type"], "exam_title": d["exam_title"], "exam_date": datetime_to_date(d["exam_date"]),
                        "exam_group_id": d["exam_group_id"], "marks_obtained": d["marks_obtained"], "total_marks": d["total_marks"],
                        "pct": pct, "category": category(pct, thresholds), "recorded_at": d["recorded_at"],
                        "corrected_at": d.get("corrected_at")})
        return out

    async def _scoped_query(self, actor: dict, class_id, subject_id, term_id, exam_type) -> dict:
        query: dict[str, Any] = dict(await self.scope.class_filter(actor))
        if class_id:
            query["class_id"] = (await self.scope.get_class(actor, class_id))["_id"]
        if subject_id:
            query["subject_id"] = oid_or_404(subject_id, "Subject")
        if term_id:
            query["term_id"] = oid_or_404(term_id, "Academic term")
        if exam_type:
            query["exam_type"] = exam_type
        return query

    async def sessions(self, *, actor: dict, class_id: str | None, subject_id: str | None, term_id: str | None,
                       exam_type: str | None, skip: int, limit: int) -> tuple[list[dict], int]:
        rows = await self.repos.academic_records.exam_sessions(await self._scoped_query(actor, class_id, subject_id, term_id, exam_type))
        return await self.session_views(rows[skip: skip + limit]), len(rows)

    async def session_views(self, rows: list[dict]) -> list[dict]:
        classes = await self.repos.classes.get_many([r["class_id"] for r in rows])
        subjects = await self.repos.subjects.get_many([r["subject_id"] for r in rows])
        terms = await self.repos.terms.get_many([r["term_id"] for r in rows])
        recorders = await self.repos.users.get_many([r["recorded_by"] for r in rows])
        counts = await self.repos.students.count_by_class([r["class_id"] for r in rows])
        out = []
        for r in rows:
            roster = counts.get(r["class_id"], 0)
            out.append({"exam_group_id": r["_id"], "class": ref_class(classes.get(r["class_id"])),
                        "subject": ref_subject(subjects.get(r["subject_id"])), "term": ref_term(terms.get(r["term_id"])),
                        "exam_type": r["exam_type"], "exam_title": r["exam_title"], "exam_date": datetime_to_date(r["exam_date"]),
                        "total_marks": r["total_marks"], "semester": r["semester"], "academic_year": r["academic_year"],
                        "recorded": r["recorded"], "roster_size": roster, "avg_pct": round1(r["avg_pct"]),
                        "status": "completed" if r["recorded"] >= roster else "grading",
                        "recorded_by": ref_user(recorders.get(r["recorded_by"]))})
        return out

    async def session_detail(self, *, actor: dict, exam_group_id: str) -> dict:
        docs = await self._session_docs(exam_group_id)
        if actor["role"] == "teacher":
            await self.scope.get_class(actor, docs[0]["class_id"])
        elif actor["role"] != "admin":
            raise forbidden()
        rows = await self.repos.academic_records.exam_sessions({"exam_group_id": exam_group_id})
        view = (await self.session_views(rows))[0]
        records = {d["student_id"]: v for d, v in zip(docs, await self.record_views(docs))}
        roster = await self.repos.student_records.roster(docs[0]["class_id"])
        roster_ids = {s["_id"] for s in roster}
        others = list((await self.repos.student_records.get_many([sid for sid in records if sid not in roster_ids])).values())
        items = []
        for s in roster + others:
            r = records.get(s["_id"])
            items.append({"student": {**ref_student(s), "email": s["email"]}, "enrolled": s["_id"] in roster_ids,
                          "record_id": r["id"] if r else None, "marks_obtained": r["marks_obtained"] if r else None,
                          "pct": r["pct"] if r else None, "category": r["category"] if r else None,
                          "corrected_at": r["corrected_at"] if r else None})
        return {**view, "results": items}

    async def list(self, *, actor: dict, class_id, subject_id, term_id, exam_type, skip: int, limit: int):
        query = await self._scoped_query(actor, class_id, subject_id, term_id, exam_type)
        docs, total = await self.repos.academic_records.list(query, [("exam_date", -1), ("student_id", 1)], skip, limit)
        return await self.record_views(docs), total

    async def for_student(self, *, actor: dict, student_id: str, term_id: str | None, exam_type: str | None) -> dict:
        student = await self.scope.student_for_path(actor, student_id)
        query: dict[str, Any] = {"student_id": student["_id"]}
        if term_id:
            query["term_id"] = oid_or_404(term_id, "Academic term")
        if exam_type:
            query["exam_type"] = exam_type
        docs = await self.repos.academic_records.find(query, [("exam_date", -1)])
        items = await self.record_views(docs)
        pcts = [i["pct"] for i in items]
        avg = round1(sum(pcts) / len(pcts)) if pcts else None
        return {"student": ref_student(student), "items": items, "total": len(items), "average_pct": avg,
                "category": category(avg, await self._thresholds())}
