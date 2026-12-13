from __future__ import annotations

import re
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.core.security import PasswordPolicyError, validate_password_policy

EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


class StrictModel(BaseModel):
    """Unknown fields are errors (422). Stops mass-assignment such as `role` or `account_status` in request bodies."""

    # No global whitespace stripping: passwords must never be altered. Fields that should be trimmed say so.
    model_config = ConfigDict(extra="forbid")


def normalize_email(value: str) -> str:
    value = value.strip().lower()
    if len(value) > 254 or not EMAIL_PATTERN.match(value):
        raise ValueError("Enter a valid email address.")
    return value


def check_new_password(value: str) -> str:
    try:
        return validate_password_policy(value)
    except PasswordPolicyError as exc:
        raise ValueError(str(exc)) from None


Email = Annotated[str, StringConstraints(min_length=3, max_length=254)]
PlainPassword = Annotated[str, StringConstraints(min_length=1, max_length=256, strip_whitespace=False)]
OneTimeToken = Annotated[str, StringConstraints(min_length=20, max_length=200, strip_whitespace=True)]


class EmailField(StrictModel):
    """Mixin with a normalised email."""

    email: Email

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        return normalize_email(v)


class Page(BaseModel):
    items: list
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
