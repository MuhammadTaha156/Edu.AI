"""Password hashing, JWT creation and validation, and one-time tokens.

Nothing here logs or returns secrets. Callers must not either.
"""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime

import bcrypt
import jwt

from app.core import auth_policy as policy
from app.core.config import Settings


# --------------------------------------------------------------------------- password policy
class PasswordPolicyError(ValueError):
    """Message is safe to show to the user. It never contains the password."""


def validate_password_policy(password: str) -> str:
    """At least 8 characters, a letter and a number, at most 72 bytes (bcrypt limit)."""
    if len(password) < policy.PASSWORD_MIN_LENGTH or not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        raise PasswordPolicyError("Use at least 8 characters with a letter and a number.")
    if len(password.encode("utf-8")) > policy.PASSWORD_MAX_BYTES:
        raise PasswordPolicyError("Use at most 72 characters.")
    return password


# --------------------------------------------------------------------------- password hashing
def hash_password(password: str, rounds: int) -> str:
    """bcrypt hash. Raises PasswordPolicyError for over-long input instead of truncating."""
    raw = password.encode("utf-8")
    if len(raw) > policy.PASSWORD_MAX_BYTES:
        raise PasswordPolicyError("Use at most 72 characters.")
    return bcrypt.hashpw(raw, bcrypt.gensalt(rounds=rounds)).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    """Constant-work check. Over-long or malformed input is simply 'wrong', never an error."""
    raw = password.encode("utf-8")
    if len(raw) > policy.PASSWORD_MAX_BYTES:
        return False
    try:
        return bcrypt.checkpw(raw, password_hash.encode("ascii"))
    except (ValueError, TypeError):
        return False


_DUMMY_HASHES: dict[int, str] = {}


def dummy_password_check(password: str, rounds: int) -> None:
    """Spend the same time as a real check when the account does not exist (limits user enumeration by timing)."""
    if rounds not in _DUMMY_HASHES:
        _DUMMY_HASHES[rounds] = bcrypt.hashpw(secrets.token_bytes(16), bcrypt.gensalt(rounds=rounds)).decode("ascii")
    verify_password(password, _DUMMY_HASHES[rounds])


def generate_temporary_password() -> str:
    """Admin-issued temporary password. Always satisfies the password policy."""
    while True:
        candidate = secrets.token_urlsafe(12)
        try:
            return validate_password_policy(candidate)
        except PasswordPolicyError:
            continue


# --------------------------------------------------------------------------- one-time tokens
def new_one_time_token() -> str:
    """32 random bytes, URL-safe. Only the SHA-256 hash is stored."""
    return secrets.token_urlsafe(32)


def hash_one_time_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def tokens_match(a: str, b: str) -> bool:
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


# --------------------------------------------------------------------------- JWT access tokens
class TokenError(Exception):
    """The presented access token is not acceptable. `reason` is for logs only, never for clients."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class TokenClaims:
    sub: str
    jti: str
    iat: int
    exp: int
    role: str | None


@dataclass(frozen=True)
class IssuedToken:
    access_token: str
    expires_in: int
    claims: TokenClaims


_REQUIRED = ["sub", "jti", "iat", "exp", "iss", "aud"]


def _secret(settings: Settings) -> str:
    return settings.jwt_secret.get_secret_value()


def create_access_token(*, user_id: str, role: str, settings: Settings, now: datetime, not_before_epoch: int = 0) -> IssuedToken:
    """HS256 token with sub, jti, iat, exp, iss, aud.

    `role` is included for the client's convenience only. The server always reads the role from the database.
    `iat` is never earlier than `not_before_epoch` (the user's tokens_valid_after), so a token issued right after a
    password change is not rejected by the very check that invalidated the older ones.
    """
    iat = max(int(now.timestamp()), int(not_before_epoch))
    ttl = settings.jwt_expire_minutes * 60
    claims = {
        "sub": user_id,
        "jti": uuid.uuid4().hex,
        "iat": iat,
        "exp": iat + ttl,
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "role": role,
    }
    token = jwt.encode(claims, _secret(settings), algorithm=policy.JWT_ALGORITHM)
    return IssuedToken(
        access_token=token,
        expires_in=ttl,
        claims=TokenClaims(sub=user_id, jti=claims["jti"], iat=iat, exp=claims["exp"], role=role),
    )


def decode_access_token(token: str, settings: Settings, now: datetime, *, check_expiry: bool = True) -> TokenClaims:
    """Verify signature (HS256 only), issuer, audience, required claims and lifetime.

    Lifetime is checked against the injected clock (not the system clock) so tests can move time.
    """
    try:
        payload = jwt.decode(
            token,
            _secret(settings),
            algorithms=[policy.JWT_ALGORITHM],
            audience=settings.jwt_audience,
            issuer=settings.jwt_issuer,
            options={"require": _REQUIRED, "verify_exp": False, "verify_iat": False, "verify_nbf": False},
        )
    except jwt.InvalidTokenError as exc:
        raise TokenError(type(exc).__name__) from None

    sub, jti, iat, exp = payload.get("sub"), payload.get("jti"), payload.get("iat"), payload.get("exp")
    if not isinstance(sub, str) or not isinstance(jti, str) or isinstance(iat, bool) or isinstance(exp, bool):
        raise TokenError("MalformedClaims")
    if not isinstance(iat, int) or not isinstance(exp, int):
        raise TokenError("MalformedClaims")

    now_epoch = int(now.timestamp())
    if iat - policy.JWT_LEEWAY_SECONDS > now_epoch:
        raise TokenError("IssuedInFuture")
    if check_expiry and exp + policy.JWT_LEEWAY_SECONDS <= now_epoch:
        raise TokenError("Expired")
    return TokenClaims(sub=sub, jti=jti, iat=iat, exp=exp, role=payload.get("role") if isinstance(payload.get("role"), str) else None)
