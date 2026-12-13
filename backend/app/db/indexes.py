"""Indexes needed by authentication (Phase 3).

Idempotent: safe to run repeatedly. The rest of the schema's indexes are created in Phase 4.

Note on partial vs sparse: a MongoDB *sparse* unique index still indexes explicit nulls, so two students with
`user_id: null` would collide. These indexes use a partial filter so only real values are constrained.
"""
from __future__ import annotations

from typing import Any

from pymongo import ASCENDING, IndexModel

AUTH_INDEXES: dict[str, list[IndexModel]] = {
    "users": [
        IndexModel([("email", ASCENDING)], name="uq_users_email", unique=True),
        IndexModel([("role", ASCENDING), ("account_status", ASCENDING)], name="ix_users_role_status"),
        IndexModel(
            [("password_reset.token_hash", ASCENDING)],
            name="uq_users_reset_token",
            unique=True,
            partialFilterExpression={"password_reset.token_hash": {"$type": "string"}},
        ),
        IndexModel(
            [("email_verification.token_hash", ASCENDING)],
            name="uq_users_verification_token",
            unique=True,
            partialFilterExpression={"email_verification.token_hash": {"$type": "string"}},
        ),
    ],
    "revoked_tokens": [
        IndexModel([("jti", ASCENDING)], name="uq_revoked_jti", unique=True),
        IndexModel([("expires_at", ASCENDING)], name="ttl_revoked_expires", expireAfterSeconds=0),
    ],
    "students": [
        # Needed now so verification can link a student to an account atomically. The remaining students
        # indexes (class, department, text search) are created in Phase 4.
        IndexModel([("student_code", ASCENDING)], name="uq_students_code", unique=True),
        IndexModel([("email", ASCENDING)], name="uq_students_email", unique=True),
        IndexModel(
            [("user_id", ASCENDING)],
            name="uq_students_user_id",
            unique=True,
            partialFilterExpression={"user_id": {"$type": "objectId"}},
        ),
    ],
}


async def ensure_auth_indexes(db: Any) -> dict[str, list[str]]:
    created: dict[str, list[str]] = {}
    for collection, models in AUTH_INDEXES.items():
        created[collection] = await db[collection].create_indexes(models)
    return created
