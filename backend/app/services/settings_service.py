"""System settings (implementation_plan.md 4.2, 9.1; decision D-04).

- Defaults apply until an administrator saves settings. Reading never writes to the database.
- The first save stores a complete document (all groups), as the collection validator requires.
- The risk policy version increases by one whenever the risk policy actually changes. Stored predictions keep
  the version they were made with (Phase 10), so changing the policy never rewrites history.
- The current academic term is not stored here: academic_terms.is_current is the single source of truth.
- No model is trained yet, so there are no training thresholds to compare with (model.status = "not_available").
"""
from __future__ import annotations

import copy
from typing import Any

from app.core.clock import Clock
from app.repositories.container import Repositories
from app.services.academic_service import AcademicService
from app.services.audit import AuditService
from app.services.common import jsonable, ref_user

DEFAULT_SETTINGS: dict[str, Any] = {
    "category_thresholds": {"at_risk_below": 50.0, "good_from": 70.0},
    "attendance": {"threshold": 75.0, "target": 90.0},
    "risk_policy": {
        "version": 1,
        "weights": {"model": 50.0, "attendance": 20.0, "trend": 15.0, "assignments": 15.0},
        "attendance_gap": 15.0,
        "declining_drop_points": 10.0,
        "medium_from": 30.0,
        "high_from": 60.0,
    },
    "engagement_rules": {"study_hours_max": 80.0, "study_hours_step": 0.5},
    # IANA time zone that decides what "today" is. None until an administrator sets it (Phase 6).
    "institution": {"timezone": None},
}
TIMEZONE_WARNING = ("The institution time zone is not set. Until it is, any date that is today somewhere in the world counts as "
                    "today, so study hours for next week may be accepted on a Sunday. Set it under Institution.")
PARTICIPATION_RANGE = {"min": 0, "max": 100}  # D-03: whole numbers 0 to 100, not configurable
GROUPS = tuple(DEFAULT_SETTINGS)
MODEL_STATUS = {
    "status": "not_available",
    "training_thresholds": None,
    "note": "No trained model exists yet. Once one is active, its training thresholds are compared with these settings.",
}


def _floats(d: dict) -> dict:
    return {k: (_floats(v) if isinstance(v, dict) else (v if isinstance(v, int) and k == "version" else float(v))) for k, v in d.items()}


class SettingsService:
    def __init__(self, *, repos: Repositories, audit: AuditService, academic: AcademicService, clock: Clock) -> None:
        self.repos = repos
        self.audit = audit
        self.academic = academic
        self.clock = clock

    async def effective(self) -> tuple[dict, dict | None]:
        stored = await self.repos.settings.get_settings()
        merged = copy.deepcopy(DEFAULT_SETTINGS)
        if stored:
            for group in GROUPS:
                if isinstance(stored.get(group), dict):
                    merged[group] = {**merged[group], **stored[group]}
        return merged, stored

    async def public_view(self) -> dict:
        settings, _ = await self.effective()
        return {
            "category_thresholds": _floats(settings["category_thresholds"]),
            "attendance": _floats(settings["attendance"]),
            "current_term": await self.academic.current_term(),
            "institution": {"timezone": settings["institution"].get("timezone")},
        }

    async def today_range(self):
        """(earliest, latest) date that counts as today: exact when the institution time zone is set."""
        from app.services.metrics import today_range

        settings, _ = await self.effective()
        return today_range(self.clock(), settings["institution"].get("timezone"))

    async def admin_view(self) -> dict:
        settings, stored = await self.effective()
        updated_by = None
        if stored and stored.get("updated_by"):
            users = await self.repos.users.get_many([stored["updated_by"]])
            updated_by = ref_user(users.get(stored["updated_by"]))
        risk = _floats(settings["risk_policy"])
        risk["version"] = int(settings["risk_policy"]["version"])
        return {
            **(await self.public_view()),
            "risk_policy": risk,
            "engagement_rules": _floats(settings["engagement_rules"]),
            "participation_range": PARTICIPATION_RANGE,
            "model": MODEL_STATUS,
            # threshold-vs-model mismatch warnings appear once a model exists (Phase 10)
            "warnings": [] if settings["institution"].get("timezone") else [TIMEZONE_WARNING],
            "is_default": stored is None,
            "updated_at": stored.get("updated_at") if stored else None,
            "updated_by": updated_by,
        }

    async def update(self, *, actor: dict, data: dict, ip: str) -> dict:
        settings, _ = await self.effective()
        changes: dict[str, Any] = {}
        audit_meta: dict[str, Any] = {}
        for group in ("category_thresholds", "attendance", "engagement_rules"):
            if data.get(group) is not None and _floats(data[group]) != _floats(settings[group]):
                changes[group] = _floats(data[group])
        if data.get("institution") is not None and data["institution"] != settings["institution"]:
            changes["institution"] = dict(data["institution"])
        if data.get("risk_policy") is not None:
            current = {k: v for k, v in settings["risk_policy"].items() if k != "version"}
            proposed = _floats(data["risk_policy"])
            if proposed != _floats(current):
                proposed["version"] = int(settings["risk_policy"]["version"]) + 1
                changes["risk_policy"] = proposed
        if not changes:
            return await self.admin_view()
        for group, value in changes.items():
            audit_meta[group] = {"from": jsonable(settings[group]), "to": jsonable(value)}
        full_defaults = {**copy.deepcopy(DEFAULT_SETTINGS)}
        for group in GROUPS:  # keep whatever is effective now for groups that are not changing
            full_defaults[group] = settings[group]
        await self.repos.settings.save(changes=changes, defaults=full_defaults, now=self.clock(), actor_id=actor["_id"])
        await self.audit.record("settings.update", actor=actor, entity="system_settings", entity_id="global", ip=ip, meta=audit_meta)
        return await self.admin_view()
