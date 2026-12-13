"""Students: directory, profile, enrollment, academic history and class rosters (implementation_plan.md Phase 5, 10.4).

Rules
- Administrators and teachers create students; a teacher only into a class they teach. A login is never created
  here: the student links their account later through registration and email verification (D-01).
- `student_code` is generated as STU-<enrollment year>-NNNN (D-09, proposed default) and never changes.
- A student is enrolled in exactly one class at a time. Their department is the class's department, so the two can
  never disagree. Moving a student to another class keeps every existing record (each record stores its own class).
- The registered email can change only while no account is linked (after that it is the sign-in identity).
- Only administrators deactivate or reactivate. Nothing is ever deleted.
- Directory figures (average marks, attendance %, performance status) cover the current academic term; with no
  current term they cover all records.
"""
from __future__ import annotations

from datetime import date
from typing import Any

from bson import ObjectId

from app.core.clock import Clock
from app.core.errors import AppError
from app.repositories.base import DuplicateKeyError
from app.repositories.collection import contains_text
from app.repositories.container import Repositories
from app.services.audit import AuditService, changed_fields
from app.services.common import (
    conflict,
    date_to_datetime,
    datetime_to_date,
    invalid,
    not_found,
    oid_or_404,
    ref_department,
    ref_subject,
)
from app.services.metrics import attendance_summary, category, round1
from app.services.scope import Scope, forbidden
from app.services.settings_service import SettingsService

# Set on a user account that was deactivated because its student record was (cleared by any later status change).
DEACTIVATED_WITH_RECORD = "deactivated_with_student_record"

STUDENT_DUPLICATES = {
    "uq_students_email": ("email", "A student with this email already exists."),
    "uq_students_code": ("student_code", "That Student ID is already taken. Try again."),
}


def ref_class(doc: dict | None) -> dict | None:
    if not doc:
        return None
    return {"id": str(doc["_id"]), "class_name": doc["class_name"], "section": doc["section"], "semester": doc["semester"],
            "academic_year": doc["academic_year"], "status": doc["status"]}


def ref_term(doc: dict | None) -> dict | None:
    if not doc:
        return None
    return {"id": str(doc["_id"]), "label": doc["label"], "academic_year": doc["academic_year"], "term": doc["term"],
            "start_date": datetime_to_date(doc["start_date"]), "end_date": datetime_to_date(doc["end_date"]),
            "is_current": bool(doc.get("is_current"))}


def ref_student(doc: dict | None) -> dict | None:
    if not doc:
        return None
    return {"id": str(doc["_id"]), "student_code": doc["student_code"], "full_name": doc["full_name"], "status": doc["status"]}


class StudentsService:
    def __init__(self, *, repos: Repositories, audit: AuditService, settings: SettingsService, clock: Clock, users=None) -> None:
        self.repos = repos
        self.audit = audit
        self.settings = settings
        self.clock = clock
        self.users = users  # UserService, for coordinated deactivation of the linked account
        self.scope = Scope(repos)

    # ================================================================== shared
    async def thresholds(self) -> tuple[dict, dict]:
        effective, _ = await self.settings.effective()
        return effective["category_thresholds"], effective["attendance"]

    async def metrics_term(self, term_id: str | None = None) -> dict | None:
        if term_id:
            term = await self.repos.terms.get(oid_or_404(term_id, "Academic term"))
            if term is None:
                raise not_found("Academic term")
            return term
        return await self.repos.terms.current()

    async def student_figures(self, student_ids: list[ObjectId], term: dict | None, subject_id: ObjectId | None = None,
                              class_id: ObjectId | None = None) -> dict[ObjectId, dict]:
        """{student id: {attendance: summary, avg_marks}} for the term (or all time when `term` is None)."""
        match: dict[str, Any] = {"student_id": {"$in": student_ids}}
        if term:
            match["term_id"] = term["_id"]
        att_match = dict(match)
        if subject_id:
            att_match["subject_id"] = subject_id
        if class_id:
            att_match["class_id"] = class_id
        counts: dict[ObjectId, dict[str, int]] = {sid: {} for sid in student_ids}
        for row in await self.repos.attendance.status_counts(att_match, ("student_id",)):
            counts.setdefault(row["student_id"], {})[row["status"]] = row["n"]
        averages = await self.repos.academic_records.average_pct(match, "student_id")
        return {sid: {"attendance": attendance_summary(counts.get(sid, {})),
                      "avg_marks": round1(averages.get(sid, {}).get("avg_pct"))} for sid in student_ids}

    async def views(self, docs: list[dict], *, figures: bool = True, term: dict | None = None) -> list[dict]:
        classes = await self.repos.classes.get_many([d["class_id"] for d in docs])
        departments = await self.repos.departments.get_many([d["department_id"] for d in docs])
        stats = await self.student_figures([d["_id"] for d in docs], term) if figures and docs else {}
        thresholds = (await self.thresholds())[0] if figures else {}
        out = []
        for d in docs:
            view = {
                "id": str(d["_id"]), "student_code": d["student_code"], "full_name": d["full_name"], "email": d["email"],
                "phone": d.get("phone"), "address": d.get("address"), "program": d["program"], "semester": d["semester"],
                "enrollment_date": datetime_to_date(d["enrollment_date"]), "status": d["status"],
                "account_linked": d.get("user_id") is not None,
                "department": ref_department(departments.get(d["department_id"])),
                "class": ref_class(classes.get(d["class_id"])),
                "created_at": d["created_at"], "updated_at": d["updated_at"],
            }
            if figures:
                s = stats.get(d["_id"], {"attendance": attendance_summary({}), "avg_marks": None})
                view.update({"avg_marks": s["avg_marks"], "attendance_pct": s["attendance"]["pct"],
                             "performance_status": category(s["avg_marks"], thresholds)})
            out.append(view)
        return out

    async def _active_class(self, actor: dict, class_id: str, field: str = "class_id") -> dict:
        cls = await self.repos.classes.get(oid_or_404(class_id, "Class"))
        if cls is None:
            raise invalid(field, "Class not found.")
        if actor["role"] == "teacher" and actor["_id"] not in cls["teacher_ids"]:
            raise invalid(field, "You can only enroll students in classes you teach.")
        if cls["status"] != "active":
            raise invalid(field, "That class is inactive.")
        return cls

    async def _check_email_free_of_staff(self, email: str) -> None:
        user = await self.repos.users.get_by_email(email)
        if user is not None and user["role"] != "student":
            raise conflict("This email belongs to a staff account. Use the student's own email.", "email")

    async def _check_enrollment_date(self, value: date) -> None:
        if value > (await self.settings.today_range())[1]:
            raise invalid("enrollment_date", "The enrollment date cannot be in the future.")
        if value.year < 2000:
            raise invalid("enrollment_date", "Use a date from 2000 onwards.")

    async def _next_code(self, year: int) -> str:
        last = await self.repos.student_records.last_code(year)
        number = int(last.rsplit("-", 1)[1]) + 1 if last else 1
        if number > 9999:
            raise AppError(409, "CONFLICT", f"No Student IDs are left for {year}.")
        return f"STU-{year}-{number:04d}"

    # ================================================================== directory
    async def list(self, *, actor: dict, q: str | None, department_id: str | None, class_id: str | None, semester: int | None,
                   status: str | None, performance: str | None, skip: int, limit: int) -> tuple[list[dict], int, dict | None]:
        query: dict[str, Any] = dict(await self.scope.class_filter(actor))
        if class_id:
            oid = oid_or_404(class_id, "Class")
            allowed = query.get("class_id", {}).get("$in")
            query["class_id"] = oid if allowed is None or oid in allowed else {"$in": []}
        if department_id:
            query["department_id"] = oid_or_404(department_id, "Department")
        if semester is not None:
            query["semester"] = semester
        if status:
            query["status"] = status
        if q:
            query["$or"] = [{"full_name": contains_text(q)}, {"student_code": contains_text(q)}, {"email": contains_text(q)}]
        term = await self.repos.terms.current()
        sort = [("student_code", 1)]
        if performance:
            # The status is derived from marks, so filter after computing it (bounded by the scoped query).
            docs = await self.repos.student_records.find(query, sort)
            views = [v for v in await self.views(docs, term=term) if v["performance_status"] == performance]
            return views[skip: skip + limit], len(views), term
        docs, total = await self.repos.student_records.list(query, sort, skip, limit)
        return await self.views(docs, term=term), total, term

    # ================================================================== create / update / deactivate
    async def create(self, *, actor: dict, data: dict, ip: str) -> dict:
        cls = await self._active_class(actor, data["class_id"])
        await self._check_enrollment_date(data["enrollment_date"])
        await self._check_email_free_of_staff(data["email"])
        now = self.clock()
        doc = {
            "full_name": data["full_name"], "email": data["email"], "phone": data.get("phone") or None,
            "address": data.get("address") or None, "department_id": cls["department_id"], "class_id": cls["_id"],
            "program": data["program"], "semester": data.get("semester") or cls["semester"],
            "enrollment_date": date_to_datetime(data["enrollment_date"]), "status": "active", "user_id": None,
            "created_by": actor["_id"], "created_at": now, "updated_at": now,
        }
        for _ in range(5):  # two people creating students at the same moment: retry with the next number
            doc["student_code"] = await self._next_code(data["enrollment_date"].year)
            try:
                stored = await self.repos.student_records.insert(doc)
                break
            except DuplicateKeyError as exc:
                if exc.index != "uq_students_code":
                    field, message = STUDENT_DUPLICATES.get(exc.index, (None, "This student conflicts with an existing record."))
                    raise conflict(message, field) from None
        else:
            raise conflict("Could not allocate a Student ID. Try again.")
        await self.audit.record("student.create", actor=actor, entity="student", entity_id=stored["_id"], ip=ip,
                                meta={"student_code": stored["student_code"], "class_id": cls["_id"]})
        return (await self.views([stored], figures=False))[0]

    async def update(self, *, actor: dict, student_id: str, data: dict, ip: str) -> dict:
        current = await self.scope.get_student(actor, student_id)
        if "status" in data and data["status"] is not None and actor["role"] != "admin":
            raise forbidden()
        changes: dict[str, Any] = {}
        for field in ("full_name", "program", "semester", "status"):
            if data.get(field) is not None and data[field] != current.get(field):
                changes[field] = data[field]
        for field in ("phone", "address"):
            if field in data and (data[field] or None) != current.get(field):
                changes[field] = data[field] or None
        if data.get("email") and data["email"] != current["email"]:
            if current.get("user_id") is not None:
                raise invalid("email", "This student has signed up, so the email is their sign-in address and cannot change here.")
            await self._check_email_free_of_staff(data["email"])
            changes["email"] = data["email"]
        if data.get("enrollment_date") is not None:
            await self._check_enrollment_date(data["enrollment_date"])
            if date_to_datetime(data["enrollment_date"]) != current["enrollment_date"]:
                changes["enrollment_date"] = date_to_datetime(data["enrollment_date"])
        if data.get("class_id") and ObjectId(data["class_id"]) != current["class_id"]:
            cls = await self._active_class(actor, data["class_id"])
            changes["class_id"], changes["department_id"] = cls["_id"], cls["department_id"]
            if data.get("semester") is None:
                changes["semester"] = cls["semester"]
        if changes:
            changes["updated_at"] = self.clock()
            try:
                await self.repos.student_records.update(current["_id"], set_fields=changes)
            except DuplicateKeyError as exc:
                field, message = STUDENT_DUPLICATES.get(exc.index, (None, "This student conflicts with an existing record."))
                raise conflict(message, field) from None
            action = "student.update"
            meta = changed_fields(current, changes, ("full_name", "email", "class_id", "department_id", "semester", "program",
                                                     "status", "enrollment_date", "phone", "address"))
            if changes.get("status") == "inactive":
                action = "student.deactivate"
                meta["linked_account"] = await self._deactivate_linked_account(actor, current, ip)
            elif changes.get("status") == "active":
                action = "student.reactivate"
                meta["linked_account"] = await self._reactivate_linked_account(actor, current, ip)
            await self.audit.record(action, actor=actor, entity="student", entity_id=current["_id"], ip=ip, meta=meta)
        return (await self.views([await self.repos.student_records.get(current["_id"])], figures=False))[0]

    # ------------------------------------------------------------------ linked sign-in account (coordinated deactivation)
    async def _deactivate_linked_account(self, actor: dict, student: dict, ip: str) -> str:
        """Deactivating a student record also deactivates the linked sign-in account, through the same audited path as
        Users & Teachers (sessions end at once). The account is marked so reactivating the record can restore it.
        Nothing is deleted. Returns what happened, for the audit entry."""
        uid = student.get("user_id")
        if uid is None or self.users is None:
            return "none"
        user = await self.repos.users.get(str(uid))
        if user is None:
            return "missing"
        if user["account_status"] != "active":
            return f"already_{user['account_status']}"
        await self.users.update(actor=actor, user_id=str(uid), changes={"account_status": "inactive"}, ip=ip)
        await self.repos.users.update(str(uid), set_fields={DEACTIVATED_WITH_RECORD: True})
        return "deactivated"

    async def _reactivate_linked_account(self, actor: dict, student: dict, ip: str) -> str:
        """Only an account that was deactivated together with the record comes back. An account an administrator
        disabled separately stays disabled."""
        uid = student.get("user_id")
        if uid is None or self.users is None:
            return "none"
        user = await self.repos.users.get(str(uid))
        if user is None:
            return "missing"
        if user["account_status"] != "inactive" or not user.get(DEACTIVATED_WITH_RECORD):
            return "unchanged"
        await self.users.update(actor=actor, user_id=str(uid), changes={"account_status": "active"}, ip=ip)
        return "reactivated"

    async def deactivate(self, *, actor: dict, student_id: str, ip: str) -> None:
        await self.update(actor=actor, student_id=student_id, data={"status": "inactive"}, ip=ip)

    # ================================================================== profile
    async def profile(self, *, actor: dict, student_id: str, term_id: str | None = None) -> dict:
        student = await self.scope.student_for_path(actor, student_id)
        term = await self.metrics_term(term_id)
        view = (await self.views([student], term=term))[0]
        thresholds, attendance_settings = await self.thresholds()
        sid = student["_id"]
        term_figures = (await self.student_figures([sid], term))[sid]
        overall = (await self.student_figures([sid], None))[sid]
        assignments = await self.assignment_completion(student, term)
        exams = await self.repos.academic_records.find({"student_id": sid, **({"term_id": term["_id"]} if term else {})})
        exam_avg = term_figures["avg_marks"]
        att = term_figures["attendance"]
        threshold = attendance_settings["threshold"]
        indicators = [
            {"key": "attendance", "label": "Attendance",
             "status": "no_data" if att["pct"] is None else ("on_track" if att["pct"] >= threshold else "watch"),
             "detail": "No classes recorded yet." if att["pct"] is None else
             f"{att['pct']}% of {att['held']} classes ({'at or above' if att['pct'] >= threshold else 'below'} the {threshold:g}% threshold)."},
            {"key": "exams", "label": "Examination results",
             "status": "no_data" if exam_avg is None else ("watch" if category(exam_avg, thresholds) == "At Risk" else "on_track"),
             "detail": "No examination results yet." if exam_avg is None else
             f"Average {exam_avg}% across {len(exams)} result{'s' if len(exams) != 1 else ''} ({category(exam_avg, thresholds)})."},
            {"key": "assignments", "label": "Assignment submissions",
             "status": "no_data" if assignments["due"] == 0 else ("on_track" if assignments["missing"] == 0 and assignments["late"] == 0 else "watch"),
             "detail": "No assignments due yet." if assignments["due"] == 0 else
             f"{assignments['scored']} of {assignments['due']} due assignments graded, {assignments['missing']} missing, {assignments['late']} late."},
        ]
        return {
            **view,
            "term": ref_term(term),
            "kpis": {
                "attendance": {**att, "threshold": threshold, "below_threshold": att["pct"] is not None and att["pct"] < threshold},
                "attendance_all_time": overall["attendance"],
                "assignments": assignments,
                "exams": {"avg_pct": exam_avg, "results": len(exams), "category": category(exam_avg, thresholds)},
            },
            "indicators": indicators,
            "prediction": {"status": "pending", "note": "Predictions appear once a trained model is available."},
        }

    async def assignment_completion(self, student: dict, term: dict | None) -> dict:
        """Due = deadline passed, in the student's current class or already graded for them, and not due before they
        enrolled. Graded = has a score; late = submitted after the deadline; missing = due and not graded."""
        now = self.clock()
        sid = student["_id"]
        query: dict[str, Any] = {"$or": [{"class_id": student["class_id"]}, {"scores.student_id": sid}]}
        if term:
            query["term_id"] = term["_id"]
        docs = await self.repos.assignments.find(query)
        due = scored = late = on_time = 0
        pct: list[float] = []
        for a in docs:
            score = next((s for s in a["scores"] if s["student_id"] == sid), None)
            if score is not None:
                pct.append(score["marks_obtained"] / a["maximum_marks"] * 100)
            if a["deadline"] > now or (score is None and a["deadline"] < student["enrollment_date"]):
                continue
            due += 1
            if score is not None:
                scored += 1
                submitted = score.get("submitted_at")
                if submitted is not None and submitted > a["deadline"]:
                    late += 1
                elif submitted is not None:
                    on_time += 1
        return {"due": due, "scored": scored, "missing": due - scored, "late": late, "on_time": on_time,
                "completion_pct": round1(scored / due * 100) if due else None,
                "avg_pct": round1(sum(pct) / len(pct)) if pct else None}

    # ================================================================== academic history
    async def history(self, *, actor: dict, student_id: str) -> dict:
        """Per academic term: class, semester, attendance, examination and assignment averages, and per-subject rows."""
        student = await self.scope.student_for_path(actor, student_id)
        sid = student["_id"]
        thresholds, _ = await self.thresholds()
        records = await self.repos.academic_records.find({"student_id": sid}, [("exam_date", 1)])
        attendance = await self.repos.attendance.status_counts({"student_id": sid}, ("term_id", "subject_id"))
        assignments = await self.repos.assignments.find({"scores.student_id": sid})
        term_ids = {r["term_id"] for r in records} | {r["term_id"] for r in attendance} | {a["term_id"] for a in assignments}
        terms = await self.repos.terms.get_many(term_ids)
        subject_ids = {r["subject_id"] for r in records} | {r["subject_id"] for r in attendance} | {a["subject_id"] for a in assignments}
        subjects = await self.repos.subjects.get_many(subject_ids)
        classes = await self.repos.classes.get_many({r["class_id"] for r in records} | {a["class_id"] for a in assignments})

        blank = lambda: {"exam": [], "assign": [], "att": {}}  # noqa: E731
        by_term: dict[ObjectId, dict[ObjectId, dict]] = {}
        meta: dict[ObjectId, dict] = {}
        for r in records:
            by_term.setdefault(r["term_id"], {}).setdefault(r["subject_id"], blank())["exam"].append(r["marks_obtained"] / r["total_marks"] * 100)
            meta.setdefault(r["term_id"], {"class_id": r["class_id"], "semester": r["semester"]})
        for a in assignments:
            score = next(s for s in a["scores"] if s["student_id"] == sid)
            by_term.setdefault(a["term_id"], {}).setdefault(a["subject_id"], blank())["assign"].append(score["marks_obtained"] / a["maximum_marks"] * 100)
            meta.setdefault(a["term_id"], {"class_id": a["class_id"], "semester": None})
        for row in attendance:
            att = by_term.setdefault(row["term_id"], {}).setdefault(row["subject_id"], blank())["att"]
            att[row["status"]] = att.get(row["status"], 0) + row["n"]

        def mean(values: list[float]) -> float | None:
            return round1(sum(values) / len(values)) if values else None

        out = []
        for tid, by_subject in by_term.items():
            term = terms.get(tid)
            all_exam = [v for s in by_subject.values() for v in s["exam"]]
            all_assign = [v for s in by_subject.values() for v in s["assign"]]
            total_att: dict[str, int] = {}
            rows = []
            for sub_id, s in by_subject.items():
                for k, v in s["att"].items():
                    total_att[k] = total_att.get(k, 0) + v
                exam_avg = mean(s["exam"])
                rows.append({"subject": ref_subject(subjects.get(sub_id)), "exam_avg": exam_avg, "exam_count": len(s["exam"]),
                             "assignment_avg": mean(s["assign"]), "assignment_count": len(s["assign"]),
                             "attendance": attendance_summary(s["att"]), "category": category(exam_avg, thresholds)})
            rows.sort(key=lambda r: (r["subject"] or {}).get("code", ""))
            m = meta.get(tid, {})
            exam_avg = mean(all_exam)
            out.append({"term": ref_term(term), "class": ref_class(classes.get(m.get("class_id"))), "semester": m.get("semester"),
                        "exam_avg": exam_avg, "assignment_avg": mean(all_assign), "attendance": attendance_summary(total_att),
                        "category": category(exam_avg, thresholds), "subjects": rows,
                        "_start": (1, term["start_date"].isoformat()) if term else (0, "")})
        out.sort(key=lambda t: t["_start"])
        for t in out:
            t.pop("_start")
        return {"student": ref_student(student), "terms": out}

    # ================================================================== class roster
    async def roster(self, *, actor: dict, class_id: str, subject_id: str | None, term_id: str | None, status: str | None) -> dict:
        cls = await self.scope.get_class(actor, class_id)
        subject_oid = None
        if subject_id:
            subject_oid = oid_or_404(subject_id, "Subject")
            if subject_oid not in cls["subject_ids"]:
                raise invalid("subject_id", "That subject is not taught in this class.")
        term = await self.metrics_term(term_id)
        docs = await self.repos.student_records.roster(cls["_id"], status)
        figures = await self.student_figures([d["_id"] for d in docs], term, subject_oid, cls["_id"]) if docs else {}
        thresholds, attendance_settings = await self.thresholds()
        items = []
        for d in docs:
            f = figures[d["_id"]]
            items.append({"id": str(d["_id"]), "student_code": d["student_code"], "full_name": d["full_name"], "email": d["email"],
                          "status": d["status"], "attendance": f["attendance"], "attendance_pct": f["attendance"]["pct"],
                          "avg_marks": f["avg_marks"], "performance_status": category(f["avg_marks"], thresholds),
                          "below_threshold": f["attendance"]["pct"] is not None and f["attendance"]["pct"] < attendance_settings["threshold"]})
        return {"class": ref_class(cls), "term": ref_term(term), "attendance_threshold": attendance_settings["threshold"], "items": items,
                "total": len(items)}
