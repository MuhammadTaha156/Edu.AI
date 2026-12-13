from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.repositories.base import AuditRepository, RevokedTokensRepository, StudentsRepository, UsersRepository
from app.repositories.mongo import (
    MongoAuditRepository,
    MongoRevokedTokensRepository,
    MongoStudentsRepository,
    MongoUsersRepository,
)


@dataclass
class Repositories:
    users: UsersRepository
    students: StudentsRepository
    revoked_tokens: RevokedTokensRepository
    audit: AuditRepository


def build_mongo_repositories(db: Any) -> Repositories:
    return Repositories(
        users=MongoUsersRepository(db),
        students=MongoStudentsRepository(db),
        revoked_tokens=MongoRevokedTokensRepository(db),
        audit=MongoAuditRepository(db),
    )
