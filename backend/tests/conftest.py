"""Shared test fixtures.

Tests never read backend/.env and never contact MongoDB Atlas (except the opt-in real-MongoDB contract tests,
which use a throwaway database; see tests/test_repository_contract.py).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

from app.core.config import Settings, clear_settings_cache
from app.core.security import hash_password
from app.main import create_app
from tests.fakes import FakeClock, RecordingEmailBackend, build_memory_repositories

ENV_NAMES = [
    "APP_ENV", "LOG_LEVEL", "DEMO_MODE", "MONGODB_URI", "MONGODB_URL", "DB_NAME", "DATABASE_NAME",
    "MONGO_SERVER_SELECTION_TIMEOUT_MS", "JWT_SECRET", "SECRET_KEY", "JWT_EXPIRE_MINUTES", "JWT_ISSUER",
    "JWT_AUDIENCE", "FRONTEND_URL", "CORS_ORIGINS", "EMAIL_BACKEND", "EMAIL_FROM", "SMTP_HOST", "SMTP_PORT",
    "SMTP_USER", "SMTP_PASSWORD", "MODEL_ARTIFACT_DIR", "MODEL_VERSION", "BCRYPT_ROUNDS",
]

STRONG_SECRET = "t" * 40  # test value only
TEST_URI = "mongodb://test-user:test-password@127.0.0.1:1/?directConnection=true"
GOOD_PASSWORD = "Sup3rSecret1"  # test value only


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    for name in ENV_NAMES:
        monkeypatch.delenv(name, raising=False)
    clear_settings_cache()
    yield
    clear_settings_cache()


@pytest.fixture
def make_settings():
    def _make(**overrides) -> Settings:
        values = {
            "MONGODB_URI": TEST_URI,
            "DB_NAME": "eduai_test",
            "JWT_SECRET": STRONG_SECRET,
            "MONGO_SERVER_SELECTION_TIMEOUT_MS": 300,
            "BCRYPT_ROUNDS": 4,  # fast hashing for tests only; production requires 12+
        }
        values.update(overrides)
        return Settings(_env_file=None, **values)

    return _make


@dataclass
class AppContext:
    app: Any
    client: TestClient
    settings: Settings
    repos: Any
    email: RecordingEmailBackend
    clock: FakeClock

    # ---- helpers that create data directly in the in-memory repositories
    def add_student(self, code="STU-2025-0101", email="student@example.test", **kw) -> dict:
        return self.repos.students.add(student_code=code, email=email, **kw)

    def make_user(self, *, email: str, role: str = "teacher", password: str = GOOD_PASSWORD, status: str = "active",
                  must_change: bool = False, full_name: str | None = None, **extra) -> dict:
        now = self.clock()
        doc = {
            "full_name": full_name or f"{role.title()} Test",
            "email": email,
            "password_hash": hash_password(password, self.settings.bcrypt_rounds),
            "role": role,
            "account_status": status,
            "must_change_password": must_change,
            "tokens_valid_after": None,
            "failed_login_count": 0,
            "created_at": now,
            "updated_at": now,
            **extra,
        }
        doc["_id"] = ObjectId()
        self.repos.users.docs[doc["_id"]] = doc  # in-memory store: direct insert, no event loop needed
        return dict(doc)

    def user_doc(self, user_id) -> dict:
        """Current stored document (for assertions)."""
        return self.repos.users.docs[ObjectId(str(user_id))]

    def login(self, email: str, password: str = GOOD_PASSWORD):
        return self.client.post("/api/v1/auth/login", json={"email": email, "password": password})

    def token_for(self, email: str, password: str = GOOD_PASSWORD) -> str:
        response = self.login(email, password)
        assert response.status_code == 200, response.text
        return response.json()["access_token"]

    @staticmethod
    def bearer(token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def ctx(make_settings):
    settings = make_settings()
    repos = build_memory_repositories()
    email = RecordingEmailBackend()
    clock = FakeClock()
    app = create_app(settings, repos=repos, email=email, clock=clock)
    with TestClient(app, raise_server_exceptions=False) as client:
        yield AppContext(app=app, client=client, settings=settings, repos=repos, email=email, clock=clock)
