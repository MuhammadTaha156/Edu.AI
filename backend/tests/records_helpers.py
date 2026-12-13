"""Phase 5 test helpers: a fixed clock, academic structure and students built through the real API.

The clock is pinned to Wednesday 18 November 2026, 10:00 UTC, inside the Fall 2026-27 term (1 Aug to 20 Dec 2026),
so entry windows (current/previous week or month) are deterministic.
"""
from __future__ import annotations

from datetime import datetime, timezone

from tests.structure_helpers import API, actors, department, klass, ok, subject, term

NOW = datetime(2026, 11, 18, 10, 0, tzinfo=timezone.utc)  # a Wednesday


def pin_clock(ctx, when: datetime = NOW) -> None:
    ctx.clock._now = when


def world(ctx) -> dict:
    """Admin, two teachers, a student user; CS department, two subjects, the current term and two classes:
    class A taught by `teacher` (both subjects), class B taught by `other_teacher`."""
    pin_clock(ctx)
    a = actors(ctx)
    dep = department(ctx, a)
    s1 = subject(ctx, a, dep["id"], code="CS301", name="Data Structures")
    s2 = subject(ctx, a, dep["id"], code="CS302", name="Algorithms")
    t = term(ctx, a, academic_year="2026-27", term_name="Fall", start="2026-08-01", end="2026-12-20", is_current=True)
    cls_a = klass(ctx, a, dep["id"], class_name="CS-301", section="A", academic_year="2026-27", semester=5,
                  teacher_ids=[str(a.teacher["_id"])], subject_ids=[s1["id"], s2["id"]])
    cls_b = klass(ctx, a, dep["id"], class_name="CS-301", section="B", academic_year="2026-27", semester=5,
                  teacher_ids=[str(a.other_teacher["_id"])], subject_ids=[s1["id"]])
    return {"a": a, "department": dep, "s1": s1, "s2": s2, "term": t, "class_a": cls_a, "class_b": cls_b}


def new_student(ctx, w, *, name="Aarav Sharma", email=None, class_key="class_a", as_role="admin", enrollment="2026-08-01", **extra):
    body = {"full_name": name, "email": email or f"{name.split()[0].lower()}@student.test", "class_id": w[class_key]["id"],
            "program": "B.Tech CSE", "enrollment_date": enrollment, **extra}
    return ok(ctx.client.post(f"{API}/students", headers=w["a"].headers[as_role], json=body), 201)


def roster(ctx, w, n: int, class_key="class_a", prefix="Student") -> list[dict]:
    return [new_student(ctx, w, name=f"{prefix} {chr(65 + i)}{class_key[-1]}", email=f"{prefix.lower()}{i}{class_key[-1]}@student.test",
                        class_key=class_key) for i in range(n)]


def link_account(ctx, student: dict, user: dict) -> None:
    """Link a student record to a user account directly (what email verification does in Phase 3)."""
    from bson import ObjectId

    ctx.repos.students.docs[ObjectId(student["id"])]["user_id"] = user["_id"]


def advance(ctx, w, **delta) -> None:
    """Move the clock and sign everyone in again (tokens last 60 minutes)."""
    ctx.clock.advance(**delta)
    for role, email in (("admin", "admin@example.test"), ("teacher", "teacher@example.test"),
                        ("other_teacher", "teacher2@example.test"), ("student", "student@example.test")):
        w["a"].headers[role] = ctx.bearer(ctx.token_for(email))


def audit_actions(ctx) -> list[str]:
    return [e["action"] for e in ctx.repos.audit.entries]
