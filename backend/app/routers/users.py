from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request, Response

from app.core.deps import AdminUser, client_ip, get_user_service
from app.schemas.user import (
    SetupInfo,
    UserCreated,
    UserCreateRequest,
    UserOut,
    UserPage,
    UserUpdated,
    UserUpdateRequest,
)
from app.services.user_service import UserService

router = APIRouter(prefix="/api/v1/users", tags=["users"])

Users = Annotated[UserService, Depends(get_user_service)]


@router.post("", response_model=UserCreated, status_code=201)
async def create_user(body: UserCreateRequest, request: Request, admin: AdminUser, users: Users):
    """Create a teacher or admin. The temporary password in the response is shown once and cannot be retrieved again."""
    stored, temp_password, expires = await users.create(
        actor=admin, full_name=body.full_name, email=body.email, role=body.role,
        teacher_profile=body.teacher_profile, ip=client_ip(request),
    )
    return UserCreated(user=UserOut.from_doc(stored), setup=SetupInfo(temporary_password=temp_password, expires_at=expires))


@router.get("", response_model=UserPage)
async def list_users(
    admin: AdminUser,
    users: Users,
    role: Literal["admin", "teacher", "student"] | None = None,
    status: Literal["active", "pending_verification", "inactive"] | None = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
):
    items, total = await users.list(role=role, status=status, q=q, page=page, page_size=page_size)
    return UserPage(items=[UserOut.from_doc(u) for u in items], total=total, page=page, page_size=page_size)


@router.get("/{user_id}", response_model=UserOut)
async def get_user(user_id: str, admin: AdminUser, users: Users):
    return UserOut.from_doc(await users.get(user_id))


@router.patch("/{user_id}", response_model=UserUpdated)
async def update_user(user_id: str, body: UserUpdateRequest, request: Request, admin: AdminUser, users: Users):
    changes = body.model_dump(exclude_unset=True)
    if body.teacher_profile is not None:
        changes["teacher_profile"] = body.teacher_profile
    updated, temp = await users.update(actor=admin, user_id=user_id, changes=changes, ip=client_ip(request))
    setup = SetupInfo(temporary_password=temp[0], expires_at=temp[1]) if temp else None
    return UserUpdated(user=UserOut.from_doc(updated), setup=setup)


@router.delete("/{user_id}", status_code=204)
async def deactivate_user(user_id: str, request: Request, admin: AdminUser, users: Users):
    """Soft delete: sets the account inactive and invalidates its sessions. Nothing is removed from the database."""
    await users.deactivate(actor=admin, user_id=user_id, ip=client_ip(request))
    return Response(status_code=204)
