from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from bson import ObjectId
from pydantic import BaseModel, StringConstraints, field_validator, model_validator

from app.schemas.auth import TokenResponse
from app.schemas.common import EmailField, StrictModel

Role = Literal["admin", "teacher", "student"]
AccountStatus = Literal["active", "pending_verification", "inactive"]
FullName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
ObjectIdText = Annotated[str, StringConstraints(pattern=r"^[0-9a-fA-F]{24}$")]


class TeacherProfile(StrictModel):
    employee_id: Annotated[str, StringConstraints(strip_whitespace=True, max_length=32)] | None = None
    department_id: ObjectIdText | None = None  # validated against `departments` once that collection exists (Phase 4)
    designation: Annotated[str, StringConstraints(strip_whitespace=True, max_length=64)] | None = None


class UserOut(BaseModel):
    """Public view of a user. Built field by field from the document so hashes and tokens cannot leak."""

    id: str
    full_name: str
    email: str
    role: Role
    account_status: AccountStatus
    must_change_password: bool
    phone: str | None = None
    teacher_profile: dict | None = None
    last_login_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @classmethod
    def from_doc(cls, doc: dict) -> "UserOut":
        profile = doc.get("teacher_profile")
        if profile:
            profile = {k: (str(v) if isinstance(v, ObjectId) else v) for k, v in profile.items()}
        return cls(
            id=str(doc["_id"]),
            full_name=doc["full_name"],
            email=doc["email"],
            role=doc["role"],
            account_status=doc["account_status"],
            must_change_password=bool(doc.get("must_change_password", False)),
            phone=doc.get("phone"),
            teacher_profile=profile,
            last_login_at=doc.get("last_login_at"),
            created_at=doc.get("created_at"),
            updated_at=doc.get("updated_at"),
        )


class MeOut(UserOut):
    """/auth/me adds the linked student record for student accounts."""

    student_id: str | None = None
    student_code: str | None = None


class LoginResponse(TokenResponse):
    user: MeOut


class UserCreateRequest(EmailField):
    """Admin creates a teacher or another admin. Students are never created here (they self-register)."""

    full_name: FullName
    role: Literal["teacher", "admin"]
    teacher_profile: TeacherProfile | None = None

    @model_validator(mode="after")
    def _profile_only_for_teachers(self) -> "UserCreateRequest":
        if self.role != "teacher" and self.teacher_profile is not None:
            raise ValueError("teacher_profile is only valid for teachers")
        return self


class UserUpdateRequest(StrictModel):
    """Fields an admin may change. Email, password and tokens cannot be set here."""

    full_name: FullName | None = None
    phone: Annotated[str, StringConstraints(strip_whitespace=True, max_length=32, pattern=r"^[0-9+()\-\s]*$")] | None = None
    role: Literal["teacher", "admin"] | None = None
    account_status: Literal["active", "inactive"] | None = None
    teacher_profile: TeacherProfile | None = None
    sign_out_everywhere: bool = False
    issue_temporary_password: bool = False

    @field_validator("sign_out_everywhere", "issue_temporary_password", mode="before")
    @classmethod
    def _bool_strict(cls, v):
        if not isinstance(v, bool):
            raise ValueError("must be true or false")
        return v


class SetupInfo(BaseModel):
    """What the admin gets back after creating an account. The temporary password is shown ONCE and never stored in clear."""

    temporary_password: str
    expires_at: datetime
    note: str = "Give this to the user securely. It is shown only once and they must change it at first sign-in."


class UserCreated(BaseModel):
    user: UserOut
    setup: SetupInfo


class UserUpdated(BaseModel):
    user: UserOut
    setup: SetupInfo | None = None


class UserPage(BaseModel):
    items: list[UserOut]
    total: int
    page: int
    page_size: int
