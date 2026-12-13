"""Request models for attendance, assignments, examinations and engagement (implementation_plan.md 10.5, 10.6).

Business rules that need the database (class membership, terms, entry windows, configurable limits) are checked in
the services; these models check shape, types and fixed bounds.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Annotated, Literal

from pydantic import BeforeValidator, Field, StringConstraints, field_validator

from app.schemas.academic import ObjectIdText
from app.schemas.common import StrictModel


def _no_bool(v):
    if isinstance(v, bool):
        raise ValueError("must be a number")
    return v


Number = Annotated[float, BeforeValidator(_no_bool)]
Marks = Annotated[Number, Field(ge=0, le=1000)]
MaxMarks = Annotated[Number, Field(gt=0, le=1000)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]


def _aware_ms(v: datetime | None) -> datetime | None:
    """Datetimes must carry a time zone; they are stored in UTC at millisecond precision (MongoDB's precision)."""
    if v is None:
        return v
    if v.tzinfo is None:
        raise ValueError("include a time zone, for example 2026-01-31T17:00:00+05:00")
    v = v.astimezone(timezone.utc)
    return v.replace(microsecond=v.microsecond // 1000 * 1000)


# ----------------------------------------------------------------------------- attendance
class AttendanceEntry(StrictModel):
    student_id: ObjectIdText
    status: Literal["present", "absent", "leave"]


class AttendanceSheet(StrictModel):
    class_id: ObjectIdText
    subject_id: ObjectIdText
    date: date
    records: list[AttendanceEntry] = Field(min_length=1, max_length=300)


# ----------------------------------------------------------------------------- assignments
class AssignmentCreate(StrictModel):
    title: Title
    description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] | None = None
    class_id: ObjectIdText
    subject_id: ObjectIdText
    term_id: ObjectIdText | None = None  # defaults to the term that contains the deadline
    maximum_marks: MaxMarks
    deadline: datetime

    @field_validator("deadline")
    @classmethod
    def _deadline(cls, v):
        return _aware_ms(v)


class AssignmentUpdate(StrictModel):
    """Class, subject and term cannot change (create a new assignment instead)."""

    title: Title | None = None
    description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] | None = None
    maximum_marks: MaxMarks | None = None
    deadline: datetime | None = None

    @field_validator("deadline")
    @classmethod
    def _deadline(cls, v):
        return _aware_ms(v)


class ScoreEntry(StrictModel):
    student_id: ObjectIdText
    marks_obtained: Marks | None  # null removes the score
    submitted_at: datetime | None = None

    @field_validator("submitted_at")
    @classmethod
    def _submitted(cls, v):
        return _aware_ms(v)


class ScoresUpdate(StrictModel):
    scores: list[ScoreEntry] = Field(min_length=1, max_length=300)


# ----------------------------------------------------------------------------- examinations / academic records
class ResultEntry(StrictModel):
    student_id: ObjectIdText
    marks_obtained: Marks


class ExamSessionCreate(StrictModel):
    class_id: ObjectIdText
    subject_id: ObjectIdText
    term_id: ObjectIdText
    exam_type: Literal["quiz", "midterm", "final", "previous"]
    exam_title: Title
    exam_date: date
    total_marks: MaxMarks
    records: list[ResultEntry] = Field(min_length=1, max_length=300)


class SessionResults(StrictModel):
    records: list[ResultEntry] = Field(min_length=1, max_length=300)


class RecordCorrection(StrictModel):
    marks_obtained: Marks
    reason: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] | None = None


# ----------------------------------------------------------------------------- engagement (D-03)
class StudyHoursReport(StrictModel):
    period_start: date
    hours: Annotated[Number, Field(ge=0, le=168)]


class ParticipationEntry(StrictModel):
    student_id: ObjectIdText
    score: Annotated[Number, Field(ge=0, le=100)]


class ParticipationSheet(StrictModel):
    class_id: ObjectIdText
    subject_id: ObjectIdText
    period_start: date
    records: list[ParticipationEntry] = Field(min_length=1, max_length=300)


class EngagementCorrection(StrictModel):
    value: Annotated[Number, Field(ge=0, le=168)]
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=300)]
