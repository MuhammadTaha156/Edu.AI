"""Helpers that build academic structure through the real API (as an administrator would)."""
from __future__ import annotations

from dataclasses import dataclass, field

API = "/api/v1"


@dataclass
class Actors:
    admin: dict
    teacher: dict
    other_teacher: dict
    student: dict
    headers: dict = field(default_factory=dict)


def actors(ctx) -> Actors:
    admin = ctx.make_user(email="admin@example.test", role="admin", full_name="Ada Admin")
    teacher = ctx.make_user(email="teacher@example.test", role="teacher", full_name="Meera Nair")
    other = ctx.make_user(email="teacher2@example.test", role="teacher", full_name="Rajesh Verma")
    student = ctx.make_user(email="student@example.test", role="student", full_name="Aarav Sharma")
    a = Actors(admin, teacher, other, student)
    a.headers = {
        "admin": ctx.bearer(ctx.token_for("admin@example.test")),
        "teacher": ctx.bearer(ctx.token_for("teacher@example.test")),
        "other_teacher": ctx.bearer(ctx.token_for("teacher2@example.test")),
        "student": ctx.bearer(ctx.token_for("student@example.test")),
    }
    return a


def ok(response, status=200):
    assert response.status_code == status, f"{response.status_code}: {response.text}"
    return response.json()


def department(ctx, a: Actors, name="Computer Science", code="CS", **extra):
    return ok(ctx.client.post(f"{API}/departments", headers=a.headers["admin"], json={"name": name, "code": code, **extra}), 201)


def subject(ctx, a: Actors, department_id, code="CS301", name="Data Structures", **extra):
    body = {"code": code, "name": name, "department_id": department_id, **extra}
    return ok(ctx.client.post(f"{API}/subjects", headers=a.headers["admin"], json=body), 201)


def term(ctx, a: Actors, academic_year="2025-26", term_name="Fall", start="2025-08-01", end="2025-12-20", **extra):
    body = {"academic_year": academic_year, "term": term_name, "start_date": start, "end_date": end, **extra}
    return ok(ctx.client.post(f"{API}/terms", headers=a.headers["admin"], json=body), 201)


def klass(ctx, a: Actors, department_id, class_name="CS-301", section="A", academic_year="2025-26", semester=5,
          teacher_ids=(), subject_ids=(), status=201):
    body = {"class_name": class_name, "section": section, "department_id": department_id, "semester": semester,
            "academic_year": academic_year, "teacher_ids": list(teacher_ids), "subject_ids": list(subject_ids)}
    response = ctx.client.post(f"{API}/classes", headers=a.headers["admin"], json=body)
    return ok(response, status) if status else response


def basic_structure(ctx, a: Actors) -> dict:
    """One department, one subject, one term and one class taught by `a.teacher`."""
    dep = department(ctx, a)
    sub = subject(ctx, a, dep["id"])
    t = term(ctx, a, is_current=True)
    cls = klass(ctx, a, dep["id"], teacher_ids=[str(a.teacher["_id"])], subject_ids=[sub["id"]])
    return {"department": dep, "subject": sub, "term": t, "class": cls}


def field_error(response) -> str:
    details = response.json()["error"]["details"]
    return details[0]["field"] if details else ""
