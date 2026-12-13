"""Repository interfaces for authentication.

The services depend only on these. MongoDB implementations live in `mongo.py`; the test suite has in-memory
implementations and runs the same contract tests against both (tests/test_repository_contract.py).

Conventions: documents are plain dicts; `_id` is an ObjectId; datetimes are timezone-aware UTC.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Iterable


class DuplicateKeyError(Exception):
    """A unique constraint (for example users.email) was violated. `index` names the index when known."""

    def __init__(self, index: str = "") -> None:
        super().__init__(index)
        self.index = index


class UsersRepository(ABC):
    @abstractmethod
    async def create(self, doc: dict) -> dict:
        """Insert and return the stored document (with `_id`). Raises DuplicateKeyError on duplicate email."""

    @abstractmethod
    async def get(self, user_id: str) -> dict | None: ...

    @abstractmethod
    async def get_by_email(self, email: str) -> dict | None: ...

    @abstractmethod
    async def get_by_reset_token_hash(self, token_hash: str) -> dict | None: ...

    @abstractmethod
    async def get_by_verification_token_hash(self, token_hash: str) -> dict | None: ...

    @abstractmethod
    async def update(
        self,
        user_id: str,
        set_fields: dict[str, Any] | None = None,
        unset_fields: Iterable[str] = (),
        where: dict[str, Any] | None = None,
    ) -> bool:
        """Apply $set/$unset. `where` adds equality conditions (compare-and-set). True if a document matched."""

    @abstractmethod
    async def increment_failed_logins(self, user_id: str) -> int:
        """Atomically add 1 to failed_login_count and return the new value."""

    @abstractmethod
    async def list(self, *, role: str | None, status: str | None, q: str | None, skip: int, limit: int) -> tuple[list[dict], int]: ...

    @abstractmethod
    async def count_active_admins(self, exclude_id: str | None = None) -> int: ...

    @abstractmethod
    async def get_many(self, ids: Iterable[Any]) -> dict:
        """{ObjectId: user document} for the ids that exist. Unknown or malformed ids are ignored."""


class StudentsRepository(ABC):
    """Only what authentication needs. Student CRUD arrives in Phase 5."""

    @abstractmethod
    async def find_for_registration(self, student_code: str, email: str) -> dict | None:
        """The one ACTIVE student with this code and (lower-cased) email whose user_id is not set."""

    @abstractmethod
    async def link_user(self, student_id: Any, user_id: Any) -> bool:
        """Atomically set user_id only if it is still unset. True if this call made the link."""

    @abstractmethod
    async def unlink_user(self, student_id: Any, user_id: Any) -> None:
        """Compensating action: clear user_id if it equals `user_id`."""

    @abstractmethod
    async def get_by_user_id(self, user_id: str) -> dict | None: ...

    @abstractmethod
    async def count_by_class(self, class_ids: Iterable[Any]) -> dict:
        """{class ObjectId: number of ACTIVE students in that class}. Classes with none are omitted."""


class RevokedTokensRepository(ABC):
    @abstractmethod
    async def revoke(self, jti: str, user_id: str, expires_at: datetime, reason: str, revoked_at: datetime) -> None:
        """Upsert. Calling twice for the same jti is not an error."""

    @abstractmethod
    async def is_revoked(self, jti: str) -> bool: ...


class AuditRepository(ABC):
    @abstractmethod
    async def add(self, entry: dict) -> None: ...

    @abstractmethod
    async def list(self, *, action: str | None, actor_id: Any, entity: str | None, entity_id: Any,
                   date_from: datetime | None, date_to: datetime | None, skip: int, limit: int) -> tuple[list[dict], int]:
        """Newest first. `action` matches exactly or as a prefix ending in '.', e.g. 'user.' matches 'user.create'."""

    @abstractmethod
    async def recent(self, query: dict, limit: int) -> list[dict]:
        """Newest entries matching a MongoDB query (used by the dashboard activity feeds)."""
