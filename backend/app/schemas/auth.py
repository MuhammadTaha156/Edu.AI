from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints, field_validator

from app.schemas.common import (
    EmailField,
    OneTimeToken,
    PlainPassword,
    StrictModel,
    check_new_password,
)

StudentCode = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=3, max_length=32, pattern=r"^[A-Za-z0-9][A-Za-z0-9\-_/]*$")
]


class RegisterRequest(EmailField):
    """Student self-registration (D-01). There is deliberately no `role` field: extra fields are rejected."""

    student_code: StudentCode
    password: PlainPassword

    @field_validator("student_code")
    @classmethod
    def _upper(cls, v: str) -> str:
        return v.upper()

    @field_validator("password")
    @classmethod
    def _policy(cls, v: str) -> str:
        return check_new_password(v)


class VerifyEmailRequest(StrictModel):
    """The password is required as well as the emailed token. See AuthService.verify_email for why."""

    token: OneTimeToken
    password: PlainPassword


class LoginRequest(EmailField):
    password: PlainPassword


class ForgotPasswordRequest(EmailField):
    pass


class ResetPasswordRequest(StrictModel):
    token: OneTimeToken
    new_password: PlainPassword

    @field_validator("new_password")
    @classmethod
    def _policy(cls, v: str) -> str:
        return check_new_password(v)


class ChangePasswordRequest(StrictModel):
    current_password: PlainPassword
    new_password: PlainPassword

    @field_validator("new_password")
    @classmethod
    def _policy(cls, v: str) -> str:
        return check_new_password(v)


class ProfileUpdateRequest(StrictModel):
    full_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)] | None = None
    phone: Annotated[str, StringConstraints(strip_whitespace=True, max_length=32, pattern=r"^[0-9+()\-\s]*$")] | None = None


class GenericMessage(BaseModel):
    message: str
    email_delivery: Literal["log_only", "smtp"]


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
