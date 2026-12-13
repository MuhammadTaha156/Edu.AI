import pytest
from pydantic import SecretStr

import app.core.config as config
from app.core.config import ConfigurationError, Settings, load_settings
from tests.conftest import STRONG_SECRET, TEST_URI


def test_missing_required_variables_are_named_and_values_never_shown(monkeypatch):
    monkeypatch.setattr(config, "ENV_FILES", ())
    monkeypatch.setitem(Settings.model_config, "env_file", ())
    monkeypatch.setenv("JWT_SECRET", "super-secret-value-123")
    with pytest.raises(ConfigurationError) as info:
        load_settings()
    message = str(info.value)
    assert "MONGODB_URI or MONGODB_URL" in message
    assert "DB_NAME or DATABASE_NAME" in message
    assert "super-secret-value-123" not in message


def test_invalid_values_do_not_leak_in_error(monkeypatch):
    monkeypatch.setitem(Settings.model_config, "env_file", ())
    monkeypatch.setenv("MONGODB_URI", "http://user:hunter2@example.com")
    monkeypatch.setenv("DB_NAME", "eduai")
    monkeypatch.setenv("JWT_SECRET", "x")
    with pytest.raises(ConfigurationError) as info:
        load_settings()
    message = str(info.value)
    assert "mongodb://" in message  # the rule is described
    assert "hunter2" not in message and "example.com" not in message


def test_legacy_variable_names_are_accepted(make_settings):
    s = Settings(
        _env_file=None,
        MONGODB_URL=TEST_URI,
        DATABASE_NAME="eduai_legacy",
        SECRET_KEY=STRONG_SECRET,
    )
    assert s.db_name == "eduai_legacy"
    assert s.mongodb_uri.get_secret_value() == TEST_URI
    assert s.jwt_secret_is_strong


def test_secrets_are_not_exposed_in_repr_or_summary(make_settings):
    s = make_settings()
    text = repr(s) + str(s.safe_summary())
    assert STRONG_SECRET not in text
    assert "test-password" not in text
    assert isinstance(s.mongodb_uri, SecretStr)
    summary = s.safe_summary()
    assert summary["mongodb_configured"] is True
    assert "127.0.0.1:1" not in str(summary)  # the Mongo host from the test URI
    assert "test-user" not in str(summary)


def test_weak_secret_is_tolerated_in_development_but_flagged(make_settings):
    s = make_settings(JWT_SECRET="short")
    assert s.jwt_secret_is_strong is False
    assert s.safe_summary()["jwt_secret_meets_minimum_length"] is False


def test_production_requires_strong_secret_real_email_and_no_demo(make_settings):
    with pytest.raises(ValueError) as info:
        make_settings(APP_ENV="production", JWT_SECRET="short", EMAIL_BACKEND="log", DEMO_MODE="true", BCRYPT_ROUNDS=4)
    text = str(info.value)
    assert "JWT_SECRET" in text and "EMAIL_BACKEND=log" in text and "DEMO_MODE" in text and "BCRYPT_ROUNDS" in text
    ok = make_settings(APP_ENV="production", EMAIL_BACKEND="smtp", BCRYPT_ROUNDS=12)
    assert ok.is_production


@pytest.mark.parametrize("bad", ["", "   ", "a.b", "a b", "a/b", "x" * 64, "a$b"])
def test_database_name_validation(make_settings, bad):
    with pytest.raises(ValueError):
        make_settings(DB_NAME=bad)


def test_mongodb_uri_scheme_is_checked(make_settings):
    with pytest.raises(ValueError):
        make_settings(MONGODB_URI="postgres://x")


def test_cors_origins_parse(make_settings):
    s = make_settings(CORS_ORIGINS=" http://a.test , http://b.test ,,")
    assert s.cors_origin_list == ["http://a.test", "http://b.test"]


def test_blank_optional_values_become_none(make_settings):
    s = make_settings(SMTP_HOST="", MODEL_VERSION="  ", SMTP_PASSWORD="")
    assert s.smtp_host is None and s.model_version is None and s.smtp_password is None


def test_defaults_match_the_plan(make_settings):
    s = make_settings()
    assert s.jwt_expire_minutes == 60
    assert s.email_backend == "log"
    assert s.app_env == "development"
    assert s.demo_mode is False
