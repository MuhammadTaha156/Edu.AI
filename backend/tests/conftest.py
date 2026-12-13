"""Shared test fixtures.

Tests never read backend/.env and never contact MongoDB Atlas.
"""
from __future__ import annotations

import pytest

from app.core.config import Settings, clear_settings_cache

ENV_NAMES = [
    "APP_ENV", "LOG_LEVEL", "DEMO_MODE", "MONGODB_URI", "MONGODB_URL", "DB_NAME", "DATABASE_NAME",
    "MONGO_SERVER_SELECTION_TIMEOUT_MS", "JWT_SECRET", "SECRET_KEY", "JWT_EXPIRE_MINUTES", "JWT_ISSUER",
    "JWT_AUDIENCE", "FRONTEND_URL", "CORS_ORIGINS", "EMAIL_BACKEND", "EMAIL_FROM", "SMTP_HOST", "SMTP_PORT",
    "SMTP_USER", "SMTP_PASSWORD", "MODEL_ARTIFACT_DIR", "MODEL_VERSION",
]

STRONG_SECRET = "t" * 40  # test value only
TEST_URI = "mongodb://test-user:test-password@127.0.0.1:1/?directConnection=true"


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
        }
        values.update(overrides)
        return Settings(_env_file=None, **values)

    return _make
