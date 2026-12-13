"""Helpers to build good and deliberately bad JWTs for security tests."""
from __future__ import annotations

import base64
import json
import time
import uuid
from typing import Any

import jwt

from app.core.config import Settings


def forge(settings: Settings, *, sub: str, secret: str | None = None, alg: str = "HS256", drop: tuple[str, ...] = (),
          now: int | None = None, **overrides: Any) -> str:
    """Encode a token with the real secret by default; override or drop any claim, or sign differently."""
    now = int(time.time()) if now is None else now
    claims: dict[str, Any] = {
        "sub": sub,
        "jti": uuid.uuid4().hex,
        "iat": now,
        "exp": now + 3600,
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "role": "teacher",
    }
    claims.update(overrides)
    for name in drop:
        claims.pop(name, None)
    key = secret if secret is not None else settings.jwt_secret.get_secret_value()
    return jwt.encode(claims, key, algorithm=alg)


def unsigned(settings: Settings, *, sub: str, **overrides: Any) -> str:
    """A token with alg=none and an empty signature, built by hand (PyJWT refuses to emit one by default)."""
    now = int(time.time())
    claims = {"sub": sub, "jti": uuid.uuid4().hex, "iat": now, "exp": now + 3600,
              "iss": settings.jwt_issuer, "aud": settings.jwt_audience, "role": "admin", **overrides}

    def b64(data: dict) -> str:
        return base64.urlsafe_b64encode(json.dumps(data).encode()).rstrip(b"=").decode()

    return f"{b64({'alg': 'none', 'typ': 'JWT'})}.{b64(claims)}."


def tamper_payload(token: str, **changes: Any) -> str:
    """Change a claim in the payload but keep the original signature (must fail verification)."""
    header, payload, signature = token.split(".")
    data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    data.update(changes)
    new_payload = base64.urlsafe_b64encode(json.dumps(data).encode()).rstrip(b"=").decode()
    return f"{header}.{new_payload}.{signature}"
