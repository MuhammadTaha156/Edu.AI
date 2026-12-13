"""Indexes and $jsonSchema validators for the 16-collection design (implementation_plan.md section 9, decision D-18).

Everything here is idempotent and additive: running it creates missing collections, indexes and validators, and
never deletes documents. Run with `python scripts/create_indexes.py`.

Notes
- Partial unique indexes are used instead of sparse ones where a field can be null: a sparse unique index still
  indexes explicit nulls, so two documents with `user_id: null` would collide.
- Case-insensitive uniqueness (department names, class names) uses a collation with strength 2.
- The in-memory test database builds its unique constraints from these same definitions, so tests enforce
  exactly what production enforces.
- Validators are applied to the academic collections (Phase 4: structure and settings; Phase 5: students,
  attendance, assignments, academic records, engagement). Each was added while its collection was still empty in the
  real database. `users`, `revoked_tokens`, `audit_logs` and the later-phase collections keep no validator, so existing
  documents are never rejected on update; their rules live in the API layer.
"""
from __future__ import annotations

from typing import Any

from pymongo import ASCENDING, DESCENDING, TEXT, IndexModel
from pymongo.errors import CollectionInvalid

CI = {"locale": "en", "strength": 2}  # case-insensitive comparison for unique names

ALL_INDEXES: dict[str, list[IndexModel]] = {
    # ------------------------------------------------------------------ authentication (Phase 3)
    "users": [
        IndexModel([("email", ASCENDING)], name="uq_users_email", unique=True),
        IndexModel([("role", ASCENDING), ("account_status", ASCENDING)], name="ix_users_role_status"),
        IndexModel([("password_reset.token_hash", ASCENDING)], name="uq_users_reset_token", unique=True,
                   partialFilterExpression={"password_reset.token_hash": {"$type": "string"}}),
        IndexModel([("email_verification.token_hash", ASCENDING)], name="uq_users_verification_token", unique=True,
                   partialFilterExpression={"email_verification.token_hash": {"$type": "string"}}),
    ],
    "revoked_tokens": [
        IndexModel([("jti", ASCENDING)], name="uq_revoked_jti", unique=True),
        IndexModel([("expires_at", ASCENDING)], name="ttl_revoked_expires", expireAfterSeconds=0),
    ],
    # ------------------------------------------------------------------ academic structure (Phase 4)
    "departments": [
        IndexModel([("name", ASCENDING)], name="uq_departments_name", unique=True, collation=CI),
        IndexModel([("code", ASCENDING)], name="uq_departments_code", unique=True),
        IndexModel([("status", ASCENDING)], name="ix_departments_status"),
    ],
    "subjects": [
        IndexModel([("code", ASCENDING)], name="uq_subjects_code", unique=True),
        IndexModel([("department_id", ASCENDING)], name="ix_subjects_department"),
    ],
    "academic_terms": [
        IndexModel([("academic_year", ASCENDING), ("term", ASCENDING)], name="uq_terms_year_term", unique=True),
        # At most one current term, enforced by the database itself.
        IndexModel([("is_current", ASCENDING)], name="uq_terms_single_current", unique=True,
                   partialFilterExpression={"is_current": True}),
        IndexModel([("start_date", DESCENDING)], name="ix_terms_start"),
    ],
    "classes": [
        IndexModel([("class_name", ASCENDING), ("section", ASCENDING), ("academic_year", ASCENDING)],
                   name="uq_classes_name_section_year", unique=True, collation=CI),
        IndexModel([("teacher_ids", ASCENDING)], name="ix_classes_teachers"),
        IndexModel([("department_id", ASCENDING)], name="ix_classes_department"),
        IndexModel([("subject_ids", ASCENDING)], name="ix_classes_subjects"),
    ],
    # ------------------------------------------------------------------ students and records (used from Phase 5)
    "students": [
        IndexModel([("student_code", ASCENDING)], name="uq_students_code", unique=True),
        IndexModel([("email", ASCENDING)], name="uq_students_email", unique=True),
        IndexModel([("user_id", ASCENDING)], name="uq_students_user_id", unique=True,
                   partialFilterExpression={"user_id": {"$type": "objectId"}}),
        IndexModel([("class_id", ASCENDING), ("status", ASCENDING)], name="ix_students_class_status"),
        IndexModel([("department_id", ASCENDING), ("semester", ASCENDING)], name="ix_students_department_semester"),
        IndexModel([("full_name", TEXT), ("student_code", TEXT)], name="tx_students_name_code"),
    ],
    "attendance": [
        IndexModel([("student_id", ASCENDING), ("subject_id", ASCENDING), ("date", ASCENDING)],
                   name="uq_attendance_student_subject_date", unique=True),
        IndexModel([("class_id", ASCENDING), ("subject_id", ASCENDING), ("date", ASCENDING)], name="ix_attendance_class_subject_date"),
        IndexModel([("student_id", ASCENDING), ("term_id", ASCENDING)], name="ix_attendance_student_term"),
    ],
    "assignments": [
        IndexModel([("class_id", ASCENDING), ("deadline", ASCENDING)], name="ix_assignments_class_deadline"),
        IndexModel([("subject_id", ASCENDING)], name="ix_assignments_subject"),
        IndexModel([("scores.student_id", ASCENDING)], name="ix_assignments_score_student"),
    ],
    "academic_records": [
        IndexModel([("student_id", ASCENDING), ("exam_group_id", ASCENDING)], name="uq_records_student_exam", unique=True,
                   partialFilterExpression={"exam_group_id": {"$type": "string"}}),
        IndexModel([("class_id", ASCENDING), ("exam_group_id", ASCENDING)], name="ix_records_class_exam"),
        IndexModel([("student_id", ASCENDING), ("subject_id", ASCENDING), ("academic_year", ASCENDING)], name="ix_records_student_subject_year"),
        IndexModel([("subject_id", ASCENDING), ("academic_year", ASCENDING)], name="ix_records_subject_year"),
    ],
    "student_engagement": [
        IndexModel([("student_id", ASCENDING), ("metric", ASCENDING), ("period_start", ASCENDING),
                    ("class_id", ASCENDING), ("subject_id", ASCENDING)], name="uq_engagement_period", unique=True),
        IndexModel([("student_id", ASCENDING), ("term_id", ASCENDING), ("metric", ASCENDING)], name="ix_engagement_student_term_metric"),
    ],
    "predictions": [
        IndexModel([("student_id", ASCENDING), ("created_at", DESCENDING)], name="ix_predictions_student_recent"),
        IndexModel([("risk_level", ASCENDING), ("created_at", DESCENDING)], name="ix_predictions_risk_recent"),
        IndexModel([("model_version", ASCENDING)], name="ix_predictions_model"),
    ],
    "interventions": [
        IndexModel([("student_id", ASCENDING), ("created_at", DESCENDING)], name="ix_interventions_student_recent"),
        IndexModel([("teacher_id", ASCENDING), ("status", ASCENDING)], name="ix_interventions_teacher_status"),
        IndexModel([("follow_up_date", ASCENDING)], name="ix_interventions_follow_up"),
    ],
    "notifications": [
        IndexModel([("user_id", ASCENDING), ("is_read", ASCENDING), ("created_at", DESCENDING)], name="ix_notifications_user_unread"),
        IndexModel([("created_at", ASCENDING)], name="ttl_notifications_180d", expireAfterSeconds=180 * 24 * 3600),
    ],
    # ------------------------------------------------------------------ operations
    "audit_logs": [
        IndexModel([("created_at", DESCENDING)], name="ix_audit_recent"),
        IndexModel([("actor_id", ASCENDING), ("created_at", DESCENDING)], name="ix_audit_actor"),
        IndexModel([("entity", ASCENDING), ("entity_id", ASCENDING)], name="ix_audit_entity"),
    ],
    "system_settings": [],  # a single document with _id "global"; the _id index is enough
}

COLLECTIONS = tuple(ALL_INDEXES)
assert len(COLLECTIONS) == 16, "D-18 approves exactly 16 collections"

# Kept for Phase 3 callers: the subset needed for authentication.
AUTH_INDEXES = {name: ALL_INDEXES[name] for name in ("users", "revoked_tokens", "students")}

_NUMBER = {"bsonType": ["int", "long", "double", "decimal"]}
_INT = {"bsonType": ["int", "long"]}
_STATUS = {"enum": ["active", "inactive"]}
_STAMPS = {"created_at": {"bsonType": "date"}, "updated_at": {"bsonType": "date"}}

VALIDATORS: dict[str, dict] = {
    "departments": {"$jsonSchema": {
        "bsonType": "object",
        "required": ["name", "code", "status", "created_at", "updated_at"],
        "properties": {
            "name": {"bsonType": "string", "minLength": 2, "maxLength": 100},
            "code": {"bsonType": "string", "pattern": "^[A-Z0-9][A-Z0-9-]{1,15}$"},
            "status": _STATUS,
            "head_user_id": {"bsonType": ["objectId", "null"]},
            **_STAMPS,
        },
    }},
    "subjects": {"$jsonSchema": {
        "bsonType": "object",
        "required": ["code", "name", "department_id", "status", "created_at", "updated_at"],
        "properties": {
            "code": {"bsonType": "string", "pattern": "^[A-Z0-9][A-Z0-9-]{1,19}$"},
            "name": {"bsonType": "string", "minLength": 2, "maxLength": 120},
            "department_id": {"bsonType": "objectId"},
            "credit_hours": {"bsonType": ["int", "long", "double", "decimal", "null"], "minimum": 0, "maximum": 20},
            "status": _STATUS,
            **_STAMPS,
        },
    }},
    "academic_terms": {"$jsonSchema": {
        "bsonType": "object",
        "required": ["academic_year", "term", "label", "start_date", "end_date", "is_current", "created_at", "updated_at"],
        "properties": {
            "academic_year": {"bsonType": "string", "pattern": "^[0-9]{4}-[0-9]{2}$"},
            "term": {"enum": ["Fall", "Spring", "Summer"]},
            "label": {"bsonType": "string", "minLength": 1, "maxLength": 60},
            "start_date": {"bsonType": "date"},
            "end_date": {"bsonType": "date"},
            "is_current": {"bsonType": "bool"},
            **_STAMPS,
        },
    }},
    "classes": {"$jsonSchema": {
        "bsonType": "object",
        "required": ["class_name", "section", "department_id", "semester", "academic_year", "teacher_ids",
                     "subject_ids", "status", "created_at", "updated_at"],
        "properties": {
            "class_name": {"bsonType": "string", "minLength": 2, "maxLength": 40},
            "section": {"bsonType": "string", "minLength": 1, "maxLength": 10},
            "department_id": {"bsonType": "objectId"},
            "semester": {**_INT, "minimum": 1, "maximum": 12},
            "academic_year": {"bsonType": "string", "pattern": "^[0-9]{4}-[0-9]{2}$"},
            "teacher_ids": {"bsonType": "array", "maxItems": 20, "items": {"bsonType": "objectId"}},
            "subject_ids": {"bsonType": "array", "maxItems": 30, "items": {"bsonType": "objectId"}},
            "status": _STATUS,
            **_STAMPS,
        },
    }},
    # ------------------------------------------------------------------ Phase 5 (these collections were empty when added)
    "students": {"$jsonSchema": {
        "bsonType": "object",
        "required": ["student_code", "full_name", "email", "department_id", "class_id", "semester", "program",
                     "enrollment_date", "status", "created_at", "updated_at"],
        "properties": {
            "student_code": {"bsonType": "string", "pattern": "^STU-[0-9]{4}-[0-9]{4,}$"},
            "user_id": {"bsonType": ["objectId", "null"]},
            "full_name": {"bsonType": "string", "minLength": 2, "maxLength": 100},
            "email": {"bsonType": "string", "minLength": 3, "maxLength": 254},
            "phone": {"bsonType": ["string", "null"], "maxLength": 32},
            "address": {"bsonType": ["string", "null"], "maxLength": 300},
            "department_id": {"bsonType": "objectId"},
            "class_id": {"bsonType": "objectId"},
            "program": {"bsonType": "string", "minLength": 1, "maxLength": 80},
            "semester": {**_INT, "minimum": 1, "maximum": 12},
            "enrollment_date": {"bsonType": "date"},
            "status": _STATUS,
            **_STAMPS,
        },
    }},
    "attendance": {"$jsonSchema": {
        "bsonType": "object",
        "required": ["student_id", "class_id", "subject_id", "term_id", "date", "status", "recorded_by", "recorded_at"],
        "properties": {
            "student_id": {"bsonType": "objectId"},
            "class_id": {"bsonType": "objectId"},
            "subject_id": {"bsonType": "objectId"},
            "term_id": {"bsonType": "objectId"},
            "date": {"bsonType": "date"},
            "status": {"enum": ["present", "absent", "leave"]},
            "recorded_by": {"bsonType": "objectId"},
            "recorded_at": {"bsonType": "date"},
        },
    }},
    "assignments": {"$jsonSchema": {
        "bsonType": "object",
        "required": ["title", "class_id", "subject_id", "term_id", "maximum_marks", "deadline", "scores", "created_by",
                     "created_at", "updated_at"],
        "properties": {
            "title": {"bsonType": "string", "minLength": 2, "maxLength": 120},
            "description": {"bsonType": ["string", "null"], "maxLength": 2000},
            "class_id": {"bsonType": "objectId"},
            "subject_id": {"bsonType": "objectId"},
            "term_id": {"bsonType": "objectId"},
            "maximum_marks": {**_NUMBER, "minimum": 0, "exclusiveMinimum": True, "maximum": 1000},
            "deadline": {"bsonType": "date"},
            "scores": {"bsonType": "array", "maxItems": 300, "items": {
                "bsonType": "object",
                "required": ["student_id", "marks_obtained", "graded_by", "graded_at"],
                "properties": {
                    "student_id": {"bsonType": "objectId"},
                    "marks_obtained": {**_NUMBER, "minimum": 0},
                    "submitted_at": {"bsonType": ["date", "null"]},
                    "graded_by": {"bsonType": "objectId"},
                    "graded_at": {"bsonType": "date"},
                },
            }},
            "created_by": {"bsonType": "objectId"},
            **_STAMPS,
        },
    }},
    "academic_records": {"$jsonSchema": {
        "bsonType": "object",
        "required": ["student_id", "subject_id", "class_id", "term_id", "semester", "academic_year", "exam_type", "exam_title",
                     "exam_date", "exam_group_id", "marks_obtained", "total_marks", "recorded_by", "recorded_at"],
        "properties": {
            "student_id": {"bsonType": "objectId"},
            "subject_id": {"bsonType": "objectId"},
            "class_id": {"bsonType": "objectId"},
            "term_id": {"bsonType": "objectId"},
            "semester": {**_INT, "minimum": 1, "maximum": 12},
            "academic_year": {"bsonType": "string", "pattern": "^[0-9]{4}-[0-9]{2}$"},
            "exam_type": {"enum": ["quiz", "midterm", "final", "previous"]},
            "exam_title": {"bsonType": "string", "minLength": 2, "maxLength": 120},
            "exam_date": {"bsonType": "date"},
            "exam_group_id": {"bsonType": "string", "minLength": 8, "maxLength": 64},
            "marks_obtained": {**_NUMBER, "minimum": 0},
            "total_marks": {**_NUMBER, "minimum": 0, "exclusiveMinimum": True, "maximum": 1000},
            "recorded_by": {"bsonType": "objectId"},
            "recorded_at": {"bsonType": "date"},
        },
    }},
    "student_engagement": {"$jsonSchema": {
        "bsonType": "object",
        "required": ["student_id", "metric", "value", "period_start", "period_end", "term_id", "source", "recorded_by",
                     "recorded_at", "updated_at", "revision"],
        "properties": {
            "student_id": {"bsonType": "objectId"},
            "metric": {"enum": ["study_hours_per_week", "class_participation"]},
            "value": {**_NUMBER, "minimum": 0, "maximum": 168},
            "period_start": {"bsonType": "date"},
            "period_end": {"bsonType": "date"},
            "term_id": {"bsonType": "objectId"},
            "class_id": {"bsonType": ["objectId", "null"]},
            "subject_id": {"bsonType": ["objectId", "null"]},
            "source": {"enum": ["student_self_report", "teacher_observation", "admin_correction"]},
            "recorded_by": {"bsonType": "objectId"},
            "revision": {**_INT, "minimum": 1},
        },
    }},
    "system_settings": {"$jsonSchema": {
        "bsonType": "object",
        "required": ["_id", "category_thresholds", "attendance", "risk_policy", "engagement_rules"],
        "properties": {
            "_id": {"enum": ["global"]},
            "category_thresholds": {"bsonType": "object", "required": ["at_risk_below", "good_from"],
                                    "properties": {"at_risk_below": _NUMBER, "good_from": _NUMBER}},
            "attendance": {"bsonType": "object", "required": ["threshold", "target"],
                           "properties": {"threshold": _NUMBER, "target": _NUMBER}},
            "risk_policy": {"bsonType": "object", "required": ["version", "weights", "medium_from", "high_from"],
                            "properties": {"version": {**_INT, "minimum": 1}}},
            "engagement_rules": {"bsonType": "object"},
        },
    }},
}


async def ensure_indexes(db: Any, collections: tuple[str, ...] | None = None) -> dict[str, list[str]]:
    """Create the indexes (and therefore the collections). Existing indexes with the same definition are left alone."""
    created: dict[str, list[str]] = {}
    for name in collections or COLLECTIONS:
        models = ALL_INDEXES[name]
        if models:
            created[name] = await db[name].create_indexes(models)
        else:
            created[name] = []
    return created


async def ensure_collections(db: Any) -> list[str]:
    """Make sure every approved collection exists, even ones that only have the _id index."""
    existing = set(await db.list_collection_names())
    made = []
    for name in COLLECTIONS:
        if name not in existing:
            try:
                await db.create_collection(name)
                made.append(name)
            except CollectionInvalid:
                pass  # created concurrently
    return made


async def ensure_validators(db: Any) -> list[str]:
    """Apply (or refresh) the $jsonSchema validators. validationLevel=strict, validationAction=error."""
    applied = []
    for name, validator in VALIDATORS.items():
        await db.command({"collMod": name, "validator": validator, "validationLevel": "strict", "validationAction": "error"})
        applied.append(name)
    return applied


async def ensure_schema(db: Any) -> dict[str, Any]:
    made = await ensure_collections(db)
    indexes = await ensure_indexes(db)
    validators = await ensure_validators(db)
    return {"collections_created": made, "indexes": indexes, "validators": validators}


async def ensure_auth_indexes(db: Any) -> dict[str, list[str]]:
    """Phase 3 entry point, kept for compatibility."""
    return await ensure_indexes(db, tuple(AUTH_INDEXES))
