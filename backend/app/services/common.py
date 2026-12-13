"""Small helpers shared by the Phase 4 services."""
from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any

from bson import ObjectId

from app.core.errors import AppError
from app.repositories.collection import to_object_id

DUPLICATE_MESSAGES = {
    "uq_departments_name": ("name", "A department with this name already exists."),
    "uq_departments_code": ("code", "A department with this code already exists."),
    "uq_subjects_code": ("code", "A subject with this code already exists."),
    "uq_terms_year_term": ("term", "This term already exists for that academic year."),
    "uq_terms_single_current": ("is_current", "Another term was made current at the same moment. Try again."),
    "uq_classes_name_section_year": ("section", "A class with this name and section already exists for that academic year."),
}


def not_found(label: str) -> AppError:
    return AppError(404, "NOT_FOUND", f"{label} not found.")


def conflict(message: str, field: str | None = None) -> AppError:
    details = [{"field": field, "message": message, "type": "conflict"}] if field else []
    return AppError(409, "CONFLICT", message, details)


def conflict_for_index(index: str) -> AppError:
    field, message = DUPLICATE_MESSAGES.get(index, (None, "This record conflicts with an existing one."))
    return conflict(message, field)


def invalid(field: str, message: str) -> AppError:
    """422 in the same shape FastAPI uses for request validation, so the frontend maps it to the field."""
    return AppError(422, "VALIDATION_ERROR", "The request data is invalid.", [{"field": field, "message": message, "type": "value_error"}])


def oid_or_404(value: Any, label: str) -> ObjectId:
    oid = to_object_id(value)
    if oid is None:
        raise not_found(label)
    return oid


def as_oid_list(values: list[str]) -> list[ObjectId]:
    return [ObjectId(v) for v in values]


def date_to_datetime(d: date) -> datetime:
    """Calendar dates are stored as UTC midnight (MongoDB has no date-only type)."""
    return datetime(d.year, d.month, d.day, tzinfo=timezone.utc)


def datetime_to_date(value: datetime) -> date:
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc)
    return value.date()


def ref_department(doc: dict | None) -> dict | None:
    if not doc:
        return None
    return {"id": str(doc["_id"]), "code": doc["code"], "name": doc["name"], "status": doc["status"]}


def ref_user(doc: dict | None) -> dict | None:
    if not doc:
        return None
    return {"id": str(doc["_id"]), "full_name": doc["full_name"], "email": doc["email"], "role": doc["role"],
            "account_status": doc["account_status"]}


def ref_subject(doc: dict | None) -> dict | None:
    if not doc:
        return None
    return {"id": str(doc["_id"]), "code": doc["code"], "name": doc["name"], "status": doc["status"]}


def jsonable(value: Any) -> Any:
    """ObjectIds and datetimes inside free-form data (audit meta) become strings."""
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(k): jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(v) for v in value]
    return value
