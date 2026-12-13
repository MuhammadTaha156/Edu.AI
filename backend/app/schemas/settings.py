"""System settings (implementation_plan.md 4.2, 9.1; decision D-04).

Every group is replaced as a whole so cross-field rules (for example weights summing to 100) are always checked
together. The risk policy version is managed by the server and increases whenever the policy changes.
"""
from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, Field, field_validator, model_validator

from app.schemas.academic import TermOut, UserRef
from app.schemas.common import StrictModel


def _no_bool(v):
    if isinstance(v, bool):
        raise ValueError("must be a number")
    return v


Num = Annotated[float, BeforeValidator(_no_bool)]


class CategoryThresholds(StrictModel):
    """Marks below `at_risk_below` are At Risk; from `good_from` they are Good; Average in between."""

    at_risk_below: Annotated[Num, Field(gt=0, lt=100)]
    good_from: Annotated[Num, Field(gt=0, le=100)]

    @model_validator(mode="after")
    def _order(self):
        if not self.at_risk_below < self.good_from:
            raise ValueError("at_risk_below must be lower than good_from")
        return self


class AttendanceSettings(StrictModel):
    threshold: Annotated[Num, Field(ge=0, le=100)]
    target: Annotated[Num, Field(ge=0, le=100)]

    @model_validator(mode="after")
    def _order(self):
        if self.threshold > self.target:
            raise ValueError("threshold must not be higher than target")
        return self


class RiskWeights(StrictModel):
    model: Annotated[Num, Field(ge=0, le=100)]
    attendance: Annotated[Num, Field(ge=0, le=100)]
    trend: Annotated[Num, Field(ge=0, le=100)]
    assignments: Annotated[Num, Field(ge=0, le=100)]

    @model_validator(mode="after")
    def _sum(self):
        total = self.model + self.attendance + self.trend + self.assignments
        if abs(total - 100) > 1e-9:
            raise ValueError(f"weights must add up to 100 (they add up to {total:g})")
        return self


class RiskPolicy(StrictModel):
    weights: RiskWeights
    attendance_gap: Annotated[Num, Field(gt=0, le=100)]
    declining_drop_points: Annotated[Num, Field(gt=0, le=100)]
    medium_from: Annotated[Num, Field(gt=0, le=100)]
    high_from: Annotated[Num, Field(gt=0, le=100)]

    @model_validator(mode="after")
    def _order(self):
        if not self.medium_from < self.high_from:
            raise ValueError("medium_from must be lower than high_from")
        return self


class EngagementRules(StrictModel):
    """Study-hours limits (D-03). Participation is always a whole number from 0 to 100 and is not configurable."""

    study_hours_max: Annotated[Num, Field(ge=1, le=168)]
    study_hours_step: Literal[0.25, 0.5, 1.0]


class InstitutionSettings(StrictModel):
    """The institution's IANA time zone (for example "Asia/Kolkata"). It decides what "today" is for every date rule."""

    timezone: Annotated[str, Field(min_length=1, max_length=64)]

    @field_validator("timezone")
    @classmethod
    def _known(cls, v: str) -> str:
        from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

        v = v.strip()
        try:
            ZoneInfo(v)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError("Use an IANA time zone name, for example Asia/Kolkata or Europe/London.") from None
        return v


class SettingsUpdate(StrictModel):
    category_thresholds: CategoryThresholds | None = None
    attendance: AttendanceSettings | None = None
    risk_policy: RiskPolicy | None = None
    engagement_rules: EngagementRules | None = None
    institution: InstitutionSettings | None = None

    @model_validator(mode="after")
    def _something(self):
        if all(getattr(self, f) is None for f in ("category_thresholds", "attendance", "risk_policy", "engagement_rules", "institution")):
            raise ValueError("send at least one settings group")
        return self


class RiskPolicyOut(BaseModel):
    version: int
    weights: dict[str, float]
    attendance_gap: float
    declining_drop_points: float
    medium_from: float
    high_from: float


class ModelStatus(BaseModel):
    status: Literal["not_available", "active"]
    training_thresholds: dict[str, float] | None = None
    note: str


class PublicSettingsOut(BaseModel):
    """What teachers and students may read."""

    category_thresholds: dict[str, float]
    attendance: dict[str, float]
    current_term: TermOut | None = None
    institution: dict[str, str | None] = Field(default_factory=lambda: {"timezone": None})


class SettingsOut(PublicSettingsOut):
    """Administrator view."""

    risk_policy: RiskPolicyOut
    engagement_rules: dict[str, float]
    participation_range: dict[str, int]
    model: ModelStatus
    warnings: list[str]
    is_default: bool
    updated_at: datetime | None = None
    updated_by: UserRef | None = None
