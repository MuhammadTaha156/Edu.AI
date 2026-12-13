from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from app.core.deps import (
    bearer_token,
    client_ip,
    current_user_allow_password_change,
    get_auth_service,
)
from app.schemas.auth import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    GenericMessage,
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    VerifyEmailRequest,
)
from app.schemas.user import LoginResponse, MeOut
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

Auth = Annotated[AuthService, Depends(get_auth_service)]


async def _me(auth: AuthService, user: dict) -> MeOut:
    out = MeOut.from_doc(user)
    student = await auth.student_link(user)
    if student:
        out.student_id = str(student["_id"])
        out.student_code = student.get("student_code")
    return out


@router.post("/register", response_model=GenericMessage, status_code=202)
async def register(body: RegisterRequest, request: Request, auth: Auth):
    """Student self-registration. The response is the same whether or not the details matched a student record."""
    return await auth.register_student(
        student_code=body.student_code, email=body.email, password=body.password, ip=client_ip(request)
    )


@router.post("/verify-email", status_code=204)
async def verify_email(body: VerifyEmailRequest, request: Request, auth: Auth):
    await auth.verify_email(token=body.token, password=body.password, ip=client_ip(request))
    return Response(status_code=204)


@router.post("/login", response_model=LoginResponse)
async def login(body: LoginRequest, request: Request, auth: Auth):
    issued, user = await auth.login(email=body.email, password=body.password, ip=client_ip(request))
    return LoginResponse(access_token=issued.access_token, expires_in=issued.expires_in, user=await _me(auth, user))


@router.post("/logout", status_code=204)
async def logout(request: Request, token: Annotated[str, Depends(bearer_token)], auth: Auth):
    """Revokes only the token used for this request. Calling it again with the same token also returns 204."""
    await auth.logout(token=token, ip=client_ip(request))
    return Response(status_code=204)


@router.get("/me", response_model=MeOut)
async def me(user: Annotated[dict, Depends(current_user_allow_password_change)], auth: Auth):
    return await _me(auth, user)


@router.patch("/me", response_model=MeOut)
async def update_me(body: ProfileUpdateRequest, user: Annotated[dict, Depends(current_user_allow_password_change)], auth: Auth):
    updated = await auth.update_profile(user=user, full_name=body.full_name, phone=body.phone)
    return await _me(auth, updated)


@router.post("/forgot-password", response_model=GenericMessage, status_code=202)
async def forgot_password(body: ForgotPasswordRequest, request: Request, auth: Auth):
    return await auth.forgot_password(email=body.email, ip=client_ip(request))


@router.post("/reset-password", status_code=204)
async def reset_password(body: ResetPasswordRequest, request: Request, auth: Auth):
    await auth.reset_password(token=body.token, new_password=body.new_password, ip=client_ip(request))
    return Response(status_code=204)


@router.post("/change-password", response_model=TokenResponse)
async def change_password(
    body: ChangePasswordRequest,
    request: Request,
    user: Annotated[dict, Depends(current_user_allow_password_change)],
    auth: Auth,
):
    issued = await auth.change_password(
        user=user, current_password=body.current_password, new_password=body.new_password, ip=client_ip(request)
    )
    return TokenResponse(access_token=issued.access_token, expires_in=issued.expires_in)
