"""Administrator user management (implementation_plan.md 4.4.2, 10.2).

Rules:
- Admins create teacher and admin accounts. They are approved by being created (D-01): status `active` from the start.
- A new account gets a random temporary password that is returned ONCE to the admin. It is stored only as a bcrypt
  hash, expires after 7 days and forces a password change at first sign-in.
- Students never come from here: they self-register against an existing student record.
- Changing role or status, signing a user out everywhere, and deactivation all invalidate that user's sessions.
- An admin cannot deactivate or demote themself, and the last active admin cannot be removed.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from bson import ObjectId

from app.core import auth_policy as policy
from app.core.clock import Clock
from app.core.config import Settings
from app.core.errors import AppError
from app.core.security import generate_temporary_password, hash_password
from app.repositories.base import DuplicateKeyError
from app.repositories.container import Repositories
from app.services.auth_service import valid_after_for


def not_found() -> AppError:
    return AppError(404, "NOT_FOUND", "User not found.")


class UserService:
    def __init__(self, *, settings: Settings, repos: Repositories, clock: Clock) -> None:
        self.settings = settings
        self.repos = repos
        self.clock = clock

    async def _audit(self, action: str, actor: dict, entity_id: Any, ip: str | None, meta: dict | None = None) -> None:
        try:
            await self.repos.audit.add(
                {"actor_id": actor["_id"], "action": action, "entity": "user", "entity_id": entity_id,
                 "meta": meta or {}, "ip": ip, "created_at": self.clock()}
            )
        except Exception:  # noqa: BLE001
            pass

    def _new_temporary_credentials(self, now: datetime) -> tuple[str, str, datetime]:
        password = generate_temporary_password()
        return password, hash_password(password, self.settings.bcrypt_rounds), now + timedelta(days=policy.TEMP_PASSWORD_DAYS)

    @staticmethod
    def _profile_doc(profile) -> dict | None:
        if profile is None:
            return None
        data = profile.model_dump(exclude_none=True)
        if "department_id" in data:
            data["department_id"] = ObjectId(data["department_id"])
        return data

    async def _check_department(self, profile: dict | None, current: dict | None = None) -> None:
        """A newly referenced department must exist and be active (keeping an existing reference is always allowed)."""
        new_id = (profile or {}).get("department_id")
        if new_id is None or new_id == ((current or {}).get("teacher_profile") or {}).get("department_id"):
            return
        department = await self.repos.departments.get(new_id)
        if department is None:
            raise AppError(422, "VALIDATION_ERROR", "The request data is invalid.",
                           [{"field": "teacher_profile.department_id", "message": "Department not found.", "type": "value_error"}])
        if department["status"] != "active":
            raise AppError(422, "VALIDATION_ERROR", "The request data is invalid.",
                           [{"field": "teacher_profile.department_id", "message": "That department is inactive.", "type": "value_error"}])

    # ------------------------------------------------------------------ create
    async def create(self, *, actor: dict, full_name: str, email: str, role: str, teacher_profile, ip: str) -> tuple[dict, str, datetime]:
        now = self.clock()
        temp_password, password_hash, temp_expires = self._new_temporary_credentials(now)
        doc = {
            "full_name": full_name,
            "email": email,
            "password_hash": password_hash,
            "role": role,
            "account_status": "active",  # created by an administrator = approved (D-01)
            "must_change_password": True,
            "temporary_password_expires_at": temp_expires,
            "tokens_valid_after": None,
            "failed_login_count": 0,
            "created_at": now,
            "updated_at": now,
        }
        profile = self._profile_doc(teacher_profile)
        await self._check_department(profile)
        if profile:
            doc["teacher_profile"] = profile
        try:
            stored = await self.repos.users.create(doc)
        except DuplicateKeyError:
            raise AppError(409, "CONFLICT", "A user with this email already exists.") from None
        await self._audit("user.create", actor, stored["_id"], ip, {"role": role})
        return stored, temp_password, temp_expires

    # ------------------------------------------------------------------ read
    async def get(self, user_id: str) -> dict:
        user = await self.repos.users.get(user_id)
        if user is None:
            raise not_found()
        return user

    async def list(self, *, role: str | None, status: str | None, q: str | None, page: int, page_size: int):
        skip = (page - 1) * page_size
        items, total = await self.repos.users.list(role=role, status=status, q=q or None, skip=skip, limit=page_size)
        return items, total

    # ------------------------------------------------------------------ update
    async def update(self, *, actor: dict, user_id: str, changes: dict, ip: str) -> tuple[dict, tuple[str, datetime] | None]:
        target = await self.get(user_id)
        is_self = str(target["_id"]) == str(actor["_id"])
        now = self.clock()
        set_fields: dict[str, Any] = {}
        invalidate = bool(changes.get("sign_out_everywhere"))
        temp: tuple[str, datetime] | None = None

        new_role = changes.get("role")
        if new_role is not None and new_role != target["role"]:
            if target["role"] == "student":
                raise AppError(422, "VALIDATION_ERROR", "A student account cannot change role.")
            if is_self:
                raise AppError(409, "CONFLICT", "You cannot change your own role.")
            set_fields["role"] = new_role
            invalidate = True

        new_status = changes.get("account_status")
        if new_status is not None and new_status != target["account_status"]:
            if target["account_status"] == "pending_verification" and new_status == "active":
                raise AppError(409, "CONFLICT", "A pending student account is activated by verifying their email.")
            if is_self and new_status != "active":
                raise AppError(409, "CONFLICT", "You cannot deactivate your own account.")
            set_fields["account_status"] = new_status
            invalidate = True

        # Never leave the system without an active administrator.
        removes_admin = target["role"] == "admin" and target["account_status"] == "active" and (
            set_fields.get("role", "admin") != "admin" or set_fields.get("account_status", "active") != "active"
        )
        if removes_admin and await self.repos.users.count_active_admins(exclude_id=str(target["_id"])) == 0:
            raise AppError(409, "CONFLICT", "At least one active administrator must remain.")

        for field in ("full_name", "phone"):
            if changes.get(field) is not None:
                set_fields[field] = changes[field] or None
        if changes.get("teacher_profile") is not None:
            effective_role = set_fields.get("role", target["role"])
            if effective_role != "teacher":
                raise AppError(422, "VALIDATION_ERROR", "teacher_profile is only valid for teachers.")
            profile = self._profile_doc(changes["teacher_profile"])
            await self._check_department(profile, current=target)
            set_fields["teacher_profile"] = profile

        if changes.get("issue_temporary_password"):
            if target["role"] == "student":
                raise AppError(422, "VALIDATION_ERROR", "Temporary passwords are for staff accounts.")
            password, password_hash, expires = self._new_temporary_credentials(now)
            set_fields.update(
                {"password_hash": password_hash, "must_change_password": True, "temporary_password_expires_at": expires,
                 "failed_login_count": 0}
            )
            temp = (password, expires)
            invalidate = True

        unset: list[str] = []
        if "password_hash" in set_fields:
            unset += ["locked_until", "password_reset"]
        if "account_status" in set_fields:
            # Any explicit status change supersedes a deactivation made together with the student record (Phase 6).
            unset.append("deactivated_with_student_record")
        if invalidate:
            set_fields["tokens_valid_after"] = valid_after_for(now)
        if set_fields:
            set_fields["updated_at"] = now
            await self.repos.users.update(target["_id"], set_fields=set_fields, unset_fields=unset)
            audit_meta = {k: v for k, v in set_fields.items() if k in ("role", "account_status", "full_name")}
            audit_meta["sessions_invalidated"] = invalidate
            audit_meta["temporary_password_issued"] = temp is not None
            await self._audit("user.update", actor, target["_id"], ip, audit_meta)
        return (await self.repos.users.get(str(target["_id"])) or target), temp

    async def deactivate(self, *, actor: dict, user_id: str, ip: str) -> None:
        await self.update(actor=actor, user_id=user_id, changes={"account_status": "inactive"}, ip=ip)
