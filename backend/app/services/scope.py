"""Teacher and student scoping, reused by every Phase 5 service (implementation_plan.md Phase 5 "teacher-scope helper").

Rules
- Administrators see every class and student.
- A teacher sees a class only if they are in its `teacher_ids`, and a student only if the student's CURRENT class is
  one of those classes. Anything else answers 404 (as if it did not exist), so a teacher cannot probe for other
  classes' students.
- A student sees only their own student record (the one linked to their account by email verification).
- Classes have no per-subject teacher mapping, so a teacher assigned to a class may record any of its subjects.
"""
from __future__ import annotations

from typing import Any

from bson import ObjectId

from app.core.errors import AppError
from app.repositories.container import Repositories
from app.services.common import not_found, oid_or_404

def forbidden() -> AppError:
    return AppError(403, "FORBIDDEN", "You do not have permission to do this.")


class Scope:
    def __init__(self, repos: Repositories) -> None:
        self.repos = repos

    async def teacher_class_ids(self, teacher: dict) -> list[ObjectId]:
        docs = await self.repos.classes.find({"teacher_ids": teacher["_id"]})
        return [d["_id"] for d in docs]

    async def class_filter(self, actor: dict) -> dict:
        """Extra query restricting a class-scoped collection (field `class_id`) to what the actor may read."""
        if actor["role"] == "admin":
            return {}
        if actor["role"] == "teacher":
            return {"class_id": {"$in": await self.teacher_class_ids(actor)}}
        raise forbidden()

    async def get_class(self, actor: dict, class_id: Any) -> dict:
        """The class, if the actor (admin or assigned teacher) may use it."""
        oid = oid_or_404(class_id, "Class")
        doc = await self.repos.classes.get(oid)
        if actor["role"] == "student":
            raise forbidden()
        if doc is None or (actor["role"] == "teacher" and actor["_id"] not in doc["teacher_ids"]):
            raise not_found("Class")
        return doc

    async def teaching_class(self, actor: dict, class_id: Any) -> dict:
        """The class, if the actor is a teacher assigned to it (for recording attendance, marks, participation)."""
        if actor["role"] != "teacher":
            raise forbidden()
        return await self.get_class(actor, class_id)

    async def own_student(self, actor: dict) -> dict:
        student = await self.repos.students.get_by_user_id(str(actor["_id"]))
        if student is None:
            raise not_found("Student record")
        return student

    async def get_student(self, actor: dict, student_id: Any) -> dict:
        """The student, if the actor may read them (admin; teacher of their current class; the student themself)."""
        oid = oid_or_404(student_id, "Student")
        doc = await self.repos.student_records.get(oid)
        if doc is None:
            raise not_found("Student")
        if actor["role"] == "admin":
            return doc
        if actor["role"] == "teacher":
            cls = await self.repos.classes.get(doc["class_id"])
            if cls is None or actor["_id"] not in cls["teacher_ids"]:
                raise not_found("Student")
            return doc
        if doc.get("user_id") != actor["_id"]:
            raise not_found("Student")
        return doc

    async def student_for_path(self, actor: dict, student_id: str) -> dict:
        """`me` means the signed-in student's own record."""
        if student_id == "me":
            if actor["role"] != "student":
                raise not_found("Student")
            return await self.own_student(actor)
        return await self.get_student(actor, student_id)
