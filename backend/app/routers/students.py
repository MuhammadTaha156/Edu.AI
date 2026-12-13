"""Students and class rosters (implementation_plan.md 10.4; roster moved here from Phase 4).

Roles: list, create, edit for administrators and teachers (teachers: their classes only); deactivate for
administrators; a profile and history for administrators, the student's teachers, and the student (`me`).
"""
from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request, Response

from app.core.deps import AdminUser, CurrentUser, StaffUser, client_ip
from app.core.pagination import Paging
from app.schemas.students import StudentCreate, StudentUpdate
from app.services.students_service import ref_term

router = APIRouter(prefix="/api/v1", tags=["students"])

ObjectIdQuery = Annotated[str | None, Query(pattern=r"^[0-9a-fA-F]{24}$")]


def get_students_service(request: Request):
    return request.app.state.students


Students = Annotated[object, Depends(get_students_service)]


@router.get("/students")
async def list_students(
    user: StaffUser,
    svc: Students,
    paging: Paging,
    q: Annotated[str | None, Query(max_length=100)] = None,
    department_id: ObjectIdQuery = None,
    class_id: ObjectIdQuery = None,
    semester: Annotated[int | None, Query(ge=1, le=12)] = None,
    status: Literal["active", "inactive"] | None = None,
    performance: Literal["At Risk", "Average", "Good"] | None = None,
):
    """Teachers receive only students of the classes they teach. Figures cover the current academic term."""
    items, total, term = await svc.list(actor=user, q=q, department_id=department_id, class_id=class_id, semester=semester,
                                        status=status, performance=performance, skip=paging.skip, limit=paging.page_size)
    return {"items": items, "total": total, "page": paging.page, "page_size": paging.page_size, "metrics_term": ref_term(term)}


@router.post("/students", status_code=201)
async def create_student(body: StudentCreate, request: Request, user: StaffUser, svc: Students):
    """Creates the student record only. The student creates their own sign-in later by registering (D-01)."""
    return await svc.create(actor=user, data=body.model_dump(), ip=client_ip(request))


@router.get("/students/{student_id}")
async def get_student(student_id: str, user: CurrentUser, svc: Students, term_id: ObjectIdQuery = None):
    """Profile with KPIs and indicators. Students use `me`."""
    return await svc.profile(actor=user, student_id=student_id, term_id=term_id)


@router.get("/students/{student_id}/history")
async def student_history(student_id: str, user: CurrentUser, svc: Students):
    return await svc.history(actor=user, student_id=student_id)


@router.patch("/students/{student_id}")
async def update_student(student_id: str, body: StudentUpdate, request: Request, user: StaffUser, svc: Students):
    return await svc.update(actor=user, student_id=student_id, data=body.model_dump(exclude_unset=True), ip=client_ip(request))


@router.delete("/students/{student_id}", status_code=204)
async def deactivate_student(student_id: str, request: Request, admin: AdminUser, svc: Students):
    """Soft delete: the record becomes inactive. Attendance, marks and scores are kept."""
    await svc.deactivate(actor=admin, student_id=student_id, ip=client_ip(request))
    return Response(status_code=204)


@router.get("/classes/{class_id}/students")
async def class_roster(class_id: str, user: StaffUser, svc: Students, subject_id: ObjectIdQuery = None, term_id: ObjectIdQuery = None,
                       status: Literal["active", "inactive"] | None = "active"):
    """Roster with attendance % (for the subject if given) and average marks, for the term (default: current)."""
    return await svc.roster(actor=user, class_id=class_id, subject_id=subject_id, term_id=term_id, status=status)
