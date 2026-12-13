"""Authentication use cases (implementation_plan.md 4.4.2, 6.5, Phase 3).

Security rules implemented here:
- Passwords: bcrypt only. Never logged, never returned.
- Registration (D-01): the Student ID AND the registered email must match one active, unlinked student record.
  The response is identical for every outcome. A verification link goes only to the email on the student record.
- Email verification also requires the password chosen at registration. Student ID and email are not secrets, so
  without this an attacker could register with a victim's details, and the victim clicking the emailed link would
  activate the account with the attacker's password.
- Access tokens: HS256, validated in the order of section 6.5. Revocation lookup failure fails closed (503).
- Session invalidation: password change, reset, role change, deactivation and "sign out everywhere" set
  users.tokens_valid_after.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from app.core import auth_policy as policy
from app.core.clock import Clock, as_utc
from app.core.config import Settings
from app.core.errors import AppError
from app.core.ratelimit import RateLimiter
from app.core.security import (
    IssuedToken,
    TokenError,
    create_access_token,
    decode_access_token,
    dummy_password_check,
    hash_one_time_token,
    hash_password,
    new_one_time_token,
    verify_password,
)
from app.repositories.base import DuplicateKeyError
from app.repositories.container import Repositories
from app.utils.email_templates import password_reset_email, verification_email
from app.utils.emailer import EmailBackend, EmailDeliveryPending

logger = logging.getLogger("eduai.auth")

GENERIC_LOGIN_FAILURE = "Invalid email or password, or too many attempts. Try again later."
GENERIC_REGISTER_MESSAGE = (
    "If the details match a student record, a verification link will be sent to the registered email address."
)
GENERIC_FORGOT_MESSAGE = "If an account exists for that email address, a password reset link will be sent to it."


def unauthenticated(message: str = "Authentication required.") -> AppError:
    return AppError(401, "UNAUTHENTICATED", message, headers={"WWW-Authenticate": "Bearer"})


def service_unavailable() -> AppError:
    return AppError(503, "SERVICE_UNAVAILABLE", "The service is temporarily unavailable. Try again shortly.")


def invalid_link() -> AppError:
    return AppError(400, "INVALID_TOKEN", "This link is invalid or has expired.")


def valid_after_for(now: datetime) -> datetime:
    """First instant at which tokens are acceptable again: the next whole second.

    JWT `iat` has whole-second resolution. Rounding up guarantees every token issued before the change is older
    than this value, and tokens issued afterwards are stamped with at least this value (see create_access_token).
    """
    return datetime.fromtimestamp(int(now.timestamp()) + 1, tz=timezone.utc)


def valid_after_epoch(user: dict) -> int:
    value = as_utc(user.get("tokens_valid_after"))
    return int(value.timestamp()) if value else 0


class AuthService:
    def __init__(
        self,
        *,
        settings: Settings,
        repos: Repositories,
        email: EmailBackend,
        limiters: dict[str, RateLimiter],
        clock: Clock,
    ) -> None:
        self.settings = settings
        self.repos = repos
        self.email = email
        self.limiters = limiters
        self.clock = clock

    # ------------------------------------------------------------------ helpers
    def _rate(self, name: str, key: str) -> None:
        allowed, retry_after = self.limiters[name].hit(key)
        if not allowed:
            raise AppError(
                429, "RATE_LIMITED", "Too many requests. Try again later.", headers={"Retry-After": str(retry_after)}
            )

    async def audit(self, action: str, *, actor_id: Any = None, entity: str | None = None, entity_id: Any = None,
                    ip: str | None = None, meta: dict | None = None) -> None:
        """Best effort. Never include passwords, tokens or token hashes in `meta`."""
        try:
            await self.repos.audit.add(
                {"actor_id": actor_id, "action": action, "entity": entity, "entity_id": entity_id,
                 "meta": meta or {}, "ip": ip, "created_at": self.clock()}
            )
        except Exception:  # noqa: BLE001 - an audit failure must not break authentication
            logger.error("Audit write failed for action %s", action)

    async def _send(self, message) -> None:
        try:
            await self.email.send(message)
        except EmailDeliveryPending:
            logger.error("Email not sent: no email provider is configured (decision D-02 pending)")
        except Exception:  # noqa: BLE001
            logger.error("Email delivery failed")

    def issue_token(self, user: dict) -> IssuedToken:
        return create_access_token(
            user_id=str(user["_id"]),
            role=user["role"],
            settings=self.settings,
            now=self.clock(),
            not_before_epoch=valid_after_epoch(user),
        )

    # ------------------------------------------------------------------ registration (D-01)
    async def register_student(self, *, student_code: str, email: str, password: str, ip: str) -> dict:
        self._rate("register_ip", ip)
        self._rate("register_code", student_code)

        # Hash first and always: the work done must not reveal whether the details matched a student record.
        password_hash = hash_password(password, self.settings.bcrypt_rounds)

        student = await self.repos.students.find_for_registration(student_code, email)
        outcome = "no_match"
        if student is not None:
            existing = await self.repos.users.get_by_email(email)
            now = self.clock()
            token = new_one_time_token()
            verification = {
                "token_hash": hash_one_time_token(token),
                "expires_at": now + timedelta(hours=policy.VERIFICATION_TOKEN_HOURS),
                "sent_at": now,
                "student_id": student["_id"],
                "attempts": 0,
            }
            full_name = student.get("full_name") or email.split("@")[0]
            try:
                if existing is None:
                    await self.repos.users.create(
                        {
                            "full_name": full_name,
                            "email": email,
                            "password_hash": password_hash,
                            "role": "student",
                            "account_status": "pending_verification",
                            "must_change_password": False,
                            "tokens_valid_after": None,
                            "failed_login_count": 0,
                            "email_verification": verification,
                            "created_at": now,
                            "updated_at": now,
                        }
                    )
                    outcome = "created"
                elif existing["role"] == "student" and existing["account_status"] == "pending_verification":
                    # A repeat registration replaces the password and sends a fresh link; the old link stops working.
                    await self.repos.users.update(
                        existing["_id"],
                        set_fields={"password_hash": password_hash, "email_verification": verification, "updated_at": now},
                    )
                    outcome = "resent"
            except DuplicateKeyError:
                outcome = "no_match"  # lost a race with a concurrent registration; the other request sends the link
            if outcome in ("created", "resent"):
                await self._send(
                    verification_email(
                        to=email, full_name=full_name, frontend_url=self.settings.frontend_url, token=token,
                        hours=policy.VERIFICATION_TOKEN_HOURS,
                    )
                )
        await self.audit(f"register.{outcome}", entity="user", ip=ip)
        return {"message": GENERIC_REGISTER_MESSAGE, "email_delivery": self.email.mode}

    async def verify_email(self, *, token: str, password: str, ip: str) -> None:
        self._rate("verify_ip", ip)
        token_hash = hash_one_time_token(token)
        user = await self.repos.users.get_by_verification_token_hash(token_hash)
        if user is None:
            dummy_password_check(password, self.settings.bcrypt_rounds)
            raise invalid_link()

        now = self.clock()
        verification = user.get("email_verification") or {}
        expires_at = as_utc(verification.get("expires_at"))
        if user["role"] != "student" or user["account_status"] != "pending_verification" or not expires_at or expires_at <= now:
            raise invalid_link()

        if not verify_password(password, user["password_hash"]):
            attempts = int(verification.get("attempts", 0)) + 1
            if attempts >= policy.VERIFICATION_MAX_ATTEMPTS:
                await self.repos.users.update(user["_id"], set_fields={"updated_at": now}, unset_fields=["email_verification"])
            else:
                await self.repos.users.update(user["_id"], set_fields={"email_verification.attempts": attempts})
            await self.audit("verify.wrong_password", entity="user", entity_id=user["_id"], ip=ip)
            raise AppError(400, "WRONG_PASSWORD", "That is not the password used when registering.")

        student_id = verification.get("student_id")
        linked = await self.repos.students.link_user(student_id, user["_id"]) if student_id else False
        if not linked:
            # The student record was linked to someone else, changed or removed since registration.
            await self.repos.users.update(user["_id"], unset_fields=["email_verification"])
            await self.audit("verify.link_failed", entity="user", entity_id=user["_id"], ip=ip)
            raise invalid_link()

        activated = await self.repos.users.update(
            user["_id"],
            set_fields={"account_status": "active", "updated_at": now},
            unset_fields=["email_verification"],
            where={"account_status": "pending_verification", "email_verification.token_hash": token_hash},
        )
        if not activated:
            await self.repos.students.unlink_user(student_id, user["_id"])
            raise invalid_link()
        await self.audit("user.email_verified", actor_id=user["_id"], entity="user", entity_id=user["_id"], ip=ip)

    # ------------------------------------------------------------------ login / logout
    async def login(self, *, email: str, password: str, ip: str) -> tuple[IssuedToken, dict]:
        self._rate("login_ip", ip)
        now = self.clock()
        user = await self.repos.users.get_by_email(email)

        if user is None:
            dummy_password_check(password, self.settings.bcrypt_rounds)
            await self.audit("login.failed", ip=ip, meta={"reason": "unknown_email"})
            raise AppError(401, "INVALID_CREDENTIALS", GENERIC_LOGIN_FAILURE)

        locked_until = as_utc(user.get("locked_until"))
        password_ok = verify_password(password, user["password_hash"])  # always run, even when locked
        if locked_until and locked_until > now:
            await self.audit("login.failed", entity="user", entity_id=user["_id"], ip=ip, meta={"reason": "locked"})
            raise AppError(401, "INVALID_CREDENTIALS", GENERIC_LOGIN_FAILURE)

        if not password_ok:
            failures = await self.repos.users.increment_failed_logins(user["_id"])
            if failures >= policy.LOGIN_MAX_FAILURES:
                await self.repos.users.update(
                    user["_id"],
                    set_fields={"locked_until": now + timedelta(minutes=policy.LOGIN_LOCK_MINUTES), "failed_login_count": 0},
                )
                await self.audit("login.locked", entity="user", entity_id=user["_id"], ip=ip)
            await self.audit("login.failed", entity="user", entity_id=user["_id"], ip=ip, meta={"reason": "bad_password"})
            raise AppError(401, "INVALID_CREDENTIALS", GENERIC_LOGIN_FAILURE)

        # Correct password from here on, so naming the account state does not help an attacker.
        if user["account_status"] == "pending_verification":
            raise AppError(403, "EMAIL_NOT_VERIFIED", "Verify your email address first using the link we sent you.")
        if user["account_status"] != "active":
            await self.audit("login.failed", entity="user", entity_id=user["_id"], ip=ip, meta={"reason": "inactive"})
            raise AppError(403, "ACCOUNT_INACTIVE", "This account is not active. Contact your administrator.")
        temp_expiry = as_utc(user.get("temporary_password_expires_at"))
        if user.get("must_change_password") and temp_expiry and temp_expiry <= now:
            raise AppError(403, "TEMPORARY_PASSWORD_EXPIRED", "The temporary password has expired. Ask an administrator for a new one.")

        await self.repos.users.update(
            user["_id"], set_fields={"failed_login_count": 0, "last_login_at": now}, unset_fields=["locked_until"]
        )
        return self.issue_token(user), user

    async def logout(self, *, token: str, ip: str) -> None:
        """Revoke only the presented token. Idempotent.

        Uses signature, issuer, audience and expiry checks only. A token that is already revoked still gets 204,
        so "logout twice" is safe; revoking one's own token needs no further proof.
        """
        try:
            claims = decode_access_token(token, self.settings, self.clock())
        except TokenError as exc:
            raise unauthenticated() from exc
        keep_until = datetime.fromtimestamp(claims.exp + policy.JWT_LEEWAY_SECONDS + 60, tz=timezone.utc)
        try:
            await self.repos.revoked_tokens.revoke(claims.jti, claims.sub, keep_until, "logout", self.clock())
        except Exception:  # noqa: BLE001
            logger.error("Token revocation failed")
            raise service_unavailable() from None
        await self.audit("logout", actor_id=claims.sub, entity="user", entity_id=claims.sub, ip=ip)

    # ------------------------------------------------------------------ request authentication
    async def authenticate(self, token: str, *, allow_password_change_pending: bool = False) -> dict:
        """The validation order from implementation_plan.md 6.5. Returns the user document."""
        now = self.clock()
        try:  # 1-2: parse, signature (HS256 only), iss, aud, required claims, lifetime
            claims = decode_access_token(token, self.settings, now)
        except TokenError as exc:
            raise unauthenticated() from exc

        try:  # 3: revocation lookup. If the database cannot answer, refuse (fail closed).
            if await self.repos.revoked_tokens.is_revoked(claims.jti):
                raise unauthenticated()
            user = await self.repos.users.get(claims.sub)  # 4: load the user
        except AppError:
            raise
        except Exception:  # noqa: BLE001
            logger.error("Authentication lookup failed; refusing the request")
            raise service_unavailable() from None

        if user is None or user.get("account_status") != "active":
            raise unauthenticated()
        if claims.iat < valid_after_epoch(user):  # 5: tokens issued before the last invalidation
            raise unauthenticated()
        if user.get("must_change_password") and not allow_password_change_pending:
            raise AppError(403, "PASSWORD_CHANGE_REQUIRED", "You must change your password before continuing.")
        return user  # 6: the caller uses user["role"] from the database, never the token's role claim

    # ------------------------------------------------------------------ password reset
    async def forgot_password(self, *, email: str, ip: str) -> dict:
        self._rate("forgot_ip", ip)
        self._rate("forgot_email", email)
        user = await self.repos.users.get_by_email(email)
        if user is not None and user["account_status"] == "active":
            now = self.clock()
            token = new_one_time_token()
            await self.repos.users.update(
                user["_id"],
                set_fields={
                    "password_reset": {
                        "token_hash": hash_one_time_token(token),
                        "expires_at": now + timedelta(minutes=policy.RESET_TOKEN_MINUTES),
                        "requested_at": now,
                    }
                },
            )
            await self._send(
                password_reset_email(
                    to=email, full_name=user["full_name"], frontend_url=self.settings.frontend_url, token=token,
                    minutes=policy.RESET_TOKEN_MINUTES,
                )
            )
            await self.audit("password.reset_requested", entity="user", entity_id=user["_id"], ip=ip)
        return {"message": GENERIC_FORGOT_MESSAGE, "email_delivery": self.email.mode}

    async def reset_password(self, *, token: str, new_password: str, ip: str) -> None:
        self._rate("reset_ip", ip)
        token_hash = hash_one_time_token(token)
        user = await self.repos.users.get_by_reset_token_hash(token_hash)
        if user is None:
            raise invalid_link()
        reset = user.get("password_reset") or {}
        expires_at = as_utc(reset.get("expires_at"))
        now = self.clock()
        if user["account_status"] != "active" or not expires_at or expires_at <= now:
            await self.repos.users.update(user["_id"], unset_fields=["password_reset"])
            raise invalid_link()

        updated = await self.repos.users.update(
            user["_id"],
            set_fields={
                "password_hash": hash_password(new_password, self.settings.bcrypt_rounds),
                "must_change_password": False,
                "failed_login_count": 0,
                "tokens_valid_after": valid_after_for(now),
                "updated_at": now,
            },
            unset_fields=["password_reset", "locked_until", "temporary_password_expires_at"],
            where={"password_reset.token_hash": token_hash},  # compare-and-set: the link works once
        )
        if not updated:
            raise invalid_link()
        await self.audit("password.reset", actor_id=user["_id"], entity="user", entity_id=user["_id"], ip=ip)

    async def change_password(self, *, user: dict, current_password: str, new_password: str, ip: str) -> IssuedToken:
        now = self.clock()
        if not verify_password(current_password, user["password_hash"]):
            failures = await self.repos.users.increment_failed_logins(user["_id"])
            if failures >= policy.LOGIN_MAX_FAILURES:
                await self.repos.users.update(
                    user["_id"],
                    set_fields={"locked_until": now + timedelta(minutes=policy.LOGIN_LOCK_MINUTES), "failed_login_count": 0},
                )
            await self.audit("password.change_failed", actor_id=user["_id"], entity="user", entity_id=user["_id"], ip=ip)
            raise AppError(400, "WRONG_PASSWORD", "The current password is not correct.")
        if verify_password(new_password, user["password_hash"]):
            raise AppError(400, "PASSWORD_UNCHANGED", "Choose a password different from the current one.")

        valid_after = valid_after_for(now)
        await self.repos.users.update(
            user["_id"],
            set_fields={
                "password_hash": hash_password(new_password, self.settings.bcrypt_rounds),
                "must_change_password": False,
                "failed_login_count": 0,
                "tokens_valid_after": valid_after,
                "updated_at": now,
            },
            unset_fields=["temporary_password_expires_at", "password_reset"],
        )
        await self.audit("password.change", actor_id=user["_id"], entity="user", entity_id=user["_id"], ip=ip)
        refreshed = dict(user)
        refreshed["tokens_valid_after"] = valid_after
        return self.issue_token(refreshed)  # the current session continues with a token newer than the invalidation

    # ------------------------------------------------------------------ profile
    async def update_profile(self, *, user: dict, full_name: str | None, phone: str | None) -> dict:
        fields: dict[str, Any] = {}
        if full_name is not None:
            fields["full_name"] = full_name
        if phone is not None:
            fields["phone"] = phone or None
        if fields:
            fields["updated_at"] = self.clock()
            await self.repos.users.update(user["_id"], set_fields=fields)
        return await self.repos.users.get(str(user["_id"])) or user

    async def student_link(self, user: dict) -> dict | None:
        if user.get("role") != "student":
            return None
        return await self.repos.students.get_by_user_id(str(user["_id"]))
