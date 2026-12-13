"""Request and response models for the academic structure (Phase 4): departments, subjects, terms, classes."""
from __future__ import annotations

from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, Field, StringConstraints, field_validator, model_validator

from app.schemas.common import StrictModel

ObjectIdText = Annotated[str, StringConstraints(pattern=r"^[0-9a-fA-F]{24}$")]
Status = Literal["active", "inactive"]
TermName = Literal["Fall", "Spring", "Summer"]

def _strip_upper(v):
    return v.strip().upper() if isinstance(v, str) else v


# Normalise first (trim, upper-case), then check the pattern: " cs " is accepted and stored as "CS".
DepartmentCode = Annotated[str, BeforeValidator(_strip_upper), StringConstraints(pattern=r"^[A-Z0-9][A-Z0-9-]{1,15}$")]
SubjectCode = Annotated[str, BeforeValidator(_strip_upper), StringConstraints(pattern=r"^[A-Z0-9][A-Z0-9-]{1,19}$")]
Name100 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
Name120 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]
AcademicYear = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^\d{4}-\d{2}$")]


def check_academic_year(value: str) -> str:
    """'2025-26': the second part must be the year after the first."""
    first, second = int(value[:4]), value[5:]
    if second != f"{(first + 1) % 100:02d}":
        raise ValueError("Use consecutive years, for example 2025-26.")
    if not 2000 <= first <= 2100:
        raise ValueError("Use a year between 2000 and 2100.")
    return value


def _unique(ids: list[str]) -> list[str]:
    seen, out = set(), []
    for i in ids:
        key = i.lower()
        if key not in seen:
            seen.add(key)
            out.append(i)
    return out


# ----------------------------------------------------------------------------- shared reference views
class UserRef(BaseModel):
    id: str
    full_name: str
    email: str
    role: str
    account_status: str


class DepartmentRef(BaseModel):
    id: str
    code: str
    name: str
    status: str


class SubjectRef(BaseModel):
    id: str
    code: str
    name: str
    status: str


# ----------------------------------------------------------------------------- departments
class DepartmentCreate(StrictModel):
    name: Name100
    code: DepartmentCode
    head_user_id: ObjectIdText | None = None


class DepartmentUpdate(StrictModel):
    name: Name100 | None = None
    code: DepartmentCode | None = None
    head_user_id: ObjectIdText | None = None  # send null to clear
    status: Status | None = None


class DepartmentOut(BaseModel):
    id: str
    name: str
    code: str
    status: Status
    head: UserRef | None = None
    created_at: datetime
    updated_at: datetime


class DepartmentPage(BaseModel):
    items: list[DepartmentOut]
    total: int
    page: int
    page_size: int


# ----------------------------------------------------------------------------- subjects
CreditHours = Annotated[float, Field(ge=0, le=20, multiple_of=0.5)]


class SubjectCreate(StrictModel):
    code: SubjectCode
    name: Name120
    department_id: ObjectIdText
    credit_hours: CreditHours | None = None

    @field_validator("credit_hours", mode="before")
    @classmethod
    def _no_bool(cls, v):
        if isinstance(v, bool):
            raise ValueError("must be a number")
        return v


class SubjectUpdate(StrictModel):
    code: SubjectCode | None = None
    name: Name120 | None = None
    department_id: ObjectIdText | None = None
    credit_hours: CreditHours | None = None  # send null to clear
    status: Status | None = None

    @field_validator("credit_hours", mode="before")
    @classmethod
    def _no_bool(cls, v):
        if isinstance(v, bool):
            raise ValueError("must be a number")
        return v


class SubjectOut(BaseModel):
    id: str
    code: str
    name: str
    department: DepartmentRef | None
    credit_hours: float | None = None
    status: Status
    created_at: datetime
    updated_at: datetime


class SubjectPage(BaseModel):
    items: list[SubjectOut]
    total: int
    page: int
    page_size: int


# ----------------------------------------------------------------------------- academic terms
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]


class TermCreate(StrictModel):
    academic_year: AcademicYear
    term: TermName
    label: Label | None = None
    start_date: date
    end_date: date
    is_current: bool = False

    @field_validator("academic_year")
    @classmethod
    def _year(cls, v: str) -> str:
        return check_academic_year(v)

    @field_validator("is_current", mode="before")
    @classmethod
    def _strict_bool(cls, v):
        if not isinstance(v, bool):
            raise ValueError("must be true or false")
        return v

    @model_validator(mode="after")
    def _order(self) -> "TermCreate":
        if self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date")
        return self


class TermUpdate(StrictModel):
    """academic_year and term cannot change (create a new term instead): classes refer to the academic year."""

    label: Label | None = None
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool | None = None

    @field_validator("is_current", mode="before")
    @classmethod
    def _strict_bool(cls, v):
        if v is not None and not isinstance(v, bool):
            raise ValueError("must be true or false")
        return v


class TermOut(BaseModel):
    id: str
    academic_year: str
    term: TermName
    label: str
    start_date: date
    end_date: date
    is_current: bool
    created_at: datetime
    updated_at: datetime


class TermPage(BaseModel):
    items: list[TermOut]
    total: int
    page: int
    page_size: int


# ----------------------------------------------------------------------------- classes
ClassName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=40, pattern=r"^[A-Za-z0-9][A-Za-z0-9 \-_/.&]*$")]
Section = Annotated[str, BeforeValidator(_strip_upper), StringConstraints(min_length=1, max_length=10, pattern=r"^[A-Z0-9\-]+$")]
Semester = Annotated[int, Field(ge=1, le=12, strict=True)]


class ClassCreate(StrictModel):
    class_name: ClassName
    section: Section
    department_id: ObjectIdText
    semester: Semester
    academic_year: AcademicYear
    teacher_ids: list[ObjectIdText] = Field(default_factory=list, max_length=20)
    subject_ids: list[ObjectIdText] = Field(default_factory=list, max_length=30)

    @field_validator("academic_year")
    @classmethod
    def _year(cls, v: str) -> str:
        return check_academic_year(v)

    @field_validator("teacher_ids", "subject_ids")
    @classmethod
    def _dedupe(cls, v: list[str]) -> list[str]:
        return _unique(v)


class ClassUpdate(StrictModel):
    class_name: ClassName | None = None
    section: Section | None = None
    department_id: ObjectIdText | None = None
    semester: Semester | None = None
    academic_year: AcademicYear | None = None
    teacher_ids: list[ObjectIdText] | None = Field(default=None, max_length=20)
    subject_ids: list[ObjectIdText] | None = Field(default=None, max_length=30)
    status: Status | None = None

    @field_validator("academic_year")
    @classmethod
    def _year(cls, v):
        return check_academic_year(v) if v is not None else v

    @field_validator("teacher_ids", "subject_ids")
    @classmethod
    def _dedupe(cls, v):
        return _unique(v) if v is not None else v


class ClassSummary(BaseModel):
    id: str
    class_name: str
    section: str
    department: DepartmentRef | None
    semester: int
    academic_year: str
    status: Status
    teacher_count: int
    subject_count: int
    student_count: int
    created_at: datetime
    updated_at: datetime


class ClassDetail(ClassSummary):
    teachers: list[UserRef]
    subjects: list[SubjectRef]


class ClassPage(BaseModel):
    items: list[ClassSummary]
    total: int
    page: int
    page_size: int
