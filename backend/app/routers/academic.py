"""Academic structure endpoints (implementation_plan.md 10.3).

Roles: departments and subjects are read by administrators and teachers; academic terms by every signed-in user;
classes by administrators (all) and teachers (only their own). Every write is administrator only.
"""
from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request

from app.core.deps import AdminUser, CurrentUser, StaffUser, client_ip, get_academic_service
from app.core.pagination import Paging
from app.schemas.academic import (
    ClassCreate,
    ClassDetail,
    ClassPage,
    ClassUpdate,
    DepartmentCreate,
    DepartmentOut,
    DepartmentPage,
    DepartmentUpdate,
    SubjectCreate,
    SubjectOut,
    SubjectPage,
    SubjectUpdate,
    TermCreate,
    TermOut,
    TermPage,
    TermUpdate,
)
from app.services.academic_service import AcademicService

router = APIRouter(prefix="/api/v1", tags=["academic structure"])

Academic = Annotated[AcademicService, Depends(get_academic_service)]
Search = Annotated[str | None, Query(max_length=100)]
StatusFilter = Annotated[Literal["active", "inactive"] | None, Query()]
ObjectIdQuery = Annotated[str | None, Query(pattern=r"^[0-9a-fA-F]{24}$")]
YearQuery = Annotated[str | None, Query(pattern=r"^\d{4}-\d{2}$")]


def page(items, total, paging):
    return {"items": items, "total": total, "page": paging.page, "page_size": paging.page_size}


# ----------------------------------------------------------------------------- departments
@router.get("/departments", response_model=DepartmentPage)
async def list_departments(user: StaffUser, svc: Academic, paging: Paging, q: Search = None, status: StatusFilter = None):
    items, total = await svc.list_departments(q=q, status=status, skip=paging.skip, limit=paging.page_size)
    return page(items, total, paging)


@router.post("/departments", response_model=DepartmentOut, status_code=201)
async def create_department(body: DepartmentCreate, request: Request, admin: AdminUser, svc: Academic):
    return await svc.create_department(actor=admin, data=body.model_dump(), ip=client_ip(request))


@router.patch("/departments/{department_id}", response_model=DepartmentOut)
async def update_department(department_id: str, body: DepartmentUpdate, request: Request, admin: AdminUser, svc: Academic):
    return await svc.update_department(actor=admin, department_id=department_id, data=body.model_dump(exclude_unset=True),
                                       ip=client_ip(request))


# ----------------------------------------------------------------------------- subjects
@router.get("/subjects", response_model=SubjectPage)
async def list_subjects(user: StaffUser, svc: Academic, paging: Paging, q: Search = None,
                        department_id: ObjectIdQuery = None, status: StatusFilter = None):
    items, total = await svc.list_subjects(q=q, department_id=department_id, status=status, skip=paging.skip, limit=paging.page_size)
    return page(items, total, paging)


@router.post("/subjects", response_model=SubjectOut, status_code=201)
async def create_subject(body: SubjectCreate, request: Request, admin: AdminUser, svc: Academic):
    return await svc.create_subject(actor=admin, data=body.model_dump(), ip=client_ip(request))


@router.patch("/subjects/{subject_id}", response_model=SubjectOut)
async def update_subject(subject_id: str, body: SubjectUpdate, request: Request, admin: AdminUser, svc: Academic):
    return await svc.update_subject(actor=admin, subject_id=subject_id, data=body.model_dump(exclude_unset=True), ip=client_ip(request))


# ----------------------------------------------------------------------------- academic terms
@router.get("/terms", response_model=TermPage)
async def list_terms(user: CurrentUser, svc: Academic, paging: Paging, academic_year: YearQuery = None, is_current: bool | None = None):
    items, total = await svc.list_terms(academic_year=academic_year, is_current=is_current, skip=paging.skip, limit=paging.page_size)
    return page(items, total, paging)


@router.post("/terms", response_model=TermOut, status_code=201)
async def create_term(body: TermCreate, request: Request, admin: AdminUser, svc: Academic):
    return await svc.create_term(actor=admin, data=body.model_dump(), ip=client_ip(request))


@router.patch("/terms/{term_id}", response_model=TermOut)
async def update_term(term_id: str, body: TermUpdate, request: Request, admin: AdminUser, svc: Academic):
    return await svc.update_term(actor=admin, term_id=term_id, data=body.model_dump(exclude_unset=True), ip=client_ip(request))


# ----------------------------------------------------------------------------- classes
@router.get("/classes", response_model=ClassPage)
async def list_classes(
    user: StaffUser,
    svc: Academic,
    paging: Paging,
    q: Search = None,
    department_id: ObjectIdQuery = None,
    academic_year: YearQuery = None,
    semester: Annotated[int | None, Query(ge=1, le=12)] = None,
    status: StatusFilter = None,
    teacher_id: ObjectIdQuery = None,
):
    """Teachers always receive only the classes they are assigned to; `teacher_id` is ignored for them."""
    items, total = await svc.list_classes(actor=user, q=q, department_id=department_id, academic_year=academic_year,
                                          semester=semester, status=status, teacher_id=teacher_id,
                                          skip=paging.skip, limit=paging.page_size)
    return page(items, total, paging)


@router.post("/classes", response_model=ClassDetail, status_code=201)
async def create_class(body: ClassCreate, request: Request, admin: AdminUser, svc: Academic):
    return await svc.create_class(actor=admin, data=body.model_dump(), ip=client_ip(request))


@router.get("/classes/{class_id}", response_model=ClassDetail)
async def get_class(class_id: str, user: StaffUser, svc: Academic):
    return await svc.get_class(actor=user, class_id=class_id)


@router.patch("/classes/{class_id}", response_model=ClassDetail)
async def update_class(class_id: str, body: ClassUpdate, request: Request, admin: AdminUser, svc: Academic):
    return await svc.update_class(actor=admin, class_id=class_id, data=body.model_dump(exclude_unset=True), ip=client_ip(request))
