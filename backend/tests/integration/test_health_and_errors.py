import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.db.client import Database
from app.main import create_app


@pytest.fixture
def client_factory(make_settings):
    def _make(**overrides):
        app = create_app(make_settings(**overrides))
        return app, TestClient(app, raise_server_exceptions=False)

    return _make


def test_health_ok_when_database_pings(monkeypatch, client_factory):
    async def fake_ping(self):
        return {"status": "ok"}

    monkeypatch.setattr(Database, "ping", fake_ping)
    app, client = client_factory()
    with client:
        r = client.get("/health")
    body = r.json()
    assert r.status_code == 200
    assert body["status"] == "ok"
    assert body["database"] == {"status": "ok"}
    assert body["model"]["status"] == "pending"
    assert body["environment"] == "development"


def test_health_degraded_when_database_unreachable_without_leaking_details(client_factory):
    # The test URI points to 127.0.0.1:1, which nothing listens on. No external network is used.
    app, client = client_factory()
    with client:
        r = client.get("/health")
    body = r.json()
    assert r.status_code == 200
    assert body["status"] == "degraded"
    assert body["database"]["status"] == "unreachable"
    text = r.text
    assert "test-password" not in text and "127.0.0.1" not in text and "mongodb://" not in text


def test_health_reports_secrets_nowhere(monkeypatch, client_factory):
    async def fake_ping(self):
        return {"status": "ok"}

    monkeypatch.setattr(Database, "ping", fake_ping)
    app, client = client_factory()
    with client:
        text = client.get("/health").text
    assert "t" * 40 not in text and "test-user" not in text


def test_security_headers_and_cors(monkeypatch, client_factory):
    async def fake_ping(self):
        return {"status": "ok"}

    monkeypatch.setattr(Database, "ping", fake_ping)
    app, client = client_factory(CORS_ORIGINS="http://allowed.test")
    with client:
        r = client.get("/health", headers={"Origin": "http://allowed.test"})
        assert r.headers["x-content-type-options"] == "nosniff"
        assert r.headers["referrer-policy"] == "no-referrer"
        assert r.headers["x-frame-options"] == "DENY"
        assert r.headers["access-control-allow-origin"] == "http://allowed.test"
        blocked = client.get("/health", headers={"Origin": "http://evil.test"})
        assert "access-control-allow-origin" not in blocked.headers


def test_unknown_route_uses_error_envelope(client_factory):
    app, client = client_factory()
    with client:
        r = client.get("/nope")
    assert r.status_code == 404
    assert r.json() == {"error": {"code": "NOT_FOUND", "message": "Not Found", "details": []}}


def test_validation_errors_do_not_echo_submitted_values(client_factory):
    class Login(BaseModel):
        email: str
        password: str

    app, client = client_factory()

    @app.post("/_probe")
    async def probe(body: Login):
        return {"ok": True}

    with client:
        r = client.post("/_probe", json={"email": "a@b.test", "password": 12345})
    assert r.status_code == 422
    body = r.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["details"][0]["field"] == "password"
    assert "12345" not in r.text


def test_unhandled_exception_returns_generic_500(client_factory):
    app, client = client_factory()

    @app.get("/_boom")
    async def boom():
        raise RuntimeError("secret internal detail")

    with client:
        r = client.get("/_boom")
    assert r.status_code == 500
    assert r.json()["error"]["code"] == "INTERNAL_ERROR"
    assert "secret internal detail" not in r.text


def test_docs_disabled_in_production(make_settings):
    app = create_app(make_settings(APP_ENV="production", EMAIL_BACKEND="smtp", BCRYPT_ROUNDS=12))
    assert app.docs_url is None and app.openapi_url is None
