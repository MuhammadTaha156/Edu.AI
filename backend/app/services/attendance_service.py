"""Attendance (PRD FR-05; implementation_plan.md 9.1 `attendance`, 10.5).

Rules
- One record per student, subject and day. Saving a sheet again for the same class, subject and date replaces the
  statuses (upsert); nothing is duplicated.
- Only a teacher assigned to the class records attendance. Administrators read everything; teachers read their
  classes; a student reads only their own history and summary.
- The date may not be in the future and must fall inside an academic term of the class's academic year. The term
  is stored on each record so summaries can be per term.
- Every student on the sheet must be an ACTIVE student currently enrolled in the class, and appear only once.
- Percentages: Present / (Present + Absent + Leave) x 100 (D-05: leave counts as held, not attended).
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from bson import ObjectId

from app.core.clock import Clock
from app.repositories.container import Repositories
from app.services.audit import AuditService
from app.services.common import date_to_datetime, datetime_to_date, invalid, oid_or_404, ref_subject, ref_user
from app.services.metrics import attendance_summary, latest_today
from app.services.scope import Scope
from app.services.settings_service import SettingsService
from app.services.students_service import ref_class, ref_student, ref_term

MAX_SHEET = 300


class AttendanceService:
    def __init__(self, *, repos: Repositories, audit: AuditService, settings: SettingsService, clock: Clock) -> None:
        self.repos = repos
        self.audit = audit
        self.settings = settings
        self.clock = clock
        self.scope = Scope(repos)

    async def threshold(self) -> float:
        effective, _ = await self.settings.effective()
        return effective["attendance"]["threshold"]

    async def _class_subject(self, cls: dict, subject_id: str, *, for_write: bool) -> dict:
        oid = oid_or_404(subject_id, "Subject")
        if oid not in cls["subject_ids"]:
            raise invalid("subject_id", "That subject is not taught in this class.")
        subject = await self.repos.subjects.get(oid)
        if subject is None:
            raise invalid("subject_id", "Subject not found.")
        if for_write and subject["status"] != "active":
            raise invalid("subject_id", "That subject is inactive.")
        return subject

    async def term_for(self, cls: dict, day: date, field: str = "date") -> dict:
        term = await self.repos.terms.covering(date_to_datetime(day))
        if term is None:
            raise invalid(field, "No academic term covers this date.")
        if term["academic_year"] != cls["academic_year"]:
            raise invalid(field, f"This date is in {term['label']}, not in the class's academic year {cls['academic_year']}.")
        return term

    # ================================================================== save a sheet
    async def save_sheet(self, *, actor: dict, data: dict, ip: str) -> dict:
        cls = await self.scope.teaching_class(actor, data["class_id"])
        if cls["status"] != "active":
            raise invalid("class_id", "That class is inactive.")
        subject = await self._class_subject(cls, data["subject_id"], for_write=True)
        day: date = data["date"]
        if day > latest_today(self.clock()):
            raise invalid("date", "Attendance cannot be recorded for a future date.")
        term = await self.term_for(cls, day)
        records = data["records"]
        ids = [ObjectId(r["student_id"]) for r in records]
        if len(set(ids)) != len(ids):
            raise invalid("records", "Each student can appear only once.")
        students = await self.repos.student_records.get_many(ids)
        for i, sid in enumerate(ids):
            s = students.get(sid)
            if s is None or s["class_id"] != cls["_id"]:
                raise invalid(f"records.{i}.student_id", "This student is not enrolled in the class.")
            if s["status"] != "active":
                raise invalid(f"records.{i}.student_id", f"{s['full_name']} is inactive.")
        when = date_to_datetime(day)
        before = {r["student_id"]: r["status"] for r in await self.repos.attendance.find(
            {"student_id": {"$in": ids}, "subject_id": subject["_id"], "date": when})}
        now = self.clock()
        ops = [({"student_id": sid, "subject_id": subject["_id"], "date": when},
                {"$set": {"status": r["status"], "class_id": cls["_id"], "term_id": term["_id"], "recorded_by": actor["_id"],
                          "recorded_at": now}})
               for sid, r in zip(ids, records)]
        await self.repos.attendance.bulk_upsert(ops)
        created = sum(1 for sid in ids if sid not in before)
        changed = sum(1 for sid, r in zip(ids, records) if sid in before and before[sid] != r["status"])
        counts: dict[str, int] = {}
        for r in records:
            counts[r["status"]] = counts.get(r["status"], 0) + 1
        summary = attendance_summary(counts)
        await self.audit.record("attendance.save", actor=actor, entity="class", entity_id=cls["_id"], ip=ip,
                                meta={"subject_id": subject["_id"], "date": day, "students": len(ids), "created": created,
                                      "changed": changed, **{k: summary[k] for k in ("present", "absent", "leave")}})
        return {"saved": len(ids), "created": created, "changed": changed, "unchanged": len(ids) - created - changed,
                "date": day, "term": ref_term(term), "summary": summary}

    # ================================================================== reading
    async def _record_views(self, docs: list[dict]) -> list[dict]:
        students = await self.repos.student_records.get_many([d["student_id"] for d in docs])
        subjects = await self.repos.subjects.get_many([d["subject_id"] for d in docs])
        recorders = await self.repos.users.get_many([d["recorded_by"] for d in docs])
        return [{"id": str(d["_id"]), "student": ref_student(students.get(d["student_id"])),
                 "subject": ref_subject(subjects.get(d["subject_id"])), "class_id": str(d["class_id"]),
                 "date": datetime_to_date(d["date"]), "status": d["status"],
                 "recorded_by": ref_user(recorders.get(d["recorded_by"])), "recorded_at": d["recorded_at"]} for d in docs]

    @staticmethod
    def _date_range(query: dict, date_from: date | None, date_to: date | None) -> None:
        if date_from and date_to and date_to < date_from:
            raise invalid("date_to", "date_to must not be before date_from.")
        if date_from or date_to:
            query["date"] = {k: date_to_datetime(v) for k, v in (("$gte", date_from), ("$lte", date_to)) if v}

    async def list(self, *, actor: dict, class_id: str | None, subject_id: str | None, date_from: date | None,
                   date_to: date | None, skip: int, limit: int) -> tuple[list[dict], int]:
        query: dict[str, Any] = dict(await self.scope.class_filter(actor))
        if class_id:
            cls = await self.scope.get_class(actor, class_id)
            query["class_id"] = cls["_id"]
        if subject_id:
            query["subject_id"] = oid_or_404(subject_id, "Subject")
        self._date_range(query, date_from, date_to)
        docs, total = await self.repos.attendance.list(query, [("date", -1), ("student_id", 1)], skip, limit)
        return await self._record_views(docs), total

    async def student_history(self, *, actor: dict, student_id: str, subject_id: str | None, term_id: str | None,
                              skip: int, limit: int) -> tuple[list[dict], int]:
        student = await self.scope.student_for_path(actor, student_id)
        query: dict[str, Any] = {"student_id": student["_id"]}
        if subject_id:
            query["subject_id"] = oid_or_404(subject_id, "Subject")
        if term_id:
            query["term_id"] = oid_or_404(term_id, "Academic term")
        docs, total = await self.repos.attendance.list(query, [("date", -1), ("subject_id", 1)], skip, limit)
        return await self._record_views(docs), total

    async def student_summary(self, *, actor: dict, student_id: str, term_id: str | None) -> dict:
        student = await self.scope.student_for_path(actor, student_id)
        match: dict[str, Any] = {"student_id": student["_id"]}
        term = None
        if term_id:
            term = await self.repos.terms.get(oid_or_404(term_id, "Academic term"))
            match["term_id"] = oid_or_404(term_id, "Academic term")
        rows = await self.repos.attendance.status_counts(match, ("subject_id",))
        overall: dict[str, int] = {}
        per_subject: dict[ObjectId, dict[str, int]] = {}
        for r in rows:
            overall[r["status"]] = overall.get(r["status"], 0) + r["n"]
            per_subject.setdefault(r["subject_id"], {})[r["status"]] = r["n"]
        subjects = await self.repos.subjects.get_many(per_subject)
        monthly: dict[str, dict[str, int]] = {}
        for r in await self.repos.attendance.monthly_counts(match):
            monthly.setdefault(r["month"], {})[r["status"]] = r["n"]
        threshold = await self.threshold()
        summary = attendance_summary(overall)
        by_subject = sorted(({"subject": ref_subject(subjects.get(sid)), **attendance_summary(c)} for sid, c in per_subject.items()),
                            key=lambda x: (x["subject"] or {}).get("code", ""))
        return {"student": ref_student(student), "term": ref_term(term), **summary, "overall_pct": summary["pct"],
                "threshold": threshold, "below_threshold": summary["pct"] is not None and summary["pct"] < threshold,
                "by_subject": by_subject,
                "monthly": [{"month": m, **attendance_summary(c)} for m, c in sorted(monthly.items())]}

    async def class_summary(self, *, actor: dict, class_id: str, subject_id: str, day: date) -> dict:
        """Figures for the Attendance screen: the chosen day, low-attendance students in that term, 30-day trend."""
        cls = await self.scope.get_class(actor, class_id)
        subject = await self._class_subject(cls, subject_id, for_write=False)
        threshold = await self.threshold()
        base = {"class_id": cls["_id"], "subject_id": subject["_id"]}
        day_counts = {r["status"]: r["n"] for r in await self.repos.attendance.status_counts({**base, "date": date_to_datetime(day)}, ())}
        term = await self.repos.terms.covering(date_to_datetime(day))
        low: list[dict] = []
        if term is not None:
            roster = await self.repos.student_records.roster(cls["_id"])
            per_student: dict[ObjectId, dict[str, int]] = {}
            for r in await self.repos.attendance.status_counts({**base, "term_id": term["_id"]}, ("student_id",)):
                per_student.setdefault(r["student_id"], {})[r["status"]] = r["n"]
            for s in roster:
                summary = attendance_summary(per_student.get(s["_id"], {}))
                if summary["pct"] is not None and summary["pct"] < threshold:
                    low.append({**ref_student(s), "pct": summary["pct"], "held": summary["held"]})
            low.sort(key=lambda x: x["pct"])
        start = day - timedelta(days=29)
        trend_rows = await self.repos.attendance.status_counts(
            {**base, "date": {"$gte": date_to_datetime(start), "$lte": date_to_datetime(day)}}, ("date",))
        per_day: dict[date, dict[str, int]] = {}
        for r in trend_rows:
            per_day.setdefault(datetime_to_date(r["date"]), {})[r["status"]] = r["n"]
        trend = [{"date": d, **attendance_summary(c)} for d, c in sorted(per_day.items())]
        window = attendance_summary({s: sum(c.get(s, 0) for c in per_day.values()) for s in ("present", "absent", "leave")})
        return {"class": ref_class(cls), "subject": ref_subject(subject), "date": day, "term": ref_term(term),
                "day": attendance_summary(day_counts), "threshold": threshold,
                "low_attendance": {"count": len(low), "students": low},
                "trend": trend, "last_30_days": window}
