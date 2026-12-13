"""Academic structure use cases (Phase 4): departments, subjects, academic terms, classes.

Authorization (implementation_plan.md 10.3): reads are open to administrators and teachers (terms to every signed-in
role); writes are administrator only. Teachers only ever see classes they are assigned to.

Relationship rules enforced here (MongoDB does not enforce references):
- New references must point to existing ACTIVE records (department, subjects, teachers, department head).
- References that already exist may stay when the target is later deactivated: nothing is ever deleted or cascaded.
- A class's academic year must have at least one academic term.
- Academic terms in the same institution never overlap, and at most one is current (also enforced by an index).
"""
from __future__ import annotations

from datetime import date
from typing import Any

from bson import ObjectId

from app.core.clock import Clock
from app.repositories.base import DuplicateKeyError
from app.repositories.collection import contains_text
from app.repositories.container import Repositories
from app.services.audit import AuditService, changed_fields
from app.services.common import (
    as_oid_list,
    conflict,
    conflict_for_index,
    date_to_datetime,
    datetime_to_date,
    invalid,
    not_found,
    oid_or_404,
    ref_department,
    ref_subject,
    ref_user,
)


class AcademicService:
    def __init__(self, *, repos: Repositories, audit: AuditService, clock: Clock) -> None:
        self.repos = repos
        self.audit = audit
        self.clock = clock

    # ================================================================== shared checks
    async def _active_department(self, department_id: str, field: str = "department_id") -> dict:
        doc = await self.repos.departments.get(department_id)
        if doc is None:
            raise invalid(field, "Department not found.")
        if doc["status"] != "active":
            raise invalid(field, "That department is inactive.")
        return doc

    async def _head_user(self, user_id: str) -> ObjectId:
        users = await self.repos.users.get_many([user_id])
        user = users.get(ObjectId(user_id))
        if user is None:
            raise invalid("head_user_id", "User not found.")
        if user["role"] not in ("admin", "teacher") or user["account_status"] != "active":
            raise invalid("head_user_id", "The head must be an active teacher or administrator.")
        return user["_id"]

    async def _check_new_teachers(self, ids: list[ObjectId]) -> None:
        if not ids:
            return
        found = await self.repos.users.get_many(ids)
        for oid in ids:
            user = found.get(oid)
            if user is None:
                raise invalid("teacher_ids", f"User {oid} not found.")
            if user["role"] != "teacher":
                raise invalid("teacher_ids", f"{user['full_name']} is not a teacher.")
            if user["account_status"] != "active":
                raise invalid("teacher_ids", f"{user['full_name']} is not an active account.")

    async def _check_new_subjects(self, ids: list[ObjectId]) -> None:
        if not ids:
            return
        found = await self.repos.subjects.get_many(ids)
        for oid in ids:
            subject = found.get(oid)
            if subject is None:
                raise invalid("subject_ids", f"Subject {oid} not found.")
            if subject["status"] != "active":
                raise invalid("subject_ids", f"Subject {subject['code']} is inactive.")

    # ================================================================== departments
    async def department_views(self, docs: list[dict]) -> list[dict]:
        heads = await self.repos.users.get_many([d["head_user_id"] for d in docs if d.get("head_user_id")])
        return [
            {"id": str(d["_id"]), "name": d["name"], "code": d["code"], "status": d["status"],
             "head": ref_user(heads.get(d.get("head_user_id"))), "created_at": d["created_at"], "updated_at": d["updated_at"]}
            for d in docs
        ]

    async def list_departments(self, *, q: str | None, status: str | None, skip: int, limit: int):
        query: dict[str, Any] = {}
        if status:
            query["status"] = status
        if q:
            query["$or"] = [{"name": contains_text(q)}, {"code": contains_text(q)}]
        docs, total = await self.repos.departments.list(query, [("name", 1)], skip, limit)
        return await self.department_views(docs), total

    async def create_department(self, *, actor: dict, data: dict, ip: str) -> dict:
        now = self.clock()
        doc = {"name": data["name"], "code": data["code"], "status": "active", "head_user_id": None,
               "created_at": now, "updated_at": now}
        if data.get("head_user_id"):
            doc["head_user_id"] = await self._head_user(data["head_user_id"])
        try:
            stored = await self.repos.departments.insert(doc)
        except DuplicateKeyError as exc:
            raise conflict_for_index(exc.index) from None
        await self.audit.record("department.create", actor=actor, entity="department", entity_id=stored["_id"], ip=ip,
                                meta={"code": stored["code"], "name": stored["name"]})
        return (await self.department_views([stored]))[0]

    async def update_department(self, *, actor: dict, department_id: str, data: dict, ip: str) -> dict:
        oid = oid_or_404(department_id, "Department")
        current = await self.repos.departments.get(oid)
        if current is None:
            raise not_found("Department")
        changes: dict[str, Any] = {k: data[k] for k in ("name", "code", "status") if data.get(k) is not None}
        if "head_user_id" in data:
            changes["head_user_id"] = await self._head_user(data["head_user_id"]) if data["head_user_id"] else None
        if changes:
            changes["updated_at"] = self.clock()
            try:
                await self.repos.departments.update(oid, set_fields=changes)
            except DuplicateKeyError as exc:
                raise conflict_for_index(exc.index) from None
            await self.audit.record("department.update", actor=actor, entity="department", entity_id=oid, ip=ip,
                                    meta=changed_fields(current, changes, ("name", "code", "status", "head_user_id")))
        return (await self.department_views([await self.repos.departments.get(oid)]))[0]

    # ================================================================== subjects
    async def subject_views(self, docs: list[dict]) -> list[dict]:
        departments = await self.repos.departments.get_many([d["department_id"] for d in docs])
        return [
            {"id": str(d["_id"]), "code": d["code"], "name": d["name"],
             "department": ref_department(departments.get(d["department_id"])),
             "credit_hours": d.get("credit_hours"), "status": d["status"], "created_at": d["created_at"], "updated_at": d["updated_at"]}
            for d in docs
        ]

    async def list_subjects(self, *, q: str | None, department_id: str | None, status: str | None, skip: int, limit: int):
        query: dict[str, Any] = {}
        if department_id:
            query["department_id"] = oid_or_404(department_id, "Department")
        if status:
            query["status"] = status
        if q:
            query["$or"] = [{"name": contains_text(q)}, {"code": contains_text(q)}]
        docs, total = await self.repos.subjects.list(query, [("code", 1)], skip, limit)
        return await self.subject_views(docs), total

    async def create_subject(self, *, actor: dict, data: dict, ip: str) -> dict:
        department = await self._active_department(data["department_id"])
        now = self.clock()
        doc = {"code": data["code"], "name": data["name"], "department_id": department["_id"],
               "credit_hours": data.get("credit_hours"), "status": "active", "created_at": now, "updated_at": now}
        try:
            stored = await self.repos.subjects.insert(doc)
        except DuplicateKeyError as exc:
            raise conflict_for_index(exc.index) from None
        await self.audit.record("subject.create", actor=actor, entity="subject", entity_id=stored["_id"], ip=ip,
                                meta={"code": stored["code"], "department": department["code"]})
        return (await self.subject_views([stored]))[0]

    async def update_subject(self, *, actor: dict, subject_id: str, data: dict, ip: str) -> dict:
        oid = oid_or_404(subject_id, "Subject")
        current = await self.repos.subjects.get(oid)
        if current is None:
            raise not_found("Subject")
        changes: dict[str, Any] = {k: data[k] for k in ("code", "name", "status") if data.get(k) is not None}
        if "credit_hours" in data:
            changes["credit_hours"] = data["credit_hours"]
        if data.get("department_id") and ObjectId(data["department_id"]) != current["department_id"]:
            changes["department_id"] = (await self._active_department(data["department_id"]))["_id"]
        if changes:
            changes["updated_at"] = self.clock()
            try:
                await self.repos.subjects.update(oid, set_fields=changes)
            except DuplicateKeyError as exc:
                raise conflict_for_index(exc.index) from None
            await self.audit.record("subject.update", actor=actor, entity="subject", entity_id=oid, ip=ip,
                                    meta=changed_fields(current, changes, ("code", "name", "status", "credit_hours", "department_id")))
        return (await self.subject_views([await self.repos.subjects.get(oid)]))[0]

    # ================================================================== academic terms
    @staticmethod
    def term_view(d: dict) -> dict:
        return {"id": str(d["_id"]), "academic_year": d["academic_year"], "term": d["term"], "label": d["label"],
                "start_date": datetime_to_date(d["start_date"]), "end_date": datetime_to_date(d["end_date"]),
                "is_current": bool(d["is_current"]), "created_at": d["created_at"], "updated_at": d["updated_at"]}

    @staticmethod
    def _check_term_dates(academic_year: str, start: date, end: date) -> None:
        if end <= start:
            raise invalid("end_date", "end_date must be after start_date.")
        if (end - start).days > 366:
            raise invalid("end_date", "A term cannot be longer than a year.")
        first = int(academic_year[:4])
        for field, value in (("start_date", start), ("end_date", end)):
            if value.year not in (first, first + 1):
                raise invalid(field, f"Dates must fall within academic year {academic_year} ({first} or {first + 1}).")

    async def _check_no_overlap(self, start: date, end: date, exclude_id: Any = None) -> None:
        other = await self.repos.terms.overlapping(date_to_datetime(start), date_to_datetime(end), exclude_id)
        if other is not None:
            raise conflict(f"These dates overlap with {other['label']}.", "start_date")

    async def list_terms(self, *, academic_year: str | None, is_current: bool | None, skip: int, limit: int):
        query: dict[str, Any] = {}
        if academic_year:
            query["academic_year"] = academic_year
        if is_current is not None:
            query["is_current"] = is_current
        docs, total = await self.repos.terms.list(query, [("start_date", -1)], skip, limit)
        return [self.term_view(d) for d in docs], total

    async def current_term(self) -> dict | None:
        doc = await self.repos.terms.current()
        return self.term_view(doc) if doc else None

    async def create_term(self, *, actor: dict, data: dict, ip: str) -> dict:
        start, end = data["start_date"], data["end_date"]
        self._check_term_dates(data["academic_year"], start, end)
        await self._check_no_overlap(start, end)
        now = self.clock()
        doc = {"academic_year": data["academic_year"], "term": data["term"],
               "label": data.get("label") or f"{data['term']} {data['academic_year']}",
               "start_date": date_to_datetime(start), "end_date": date_to_datetime(end), "is_current": False,
               "created_at": now, "updated_at": now}
        try:
            stored = await self.repos.terms.insert(doc)
            if data.get("is_current"):
                await self.repos.terms.make_current(stored["_id"], now)
        except DuplicateKeyError as exc:
            raise conflict_for_index(exc.index) from None
        await self.audit.record("term.create", actor=actor, entity="academic_term", entity_id=stored["_id"], ip=ip,
                                meta={"label": doc["label"], "is_current": bool(data.get("is_current"))})
        return self.term_view(await self.repos.terms.get(stored["_id"]))

    async def update_term(self, *, actor: dict, term_id: str, data: dict, ip: str) -> dict:
        oid = oid_or_404(term_id, "Academic term")
        current = await self.repos.terms.get(oid)
        if current is None:
            raise not_found("Academic term")
        now = self.clock()
        changes: dict[str, Any] = {}
        if data.get("label") is not None:
            changes["label"] = data["label"]
        if data.get("start_date") is not None or data.get("end_date") is not None:
            start = data.get("start_date") or datetime_to_date(current["start_date"])
            end = data.get("end_date") or datetime_to_date(current["end_date"])
            self._check_term_dates(current["academic_year"], start, end)
            await self._check_no_overlap(start, end, exclude_id=oid)
            changes["start_date"], changes["end_date"] = date_to_datetime(start), date_to_datetime(end)
        try:
            if changes:
                changes["updated_at"] = now
                await self.repos.terms.update(oid, set_fields=changes)
            if data.get("is_current") is True and not current["is_current"]:
                await self.repos.terms.make_current(oid, now)
                changes["is_current"] = True
            elif data.get("is_current") is False and current["is_current"]:
                await self.repos.terms.update(oid, set_fields={"is_current": False, "updated_at": now})
                changes["is_current"] = False
        except DuplicateKeyError as exc:
            raise conflict_for_index(exc.index) from None
        if changes:
            await self.audit.record("term.update", actor=actor, entity="academic_term", entity_id=oid, ip=ip,
                                    meta=changed_fields(current, changes, ("label", "start_date", "end_date", "is_current")))
        return self.term_view(await self.repos.terms.get(oid))

    # ================================================================== classes
    async def _class_views(self, docs: list[dict], detail: bool = False) -> list[dict]:
        departments = await self.repos.departments.get_many([d["department_id"] for d in docs])
        counts = await self.repos.students.count_by_class([d["_id"] for d in docs])
        teachers: dict = {}
        subjects: dict = {}
        if detail:
            teachers = await self.repos.users.get_many([t for d in docs for t in d["teacher_ids"]])
            subjects = await self.repos.subjects.get_many([s for d in docs for s in d["subject_ids"]])
        out = []
        for d in docs:
            view = {"id": str(d["_id"]), "class_name": d["class_name"], "section": d["section"],
                    "department": ref_department(departments.get(d["department_id"])), "semester": d["semester"],
                    "academic_year": d["academic_year"], "status": d["status"],
                    "teacher_count": len(d["teacher_ids"]), "subject_count": len(d["subject_ids"]),
                    "student_count": counts.get(d["_id"], 0), "created_at": d["created_at"], "updated_at": d["updated_at"]}
            if detail:
                view["teachers"] = [ref_user(teachers[t]) for t in d["teacher_ids"] if t in teachers]
                view["subjects"] = [ref_subject(subjects[s]) for s in d["subject_ids"] if s in subjects]
            out.append(view)
        return out

    async def list_classes(self, *, actor: dict, q: str | None, department_id: str | None, academic_year: str | None,
                           semester: int | None, status: str | None, teacher_id: str | None, skip: int, limit: int):
        query: dict[str, Any] = {}
        if actor["role"] == "teacher":
            query["teacher_ids"] = actor["_id"]  # teachers only ever see their own classes
        elif teacher_id:
            query["teacher_ids"] = oid_or_404(teacher_id, "Teacher")
        if department_id:
            query["department_id"] = oid_or_404(department_id, "Department")
        if academic_year:
            query["academic_year"] = academic_year
        if semester is not None:
            query["semester"] = semester
        if status:
            query["status"] = status
        if q:
            query["class_name"] = contains_text(q)
        docs, total = await self.repos.classes.list(query, [("academic_year", -1), ("class_name", 1), ("section", 1)], skip, limit)
        return await self._class_views(docs), total

    async def get_class(self, *, actor: dict, class_id: str) -> dict:
        oid = oid_or_404(class_id, "Class")
        doc = await self.repos.classes.get(oid)
        # A teacher who is not assigned gets the same answer as for a class that does not exist.
        if doc is None or (actor["role"] == "teacher" and actor["_id"] not in doc["teacher_ids"]):
            raise not_found("Class")
        return (await self._class_views([doc], detail=True))[0]

    async def create_class(self, *, actor: dict, data: dict, ip: str) -> dict:
        department = await self._active_department(data["department_id"])
        if not await self.repos.terms.academic_year_exists(data["academic_year"]):
            raise invalid("academic_year", "No academic term exists for this academic year. Create the term first.")
        teacher_ids, subject_ids = as_oid_list(data.get("teacher_ids", [])), as_oid_list(data.get("subject_ids", []))
        await self._check_new_teachers(teacher_ids)
        await self._check_new_subjects(subject_ids)
        now = self.clock()
        doc = {"class_name": data["class_name"], "section": data["section"], "department_id": department["_id"],
               "semester": data["semester"], "academic_year": data["academic_year"], "teacher_ids": teacher_ids,
               "subject_ids": subject_ids, "status": "active", "created_at": now, "updated_at": now}
        try:
            stored = await self.repos.classes.insert(doc)
        except DuplicateKeyError as exc:
            raise conflict_for_index(exc.index) from None
        await self.audit.record("class.create", actor=actor, entity="class", entity_id=stored["_id"], ip=ip,
                                meta={"class_name": doc["class_name"], "section": doc["section"], "academic_year": doc["academic_year"],
                                      "teachers": len(teacher_ids), "subjects": len(subject_ids)})
        return (await self._class_views([stored], detail=True))[0]

    async def update_class(self, *, actor: dict, class_id: str, data: dict, ip: str) -> dict:
        oid = oid_or_404(class_id, "Class")
        current = await self.repos.classes.get(oid)
        if current is None:
            raise not_found("Class")
        changes: dict[str, Any] = {k: data[k] for k in ("class_name", "section", "semester", "status") if data.get(k) is not None}
        if data.get("department_id") and ObjectId(data["department_id"]) != current["department_id"]:
            changes["department_id"] = (await self._active_department(data["department_id"]))["_id"]
        if data.get("academic_year") and data["academic_year"] != current["academic_year"]:
            if not await self.repos.terms.academic_year_exists(data["academic_year"]):
                raise invalid("academic_year", "No academic term exists for this academic year. Create the term first.")
            changes["academic_year"] = data["academic_year"]
        if data.get("teacher_ids") is not None:
            new = as_oid_list(data["teacher_ids"])
            await self._check_new_teachers([t for t in new if t not in current["teacher_ids"]])
            changes["teacher_ids"] = new
        if data.get("subject_ids") is not None:
            new = as_oid_list(data["subject_ids"])
            await self._check_new_subjects([s for s in new if s not in current["subject_ids"]])
            changes["subject_ids"] = new
        if changes:
            changes["updated_at"] = self.clock()
            try:
                await self.repos.classes.update(oid, set_fields=changes)
            except DuplicateKeyError as exc:
                raise conflict_for_index(exc.index) from None
            meta = changed_fields(current, changes, ("class_name", "section", "semester", "status", "department_id", "academic_year"))
            for field in ("teacher_ids", "subject_ids"):
                if field in changes:
                    added = [x for x in changes[field] if x not in current[field]]
                    removed = [x for x in current[field] if x not in changes[field]]
                    if added or removed:
                        meta[field] = {"added": [str(x) for x in added], "removed": [str(x) for x in removed]}
            await self.audit.record("class.update", actor=actor, entity="class", entity_id=oid, ip=ip, meta=meta)
        return (await self._class_views([await self.repos.classes.get(oid)], detail=True))[0]
