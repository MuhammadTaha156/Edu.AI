"""Role dashboards: GET /analytics/overview (PRD FR-02; implementation_plan.md Phase 6, 10.9).

Every number comes from stored records through aggregation pipelines; nothing is estimated, sampled or hard-coded.
Values that cannot be computed (no data yet) are returned as null, never as 0, so the interface can say "no data".

Scope
- Administrator: the whole institution.
- Teacher: only the classes the teacher is assigned to, and the students currently enrolled in them.
- Student: only the signed-in student's own record.

Definitions (implementation_plan.md 4.2.3)
- Period: the current academic term. With no current term, all records.
- Attendance % = present / (present + absent + leave) (D-05).
- Average marks / performance = mean of marks_obtained / total_marks x 100 over examination results (academic_records).
- Assessment score (trend and subject charts) = examination results and assignment scores together, each as a % of its maximum.
- "Needs attention" (interim, NOT a risk level): attendance below the attendance threshold, or average marks in the At Risk
  band. Risk levels come from predictions (Phases 10 to 12); predictions are reported as pending.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

from bson import ObjectId

from app.core.clock import Clock
from app.repositories.container import Repositories
from app.services.common import datetime_to_date, ref_subject, ref_user
from app.services.metrics import attendance_summary, category, round1
from app.services.scope import Scope, forbidden
from app.services.settings_service import SettingsService
from app.services.students_service import StudentsService, ref_class, ref_term

BUCKETS = [("<60%", 0, 60), ("60–69%", 60, 70), ("70–79%", 70, 80), ("80–89%", 80, 90), ("90–100%", 90, 100.0001)]
TREND_TERMS = 6
TEACHER_WEEKS = 8
PREVIEW = 5

# What the activity feed shows for each audited action. Only names, titles and counts are used: never free-form meta.
ACTIVITY = {
    "student.create": ("person", "Student added"),
    "student.update": ("person", "Student record updated"),
    "student.deactivate": ("person", "Student deactivated"),
    "student.reactivate": ("person", "Student reactivated"),
    "attendance.save": ("fact_check", "Attendance recorded"),
    "assignment.create": ("assignment", "Assignment created"),
    "assignment.update": ("assignment", "Assignment updated"),
    "assignment.scores": ("assignment", "Assignment marks entered"),
    "exam.create": ("quiz", "Examination results entered"),
    "exam.results_added": ("quiz", "Examination results added"),
    "academic_record.correct": ("quiz", "Examination mark corrected"),
    "engagement.participation": ("group", "Participation recorded"),
    "engagement.correct": ("group", "Engagement value corrected"),
    "user.create": ("users", "Account created"),
    "user.update": ("users", "Account updated"),
    "department.create": ("school", "Department created"),
    "department.update": ("school", "Department updated"),
    "subject.create": ("class", "Subject created"),
    "subject.update": ("class", "Subject updated"),
    "term.create": ("schedule", "Academic term created"),
    "term.update": ("schedule", "Academic term updated"),
    "class.create": ("class", "Class created"),
    "class.update": ("class", "Class updated"),
    "settings.update": ("settings", "Settings changed"),
}
TEACHER_ACTIONS = ["attendance.save", "assignment.create", "assignment.update", "assignment.scores", "exam.create",
                   "exam.results_added", "academic_record.correct", "engagement.participation", "student.create", "student.update"]


def _mean(values: list[float]) -> float | None:
    return round1(sum(values) / len(values)) if values else None


def _week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())


class AnalyticsService:
    def __init__(self, *, repos: Repositories, settings: SettingsService, students: StudentsService, clock: Clock) -> None:
        self.repos = repos
        self.settings = settings
        self.students = students
        self.clock = clock
        self.scope = Scope(repos)

    async def overview(self, actor: dict) -> dict:
        if actor["role"] == "admin":
            return await self.admin(actor)
        if actor["role"] == "teacher":
            return await self.teacher(actor)
        return await self.student(actor)

    # ================================================================== shared
    async def _context(self) -> dict:
        effective, _ = await self.settings.effective()
        term = await self.repos.terms.current()
        previous = None
        if term:
            older = await self.repos.terms.find({"start_date": {"$lt": term["start_date"]}}, [("start_date", -1)], limit=1)
            previous = older[0] if older else None
        return {"thresholds": effective["category_thresholds"], "attendance": effective["attendance"], "term": term, "previous": previous,
                "period": {"term": ref_term(term), "scope": "current_term" if term else "all_records"}}

    @staticmethod
    def _term_match(term: dict | None) -> dict:
        return {"term_id": term["_id"]} if term else {}

    async def _attendance(self, match: dict) -> dict:
        rows = await self.repos.attendance.status_counts(match, ())
        return attendance_summary({r["status"]: r["n"] for r in rows})

    async def _exam_average(self, match: dict) -> dict:
        rows = await self.repos.academic_records.aggregate([
            {"$match": match},
            {"$group": {"_id": None, "n": {"$sum": 1}, "avg": {"$avg": {"$multiply": [{"$divide": ["$marks_obtained", "$total_marks"]}, 100]}}}},
        ])
        return {"avg_pct": round1(rows[0]["avg"]) if rows else None, "results": rows[0]["n"] if rows else 0}

    async def _per_student(self, student_ids: list[ObjectId], term: dict | None) -> dict[ObjectId, dict]:
        return await self.students.student_figures(student_ids, term) if student_ids else {}

    def _needs_attention(self, students: list[dict], figures: dict, ctx: dict, classes: dict) -> list[dict]:
        threshold, at_risk = ctx["attendance"]["threshold"], ctx["thresholds"]["at_risk_below"]
        flagged = []
        for s in students:
            f = figures.get(s["_id"])
            if not f:
                continue
            att, avg = f["attendance"]["pct"], f["avg_marks"]
            reasons = []
            if att is not None and att < threshold:
                reasons.append("low_attendance")
            if avg is not None and avg < at_risk:
                reasons.append("at_risk_marks")
            if reasons:
                flagged.append({"id": str(s["_id"]), "student_code": s["student_code"], "full_name": s["full_name"],
                                "class": ref_class(classes.get(s["class_id"])), "attendance_pct": att, "avg_marks": avg,
                                "category": category(avg, ctx["thresholds"]), "reasons": reasons})
        # most urgent first: both reasons, then the lowest attendance, then the lowest marks
        flagged.sort(key=lambda x: (-len(x["reasons"]), x["attendance_pct"] if x["attendance_pct"] is not None else 101,
                                    x["avg_marks"] if x["avg_marks"] is not None else 101))
        return flagged

    @staticmethod
    def _distribution(figures: dict) -> list[dict]:
        averages = [f["avg_marks"] for f in figures.values() if f["avg_marks"] is not None]
        out = []
        for label, low, high in BUCKETS:
            n = sum(1 for a in averages if low <= a < high)
            out.append({"bucket": label, "students": n, "pct": round1(n / len(averages) * 100) if averages else None})
        return out

    async def _assessment_points(self, record_match: dict, assignment_match: dict) -> list[dict]:
        """Every examination result and assignment score as {date, pct, subject_id, kind, title}."""
        points = []
        for r in await self.repos.academic_records.find(record_match):
            points.append({"date": datetime_to_date(r["exam_date"]), "pct": r["marks_obtained"] / r["total_marks"] * 100,
                           "subject_id": r["subject_id"], "kind": "exam", "title": r["exam_title"], "student_id": r["student_id"],
                           "marks": r["marks_obtained"], "max": r["total_marks"], "exam_type": r["exam_type"], "class_id": r["class_id"],
                           "when": r.get("recorded_at")})
        for a in await self.repos.assignments.find(assignment_match):
            for s in a["scores"]:
                points.append({"date": datetime_to_date(a["deadline"]), "pct": s["marks_obtained"] / a["maximum_marks"] * 100,
                               "subject_id": a["subject_id"], "kind": "assignment", "title": a["title"], "student_id": s["student_id"],
                               "marks": s["marks_obtained"], "max": a["maximum_marks"], "class_id": a["class_id"], "when": s.get("graded_at")})
        return points

    async def _subject_rows(self, points: list[dict]) -> list[dict]:
        by_subject: dict[ObjectId, list[float]] = {}
        for p in points:
            by_subject.setdefault(p["subject_id"], []).append(p["pct"])
        subjects = await self.repos.subjects.get_many(by_subject)
        rows = [{"subject": ref_subject(subjects.get(sid)), "avg_pct": _mean(v), "assessments": len(v)} for sid, v in by_subject.items()]
        return sorted(rows, key=lambda r: (r["subject"] or {}).get("code", ""))

    async def _monthly_attendance(self, match: dict) -> list[dict]:
        months: dict[str, dict[str, int]] = {}
        for r in await self.repos.attendance.monthly_counts(match):
            months.setdefault(r["month"], {})[r["status"]] = r["n"]
        return [{"month": m, **attendance_summary(c)} for m, c in sorted(months.items())]

    async def _activity(self, query: dict, limit: int = 8) -> list[dict]:
        entries = await self.repos.audit.recent(query, limit)
        actors = await self.repos.users.get_many([e["actor_id"] for e in entries if e.get("actor_id")])
        class_ids = [e["entity_id"] for e in entries if e.get("entity") == "class" and isinstance(e.get("entity_id"), ObjectId)]
        class_ids += [e["meta"]["class_id"] for e in entries if isinstance((e.get("meta") or {}).get("class_id"), ObjectId)]
        classes = await self.repos.classes.get_many(class_ids)
        out = []
        for e in entries:
            icon, title = ACTIVITY.get(e["action"], ("info", e["action"]))
            meta = e.get("meta") or {}
            cls = classes.get(e.get("entity_id")) if e.get("entity") == "class" else classes.get(meta.get("class_id"))
            parts = []
            if cls:
                parts.append(f"{cls['class_name']} · {cls['section']}")
            for key in ("exam_title", "title", "student_code", "label"):
                if isinstance(meta.get(key), str):
                    parts.append(meta[key])
                    break
            if e["action"] == "attendance.save" and isinstance(meta.get("students"), int):
                held = meta["students"]
                present = meta.get("present", 0)
                parts.append(f"{present} of {held} present")
            if e["action"] == "exam.create" and isinstance(meta.get("results"), int):
                parts.append(f"{meta['results']} results")
            out.append({"id": str(e["_id"]), "action": e["action"], "icon": icon, "title": title, "detail": " · ".join(parts) or None,
                        "actor": ref_user(actors.get(e.get("actor_id"))), "created_at": e["created_at"]})
        return out

    # ================================================================== administrator
    async def admin(self, actor: dict) -> dict:
        ctx = await self._context()
        term, previous = ctx["term"], ctx["previous"]
        students = await self.repos.student_records.find({"status": "active"})
        teachers = (await self.repos.users.list(role="teacher", status="active", q=None, skip=0, limit=1))[1]
        classes = await self.repos.classes.find({"status": "active"})
        departments = await self.repos.departments.count({"status": "active"})
        figures = await self._per_student([s["_id"] for s in students], term)
        attendance = await self._attendance(self._term_match(term))
        exams = await self._exam_average(self._term_match(term))
        prev_attendance = await self._attendance(self._term_match(previous)) if previous else None
        prev_exams = await self._exam_average(self._term_match(previous)) if previous else None
        all_classes = await self.repos.classes.get_many({s["class_id"] for s in students})
        flagged = self._needs_attention(students, figures, ctx, all_classes)

        # semester-wise trend: the latest terms that have any data
        exam_by_term = await self.repos.academic_records.average_pct({}, "term_id")
        att_by_term: dict[ObjectId, dict[str, int]] = {}
        for r in await self.repos.attendance.status_counts({}, ("term_id",)):
            att_by_term.setdefault(r["term_id"], {})[r["status"]] = r["n"]
        terms = await self.repos.terms.get_many(set(exam_by_term) | set(att_by_term))
        trend = sorted(
            ({"term": ref_term(terms[tid]), "avg_pct": round1(exam_by_term.get(tid, {}).get("avg_pct")),
              "attendance_pct": attendance_summary(att_by_term.get(tid, {}))["pct"], "_start": terms[tid]["start_date"]}
             for tid in terms), key=lambda t: t["_start"])[-TREND_TERMS:]
        for t in trend:
            t.pop("_start")

        # department-wise performance (examination results of the period, by the class's department)
        by_class = await self.repos.academic_records.average_pct(self._term_match(term), "class_id")
        class_docs = await self.repos.classes.get_many(by_class)
        dep_acc: dict[ObjectId, list[float]] = {}
        for cid, v in by_class.items():
            cls = class_docs.get(cid)
            if cls:
                dep_acc.setdefault(cls["department_id"], [0.0, 0])
                dep_acc[cls["department_id"]][0] += v["avg_pct"] * v["n"]
                dep_acc[cls["department_id"]][1] += v["n"]
        dep_docs = await self.repos.departments.get_many(dep_acc)
        by_department = sorted(({"department": {"id": str(d), "code": dep_docs[d]["code"], "name": dep_docs[d]["name"]},
                                 "avg_pct": round1(s / n), "results": n} for d, (s, n) in dep_acc.items() if d in dep_docs),
                               key=lambda r: -r["avg_pct"])

        activity = await self._activity({"action": {"$in": list(ACTIVITY)}})
        return {
            "role": "admin", **ctx["period"],
            "kpis": {
                "students": len(students), "teachers": teachers, "classes": len(classes), "departments": departments,
                "students_per_teacher": round1(len(students) / teachers) if teachers else None,
                "attendance": {**attendance, "previous_pct": prev_attendance["pct"] if prev_attendance else None},
                "performance": {**exams, "previous_avg_pct": prev_exams["avg_pct"] if prev_exams else None,
                                "category": category(exams["avg_pct"], ctx["thresholds"])},
                "needs_attention": {"count": len(flagged), "pct": round1(len(flagged) / len(students) * 100) if students else None},
            },
            "distribution": self._distribution(figures),
            "trend": trend,
            "attendance_breakdown": attendance,
            "by_department": by_department,
            "target_pct": ctx["thresholds"]["good_from"],
            "attendance_threshold": ctx["attendance"]["threshold"],
            "needs_attention": flagged[:PREVIEW],
            "activity": activity,
            "prediction": {"status": "pending"},
        }

    # ================================================================== teacher
    async def teacher(self, actor: dict) -> dict:
        ctx = await self._context()
        term = ctx["term"]
        classes = await self.repos.classes.find({"teacher_ids": actor["_id"]})
        class_ids = [c["_id"] for c in classes]
        classes_by_id = {c["_id"]: c for c in classes}
        students = await self.repos.student_records.find({"class_id": {"$in": class_ids}, "status": "active"}) if class_ids else []
        figures = await self._per_student([s["_id"] for s in students], term)
        scoped = {"class_id": {"$in": class_ids}, **self._term_match(term)}
        attendance = await self._attendance(scoped) if class_ids else attendance_summary({})
        exams = await self._exam_average(scoped) if class_ids else {"avg_pct": None, "results": 0}
        flagged = self._needs_attention(students, figures, ctx, classes_by_id)

        today = self.clock().astimezone(timezone.utc).date()
        first_week = _week_start(today) - timedelta(weeks=TEACHER_WEEKS - 1)
        since = datetime(first_week.year, first_week.month, first_week.day, tzinfo=timezone.utc)
        points = await self._assessment_points({"class_id": {"$in": class_ids}, "exam_date": {"$gte": since}},
                                               {"class_id": {"$in": class_ids}, "deadline": {"$gte": since}}) if class_ids else []
        weeks: dict[date, list[float]] = {}
        for p in points:
            weeks.setdefault(_week_start(p["date"]), []).append(p["pct"])
        weekly = [{"week_start": first_week + timedelta(weeks=i), "avg_pct": _mean(weeks.get(first_week + timedelta(weeks=i), [])),
                   "assessments": len(weeks.get(first_week + timedelta(weeks=i), []))} for i in range(TEACHER_WEEKS)]
        term_points = await self._assessment_points(scoped, scoped) if class_ids else []
        subjects = len({s for c in classes for s in c["subject_ids"]})
        activity = await self._activity({"action": {"$in": TEACHER_ACTIONS}, "$or": [
            {"actor_id": actor["_id"]}, {"entity": "class", "entity_id": {"$in": class_ids}}, {"meta.class_id": {"$in": class_ids}}]})
        return {
            "role": "teacher", **ctx["period"],
            "kpis": {
                "students": len(students), "classes": len(classes), "active_classes": sum(1 for c in classes if c["status"] == "active"),
                "subjects": subjects,
                "performance": {**exams, "category": category(exams["avg_pct"], ctx["thresholds"])},
                "attendance": {**attendance, "target": ctx["attendance"]["target"], "threshold": ctx["attendance"]["threshold"]},
                "needs_attention": {"count": len(flagged)},
            },
            "weekly_trend": weekly,
            "by_subject": await self._subject_rows(term_points),
            "monthly_attendance": await self._monthly_attendance(scoped) if class_ids else [],
            "classes": [ref_class(c) for c in classes],
            "needs_attention": flagged[:10],
            "activity": activity,
            "prediction": {"status": "pending"},
        }

    # ================================================================== student
    async def student(self, actor: dict) -> dict:
        if actor["role"] != "student":
            raise forbidden()
        ctx = await self._context()
        term = ctx["term"]
        s = await self.scope.own_student(actor)
        sid = s["_id"]
        own = {"student_id": sid, **self._term_match(term)}
        attendance = await self._attendance(own)
        monthly = await self._monthly_attendance({"student_id": sid})
        exams = await self._exam_average(own)
        assignments = await self.students.assignment_completion(s, term)
        points = await self._assessment_points({"student_id": sid}, {"scores.student_id": sid})
        points = [p for p in points if p["student_id"] == sid]
        term_points = [p for p in points if not term or term["start_date"].date() <= p["date"] <= term["end_date"].date()]
        months: dict[str, list[float]] = {}
        for p in points:
            months.setdefault(p["date"].strftime("%Y-%m"), []).append(p["pct"])
        progress = [{"month": m, "avg_pct": _mean(v), "assessments": len(v)} for m, v in sorted(months.items())][-12:]
        recent = sorted(points, key=lambda p: (p["date"], p["when"] or datetime.min.replace(tzinfo=timezone.utc)), reverse=True)[:6]
        subjects = await self.repos.subjects.get_many({p["subject_id"] for p in recent})
        cls = await self.repos.classes.get(s["class_id"])
        dep = await self.repos.departments.get(s["department_id"])
        # Teacher recommendations = interventions shared with the student (J-02). Interventions are written from Phase 12.
        shared = await self.repos.interventions.find({"student_id": sid, "visible_to_student": True}, [("created_at", -1)], limit=3)
        teachers = await self.repos.users.get_many([i["teacher_id"] for i in shared if i.get("teacher_id")])
        interventions = [{"id": str(i["_id"]), "recommended_action": i.get("recommended_action"), "description": i.get("description"),
                          "teacher": ref_user(teachers.get(i.get("teacher_id"))), "created_at": i.get("created_at")} for i in shared]
        return {
            "role": "student", **ctx["period"],
            "student": {"id": str(sid), "student_code": s["student_code"], "full_name": s["full_name"], "program": s["program"],
                        "semester": s["semester"], "status": s["status"], "class": ref_class(cls),
                        "department": {"code": dep["code"], "name": dep["name"]} if dep else None},
            "kpis": {
                "attendance": {**attendance, "threshold": ctx["attendance"]["threshold"],
                               "below_threshold": attendance["pct"] is not None and attendance["pct"] < ctx["attendance"]["threshold"],
                               "this_month_pct": monthly[-1]["pct"] if monthly else None,
                               "last_month_pct": monthly[-2]["pct"] if len(monthly) > 1 else None},
                "assignments": assignments,
                "exams": {**exams, "category": category(exams["avg_pct"], ctx["thresholds"])},
            },
            "progress": progress,
            "by_subject": await self._subject_rows(term_points),
            "recent_results": [{"title": p["title"], "kind": p["kind"], "exam_type": p.get("exam_type"),
                                "subject": ref_subject(subjects.get(p["subject_id"])), "date": p["date"], "marks": p["marks"],
                                "max": p["max"], "pct": round1(p["pct"]), "category": category(p["pct"], ctx["thresholds"])} for p in recent],
            "recommendations": interventions,
            "prediction": {"status": "pending"},
        }
