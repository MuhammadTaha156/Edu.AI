"""Study hours and class participation (decision D-03; implementation_plan.md 4.4.3, 9.1 `student_engagement`, 10.6).

| | Study hours | Participation |
|---|---|---|
| Recorded by | the student, own record only | a teacher assigned to the class |
| Source | student_self_report | teacher_observation |
| Period | ISO week, Monday to Sunday | calendar month, per class and subject |
| Values | 0 to study_hours_max (80) in steps of study_hours_step (0.5) | whole number 0 to 100 |
| Entry window | current and previous week, never a future week | current and previous month, never a future month |

- One record per student and period (per class and subject for participation); saving again updates it.
- Every edit increments `revision`; the old value is written to the audit log.
- Outside the window only an administrator can change a value (`PATCH /engagement/{id}`, source becomes
  admin_correction, audited with a reason).
- "Today" depends on the user's time zone, which the server does not know, so the window accepts any date that is
  today somewhere (UTC-12 to UTC+14).
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from bson import ObjectId

from app.core.clock import Clock
from app.core.errors import AppError
from app.repositories.base import DuplicateKeyError
from app.repositories.container import Repositories
from app.services.audit import AuditService
from app.services.common import date_to_datetime, datetime_to_date, invalid, jsonable, not_found, oid_or_404, ref_subject, ref_user
from app.services.metrics import month_end, month_start, previous_month_start, round1, week_start
from app.services.scope import Scope, forbidden
from app.services.settings_service import SettingsService
from app.services.students_service import ref_class, ref_student, ref_term

STUDY = "study_hours_per_week"
PARTICIPATION = "class_participation"


class EngagementService:
    def __init__(self, *, repos: Repositories, audit: AuditService, settings: SettingsService, clock: Clock) -> None:
        self.repos = repos
        self.audit = audit
        self.settings = settings
        self.clock = clock
        self.scope = Scope(repos)

    # ================================================================== rules
    async def rules(self) -> dict:
        effective, _ = await self.settings.effective()
        return effective["engagement_rules"]

    async def study_week_window(self) -> tuple[date, date]:
        earliest, latest = await self.settings.today_range()
        return week_start(earliest) - timedelta(days=7), week_start(latest)

    async def participation_month_window(self) -> tuple[date, date]:
        earliest, latest = await self.settings.today_range()
        return previous_month_start(earliest), month_start(latest)

    async def check_hours(self, value: float, field: str = "hours") -> None:
        rules = await self.rules()
        maximum, step = rules["study_hours_max"], rules["study_hours_step"]
        if not 0 <= value <= maximum:
            raise invalid(field, f"Enter between 0 and {maximum:g} hours.")
        if abs(value / step - round(value / step)) > 1e-9:
            raise invalid(field, f"Use steps of {step:g} hours.")

    @staticmethod
    def check_score(value: float, field: str = "score") -> None:
        if value != int(value) or not 0 <= value <= 100:
            raise invalid(field, "Use a whole number from 0 to 100.")

    async def _term_for(self, start: date, end: date, field: str = "period_start") -> dict:
        term = await self.repos.terms.covering(date_to_datetime(start)) or await self.repos.terms.covering(date_to_datetime(end))
        if term is None:
            raise invalid(field, "No academic term covers this period.")
        return term

    # ================================================================== views
    async def views(self, docs: list[dict]) -> list[dict]:
        students = await self.repos.student_records.get_many([d["student_id"] for d in docs])
        subjects = await self.repos.subjects.get_many([d["subject_id"] for d in docs if d.get("subject_id")])
        classes = await self.repos.classes.get_many([d["class_id"] for d in docs if d.get("class_id")])
        terms = await self.repos.terms.get_many([d["term_id"] for d in docs])
        recorders = await self.repos.users.get_many([d["recorded_by"] for d in docs])
        return [{"id": str(d["_id"]), "student": ref_student(students.get(d["student_id"])), "metric": d["metric"], "value": d["value"],
                 "period_start": datetime_to_date(d["period_start"]), "period_end": datetime_to_date(d["period_end"]),
                 "term": ref_term(terms.get(d["term_id"])), "class": ref_class(classes.get(d.get("class_id"))),
                 "subject": ref_subject(subjects.get(d.get("subject_id"))), "source": d["source"], "revision": d["revision"],
                 "recorded_by": ref_user(recorders.get(d["recorded_by"])), "recorded_at": d["recorded_at"],
                 "updated_at": d["updated_at"]} for d in docs]

    async def _save(self, *, actor: dict, key: dict, value: float, source: str, period_end: date, term: dict, ip: str,
                    action: str, extra: dict | None = None) -> tuple[dict, str]:
        """Insert (revision 1) or update (revision + 1, old value audited). Returns (document, 'created'|'updated'|'unchanged')."""
        now = self.clock()
        existing = await self.repos.engagement.find_one(key)
        if existing is None:
            doc = {**key, "value": value, "period_end": date_to_datetime(period_end), "term_id": term["_id"], "source": source,
                   "recorded_by": actor["_id"], "recorded_at": now, "updated_at": now, "revision": 1}
            try:
                stored = await self.repos.engagement.insert(doc)
            except DuplicateKeyError:
                raise AppError(409, "CONFLICT", "This value was saved by someone else just now. Reload and try again.") from None
            await self.audit.record(action, actor=actor, entity="student_engagement", entity_id=stored["_id"], ip=ip,
                                    meta=jsonable({"metric": key["metric"], "student_id": key["student_id"], "period_start": key["period_start"],
                                                   "value": {"from": None, "to": value}, "revision": 1, **(extra or {})}))
            return stored, "created"
        if existing["value"] == value and existing["source"] == source:
            return existing, "unchanged"
        matched = await self.repos.engagement.update_where(
            {"_id": existing["_id"], "revision": existing["revision"]},
            {"$set": {"value": value, "source": source, "recorded_by": actor["_id"], "updated_at": now}, "$inc": {"revision": 1}})
        if matched == 0:
            raise AppError(409, "CONFLICT", "This value was changed by someone else just now. Reload and try again.")
        await self.audit.record(action, actor=actor, entity="student_engagement", entity_id=existing["_id"], ip=ip,
                                meta=jsonable({"metric": key["metric"], "student_id": key["student_id"], "period_start": key["period_start"],
                                               "value": {"from": existing["value"], "to": value},
                                               "source": {"from": existing["source"], "to": source},
                                               "revision": existing["revision"] + 1, **(extra or {})}))
        return await self.repos.engagement.get(existing["_id"]), "updated"

    # ================================================================== study hours (student)
    async def report_study_hours(self, *, actor: dict, period_start: date, hours: float, ip: str) -> dict:
        if actor["role"] != "student":
            raise forbidden()
        student = await self.scope.own_student(actor)
        if student["status"] != "active":
            raise AppError(403, "FORBIDDEN", "Your student record is inactive.")
        if period_start.weekday() != 0:
            raise invalid("period_start", "A week starts on Monday.")
        first, last = await self.study_week_window()
        if period_start > last:
            raise invalid("period_start", "You cannot report hours for a future week.")
        if period_start < first:
            raise invalid("period_start", "You can report the current or the previous week only. Ask an administrator to correct older weeks.")
        await self.check_hours(hours)
        end = period_start + timedelta(days=6)
        term = await self._term_for(period_start, end)
        key = {"student_id": student["_id"], "metric": STUDY, "period_start": date_to_datetime(period_start),
               "class_id": None, "subject_id": None}
        doc, outcome = await self._save(actor=actor, key=key, value=float(hours), source="student_self_report", period_end=end,
                                        term=term, ip=ip, action="engagement.study_hours")
        return {**(await self.views([doc]))[0], "outcome": outcome}

    async def study_hours(self, *, actor: dict, student_id: str, term_id: str | None) -> dict:
        student = await self.scope.student_for_path(actor, student_id)
        query: dict[str, Any] = {"student_id": student["_id"], "metric": STUDY}
        if term_id:
            query["term_id"] = oid_or_404(term_id, "Academic term")
        docs = await self.repos.engagement.find(query, [("period_start", -1)], limit=104)
        first, last = await self.study_week_window()
        rules = await self.rules()
        return {"student": ref_student(student), "items": await self.views(docs),
                "window": {"first_week": first, "last_week": last}, "rules": rules}

    # ================================================================== participation (teacher)
    async def record_participation(self, *, actor: dict, data: dict, ip: str) -> dict:
        cls = await self.scope.teaching_class(actor, data["class_id"])
        if cls["status"] != "active":
            raise invalid("class_id", "That class is inactive.")
        subject_oid = oid_or_404(data["subject_id"], "Subject")
        if subject_oid not in cls["subject_ids"]:
            raise invalid("subject_id", "That subject is not taught in this class.")
        period_start: date = data["period_start"]
        if period_start.day != 1:
            raise invalid("period_start", "Use the first day of the month.")
        first, last = await self.participation_month_window()
        if period_start > last:
            raise invalid("period_start", "You cannot record a future month.")
        if period_start < first:
            raise invalid("period_start", "You can record the current or the previous month only. Ask an administrator to correct older months.")
        end = month_end(period_start)
        term = await self._term_for(period_start, end)
        if term["academic_year"] != cls["academic_year"]:
            raise invalid("period_start", f"This month is in {term['label']}, not in the class's academic year.")
        ids = [ObjectId(r["student_id"]) for r in data["records"]]
        if len(set(ids)) != len(ids):
            raise invalid("records", "Each student can appear only once.")
        students = await self.repos.student_records.get_many(ids)
        for i, (sid, r) in enumerate(zip(ids, data["records"])):
            s = students.get(sid)
            if s is None or s["class_id"] != cls["_id"]:
                raise invalid(f"records.{i}.student_id", "This student is not enrolled in the class.")
            if s["status"] != "active":
                raise invalid(f"records.{i}.student_id", f"{s['full_name']} is inactive.")
            self.check_score(r["score"], f"records.{i}.score")
        outcomes = {"created": 0, "updated": 0, "unchanged": 0}
        for sid, r in zip(ids, data["records"]):
            key = {"student_id": sid, "metric": PARTICIPATION, "period_start": date_to_datetime(period_start),
                   "class_id": cls["_id"], "subject_id": subject_oid}
            _, outcome = await self._save(actor=actor, key=key, value=float(r["score"]), source="teacher_observation",
                                          period_end=end, term=term, ip=ip, action="engagement.participation")
            outcomes[outcome] += 1
        return {"saved": len(ids), **outcomes,
                **(await self.participation(actor=actor, class_id=str(cls["_id"]), subject_id=str(subject_oid), period_start=period_start))}

    async def participation(self, *, actor: dict, class_id: str, subject_id: str, period_start: date) -> dict:
        cls = await self.scope.get_class(actor, class_id)
        subject_oid = oid_or_404(subject_id, "Subject")
        if subject_oid not in cls["subject_ids"]:
            raise invalid("subject_id", "That subject is not taught in this class.")
        if period_start.day != 1:
            raise invalid("period_start", "Use the first day of the month.")
        docs = await self.repos.engagement.find({"metric": PARTICIPATION, "class_id": cls["_id"], "subject_id": subject_oid,
                                                 "period_start": date_to_datetime(period_start)})
        by_student = {d["student_id"]: d for d in docs}
        roster = await self.repos.student_records.roster(cls["_id"])
        first, last = await self.participation_month_window()
        items = [{"student": {**ref_student(s), "email": s["email"]},
                  "score": by_student[s["_id"]]["value"] if s["_id"] in by_student else None,
                  "record_id": str(by_student[s["_id"]]["_id"]) if s["_id"] in by_student else None,
                  "source": by_student[s["_id"]]["source"] if s["_id"] in by_student else None,
                  "revision": by_student[s["_id"]]["revision"] if s["_id"] in by_student else None} for s in roster]
        return {"class": ref_class(cls), "subject": ref_subject(await self.repos.subjects.get(subject_oid)),
                "period_start": period_start, "period_end": month_end(period_start), "items": items,
                "editable": actor["role"] == "teacher" and first <= period_start <= last,
                "window": {"first_month": first, "last_month": last}}

    # ================================================================== administrator correction
    async def correct(self, *, actor: dict, record_id: str, value: float, reason: str, ip: str) -> dict:
        doc = await self.repos.engagement.get(oid_or_404(record_id, "Engagement record"))
        if doc is None:
            raise not_found("Engagement record")
        if doc["metric"] == STUDY:
            await self.check_hours(value, "value")
        else:
            self.check_score(value, "value")
        key = {k: doc[k] for k in ("student_id", "metric", "period_start", "class_id", "subject_id")}
        term = await self.repos.terms.get(doc["term_id"])
        updated, _ = await self._save(actor=actor, key=key, value=float(value), source="admin_correction",
                                      period_end=datetime_to_date(doc["period_end"]), term=term, ip=ip, action="engagement.correct",
                                      extra={"reason": reason})
        return (await self.views([updated]))[0]

    # ================================================================== features for prediction (used from Phase 10)
    async def get_engagement_features(self, student_id: Any, term_id: Any) -> dict:
        """Study hours: mean of up to the last 4 weekly reports in the term (at least 1). Participation: mean across the
        student's class-subject records for the latest month that has data. Each value comes with its provenance."""
        sid, tid = ObjectId(str(student_id)), ObjectId(str(term_id))
        weeks = await self.repos.engagement.find({"student_id": sid, "term_id": tid, "metric": STUDY}, [("period_start", -1)], limit=4)
        months = await self.repos.engagement.find({"student_id": sid, "term_id": tid, "metric": PARTICIPATION}, [("period_start", -1)])
        latest = [m for m in months if months and m["period_start"] == months[0]["period_start"]]
        return {
            "study_hours_per_week": {
                "value": round1(sum(w["value"] for w in weeks) / len(weeks)) if weeks else None,
                "source": "student_engagement", "records_used": len(weeks),
                "period": {"from": datetime_to_date(weeks[-1]["period_start"]), "to": datetime_to_date(weeks[0]["period_end"])} if weeks else None,
            },
            "class_participation": {
                "value": round1(sum(m["value"] for m in latest) / len(latest)) if latest else None,
                "source": "student_engagement", "records_used": len(latest),
                "period": {"from": datetime_to_date(latest[0]["period_start"]), "to": datetime_to_date(latest[0]["period_end"])} if latest else None,
            },
        }
