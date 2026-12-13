"""FastAPI dependencies: client IP, services, the bearer token, the current user, and role checks.

Authorization decisions use the role stored in the database for the token's user (read on every request),
never the `role` claim inside the token.
"""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.errors import AppError
from app.services.auth_service import AuthService, unauthenticated
from app.services.user_service import UserService

_bearer = HTTPBearer(auto_error=False)


def client_ip(request: Request) -> str:
    # request.client is the direct peer. X-Forwarded-For is deliberately not trusted (it is client-controlled).
    return request.client.host if request.client else "unknown"


def get_auth_service(request: Request) -> AuthService:
    return request.app.state.auth


def get_user_service(request: Request) -> UserService:
    return request.app.state.user_service


def get_academic_service(request: Request):
    return request.app.state.academic


def get_settings_service(request: Request):
    return request.app.state.settings_service


def get_audit_service(request: Request):
    return request.app.state.audit


async def bearer_token(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]) -> str:
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise unauthenticated()
    return credentials.credentials


async def current_user_allow_password_change(
    token: Annotated[str, Depends(bearer_token)], auth: Annotated[AuthService, Depends(get_auth_service)]
) -> dict:
    """Authenticated user, even if a password change is still required (used by /auth/me and /auth/change-password)."""
    return await auth.authenticate(token, allow_password_change_pending=True)


async def current_user(
    token: Annotated[str, Depends(bearer_token)], auth: Annotated[AuthService, Depends(get_auth_service)]
) -> dict:
    """Authenticated user. Refuses with 403 PASSWORD_CHANGE_REQUIRED until the temporary password is changed."""
    return await auth.authenticate(token)


def require_roles(*roles: str):
    """Dependency factory: `Depends(require_roles("admin"))`. Returns the user document."""

    async def dependency(user: Annotated[dict, Depends(current_user)]) -> dict:
        if user["role"] not in roles:
            raise AppError(403, "FORBIDDEN", "You do not have permission to do this.")
        return user

    return dependency


CurrentUser = Annotated[dict, Depends(current_user)]
AdminUser = Annotated[dict, Depends(require_roles("admin"))]
StaffUser = Annotated[dict, Depends(require_roles("admin", "teacher"))]
