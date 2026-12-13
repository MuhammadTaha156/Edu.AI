"""Attendance, assignments, examinations and engagement endpoints (implementation_plan.md 10.5, 10.6).

Role checks at this layer are coarse (signed in / staff / administrator). The services apply the fine rules:
recording is for teachers assigned to the class, reading is scoped to the actor's classes or own record.
"""
from __future__ import annotations

from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request

from app.core.deps import AdminUser, CurrentUser, StaffUser, client_ip
from app.core.pagination import Paging
from app.schemas.records import (
    AssignmentCreate,
    AssignmentUpdate,
    AttendanceSheet,
    EngagementCorrection,
    ExamSessionCreate,
    ParticipationSheet,
    RecordCorrection,
    ScoresUpdate,
    SessionResults,
    StudyHoursReport,
)

router = APIRouter(prefix="/api/v1", tags=["academic records"])

ObjectIdQuery = Annotated[str | None, Query(pattern=r"^[0-9a-fA-F]{24}$")]
RequiredId = Annotated[str, Query(pattern=r"^[0-9a-fA-F]{24}$")]
ExamType = Literal["quiz", "midterm", "final", "previous"]


def _svc(name: str):
    def get(request: Request):
        return getattr(request.app.state, name)

    return Depends(get)


Attendance = Annotated[object, _svc("attendance")]
Assignments = Annotated[object, _svc("assignments")]
Records = Annotated[object, _svc("academic_records")]
Engagement = Annotated[object, _svc("engagement")]


def page(items, total, paging):
    return {"items": items, "total": total, "page": paging.page, "page_size": paging.page_size}


# ============================================================================ attendance
@router.post("/attendance")
async def save_attendance(body: AttendanceSheet, request: Request, user: StaffUser, svc: Attendance):
    """Save a whole class sheet for one subject and date (assigned teacher). Saving again replaces the statuses."""
    return await svc.save_sheet(actor=user, data=body.model_dump(), ip=client_ip(request))


@router.get("/attendance")
async def list_attendance(user: StaffUser, svc: Attendance, paging: Paging, class_id: ObjectIdQuery = None,
                          subject_id: ObjectIdQuery = None, date_from: date | None = None, date_to: date | None = None):
    items, total = await svc.list(actor=user, class_id=class_id, subject_id=subject_id, date_from=date_from, date_to=date_to,
                                  skip=paging.skip, limit=paging.page_size)
    return page(items, total, paging)


@router.get("/attendance/class-summary")
async def attendance_class_summary(user: StaffUser, svc: Attendance, class_id: RequiredId, subject_id: RequiredId, day: Annotated[date, Query(alias="date")]):
    return await svc.class_summary(actor=user, class_id=class_id, subject_id=subject_id, day=day)


@router.get("/attendance/student/{student_id}")
async def attendance_history(student_id: str, user: CurrentUser, svc: Attendance, paging: Paging,
                             subject_id: ObjectIdQuery = None, term_id: ObjectIdQuery = None):
    items, total = await svc.student_history(actor=user, student_id=student_id, subject_id=subject_id, term_id=term_id,
                                             skip=paging.skip, limit=paging.page_size)
    return page(items, total, paging)


@router.get("/attendance/summary/{student_id}")
async def attendance_summary(student_id: str, user: CurrentUser, svc: Attendance, term_id: ObjectIdQuery = None):
    return await svc.student_summary(actor=user, student_id=student_id, term_id=term_id)


# ============================================================================ assignments
@router.post("/assignments", status_code=201)
async def create_assignment(body: AssignmentCreate, request: Request, user: StaffUser, svc: Assignments):
    return await svc.create(actor=user, data=body.model_dump(), ip=client_ip(request))


@router.get("/assignments")
async def list_assignments(user: StaffUser, svc: Assignments, paging: Paging, class_id: ObjectIdQuery = None,
                           subject_id: ObjectIdQuery = None, term_id: ObjectIdQuery = None,
                           status: Literal["active", "grading", "completed"] | None = None):
    items, total = await svc.list(actor=user, class_id=class_id, subject_id=subject_id, term_id=term_id, status=status,
                                  skip=paging.skip, limit=paging.page_size)
    return page(items, total, paging)


@router.get("/assignments/student/{student_id}")
async def student_assignments(student_id: str, user: CurrentUser, svc: Assignments, term_id: ObjectIdQuery = None):
    return await svc.for_student(actor=user, student_id=student_id, term_id=term_id)


@router.get("/assignments/{assignment_id}")
async def get_assignment(assignment_id: str, user: StaffUser, svc: Assignments):
    return await svc.detail(actor=user, assignment_id=assignment_id)


@router.patch("/assignments/{assignment_id}")
async def update_assignment(assignment_id: str, body: AssignmentUpdate, request: Request, user: StaffUser, svc: Assignments):
    return await svc.update(actor=user, assignment_id=assignment_id, data=body.model_dump(exclude_unset=True), ip=client_ip(request))


@router.put("/assignments/{assignment_id}/scores")
async def save_scores(assignment_id: str, body: ScoresUpdate, request: Request, user: StaffUser, svc: Assignments):
    """Enter or change scores in bulk (assigned teacher). `marks_obtained: null` removes a score."""
    return await svc.save_scores(actor=user, assignment_id=assignment_id, entries=body.model_dump()["scores"], ip=client_ip(request))


# ============================================================================ examinations / academic records
@router.post("/academic-records", status_code=201)
async def create_exam_session(body: ExamSessionCreate, request: Request, user: StaffUser, svc: Records):
    """Enter results for one exam session. The server creates the shared `exam_group_id`."""
    return await svc.create_session(actor=user, data=body.model_dump(), ip=client_ip(request))


@router.get("/academic-records/exams")
async def list_exam_sessions(user: StaffUser, svc: Records, paging: Paging, class_id: ObjectIdQuery = None,
                             subject_id: ObjectIdQuery = None, term_id: ObjectIdQuery = None, exam_type: ExamType | None = None):
    items, total = await svc.sessions(actor=user, class_id=class_id, subject_id=subject_id, term_id=term_id, exam_type=exam_type,
                                      skip=paging.skip, limit=paging.page_size)
    return page(items, total, paging)


@router.get("/academic-records/exams/{exam_group_id}")
async def get_exam_session(exam_group_id: str, user: StaffUser, svc: Records):
    return await svc.session_detail(actor=user, exam_group_id=exam_group_id)


@router.put("/academic-records/exams/{exam_group_id}/records")
async def save_session_results(exam_group_id: str, body: SessionResults, request: Request, user: StaffUser, svc: Records):
    """Add results for students not yet recorded and correct changed marks (each correction is audited)."""
    return await svc.save_session_records(actor=user, exam_group_id=exam_group_id, entries=body.model_dump()["records"],
                                          ip=client_ip(request))


@router.get("/academic-records")
async def list_academic_records(user: StaffUser, svc: Records, paging: Paging, class_id: ObjectIdQuery = None,
                                subject_id: ObjectIdQuery = None, term_id: ObjectIdQuery = None, exam_type: ExamType | None = None):
    items, total = await svc.list(actor=user, class_id=class_id, subject_id=subject_id, term_id=term_id, exam_type=exam_type,
                                  skip=paging.skip, limit=paging.page_size)
    return page(items, total, paging)


@router.get("/academic-records/student/{student_id}")
async def student_results(student_id: str, user: CurrentUser, svc: Records, term_id: ObjectIdQuery = None,
                          exam_type: ExamType | None = None):
    return await svc.for_student(actor=user, student_id=student_id, term_id=term_id, exam_type=exam_type)


@router.patch("/academic-records/{record_id}")
async def correct_record(record_id: str, body: RecordCorrection, request: Request, user: StaffUser, svc: Records):
    return await svc.correct(actor=user, record_id=record_id, marks_obtained=body.marks_obtained, reason=body.reason,
                             ip=client_ip(request))


# ============================================================================ engagement (D-03)
@router.put("/engagement/study-hours")
async def report_study_hours(body: StudyHoursReport, request: Request, user: CurrentUser, svc: Engagement):
    """The signed-in student reports hours for one week (current or previous)."""
    return await svc.report_study_hours(actor=user, period_start=body.period_start, hours=body.hours, ip=client_ip(request))


@router.get("/engagement/study-hours/{student_id}")
async def study_hours(student_id: str, user: CurrentUser, svc: Engagement, term_id: ObjectIdQuery = None):
    """`me` for the signed-in student; administrators and the student's teachers may read any student's history."""
    return await svc.study_hours(actor=user, student_id=student_id, term_id=term_id)


@router.put("/engagement/participation")
async def record_participation(body: ParticipationSheet, request: Request, user: StaffUser, svc: Engagement):
    return await svc.record_participation(actor=user, data=body.model_dump(), ip=client_ip(request))


@router.get("/engagement/participation")
async def get_participation(user: StaffUser, svc: Engagement, class_id: RequiredId, subject_id: RequiredId, period_start: date):
    return await svc.participation(actor=user, class_id=class_id, subject_id=subject_id, period_start=period_start)


@router.patch("/engagement/{record_id}")
async def correct_engagement(record_id: str, body: EngagementCorrection, request: Request, admin: AdminUser, svc: Engagement):
    """Administrator correction (for example outside the entry window). Audited with the reason."""
    return await svc.correct(actor=admin, record_id=record_id, value=body.value, reason=body.reason, ip=client_ip(request))
