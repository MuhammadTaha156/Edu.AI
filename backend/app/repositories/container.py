from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.repositories.academic import (
    ClassesRepository,
    DepartmentsRepository,
    SettingsRepository,
    SubjectsRepository,
    TermsRepository,
)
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
    departments: DepartmentsRepository
    subjects: SubjectsRepository
    terms: TermsRepository
    classes: ClassesRepository
    settings: SettingsRepository


def build_academic_repositories(db: Any) -> dict[str, Any]:
    """The Phase 4 repositories work on anything with MongoDB's collection API (real or in-memory)."""
    return {
        "departments": DepartmentsRepository(db["departments"]),
        "subjects": SubjectsRepository(db["subjects"]),
        "terms": TermsRepository(db["academic_terms"]),
        "classes": ClassesRepository(db["classes"]),
        "settings": SettingsRepository(db["system_settings"]),
    }


def build_mongo_repositories(db: Any) -> Repositories:
    return Repositories(
        users=MongoUsersRepository(db),
        students=MongoStudentsRepository(db),
        revoked_tokens=MongoRevokedTokensRepository(db),
        audit=MongoAuditRepository(db),
        **build_academic_repositories(db),
    )
