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
from app.repositories.collection import CollectionRepository
from app.repositories.records import (
    AcademicRecordsRepository,
    AssignmentsRepository,
    AttendanceRepository,
    EngagementRepository,
    StudentRecordsRepository,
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
    student_records: StudentRecordsRepository
    attendance: AttendanceRepository
    assignments: AssignmentsRepository
    academic_records: AcademicRecordsRepository
    engagement: EngagementRepository
    interventions: CollectionRepository


def build_academic_repositories(db: Any) -> dict[str, Any]:
    """The Phase 4 and Phase 5 repositories work on anything with MongoDB's collection API (real or in-memory)."""
    return {
        "departments": DepartmentsRepository(db["departments"]),
        "subjects": SubjectsRepository(db["subjects"]),
        "terms": TermsRepository(db["academic_terms"]),
        "classes": ClassesRepository(db["classes"]),
        "settings": SettingsRepository(db["system_settings"]),
        "student_records": StudentRecordsRepository(db["students"]),
        "attendance": AttendanceRepository(db["attendance"]),
        "assignments": AssignmentsRepository(db["assignments"]),
        "academic_records": AcademicRecordsRepository(db["academic_records"]),
        "engagement": EngagementRepository(db["student_engagement"]),
        "interventions": CollectionRepository(db["interventions"]),  # read-only until Phase 12
    }


def build_mongo_repositories(db: Any) -> Repositories:
    return Repositories(
        users=MongoUsersRepository(db),
        students=MongoStudentsRepository(db),
        revoked_tokens=MongoRevokedTokensRepository(db),
        audit=MongoAuditRepository(db),
        **build_academic_repositories(db),
    )
