"""Negative security tests for authentication (implementation_plan.md 6.5, 14.2)."""
import logging
from datetime import timedelta

import pytest
from bson import ObjectId

from app.core.security import create_access_token
from app.utils.emailer import LogEmailBackend
from tests.conftest import GOOD_PASSWORD
from tests.tokens import forge, tamper_payload, unsigned

ME = "/api/v1/auth/me"
USERS = "/api/v1/users"
EMAIL = "teacher@example.test"


def now_epoch(ctx) -> int:
    return int(ctx.clock().timestamp())


def mint(ctx, user, **kw) -> str:
    kw.setdefault("role", user["role"])
    return forge(ctx.settings, sub=str(user["_id"]), now=now_epoch(ctx), **kw)


# ----------------------------------------------------------------- forged and invalid tokens over HTTP
@pytest.mark.parametrize("name,build", [
    ("wrong secret", lambda c, u: forge(c.settings, sub=str(u["_id"]), secret="z" * 40, now=now_epoch(c))),
    ("alg none", lambda c, u: unsigned(c.settings, sub=str(u["_id"]))),
    ("HS512 with the right secret", lambda c, u: forge(c.settings, sub=str(u["_id"]), alg="HS512", now=now_epoch(c))),
    ("wrong issuer", lambda c, u: mint(c, u, iss="evil")),
    ("wrong audience", lambda c, u: mint(c, u, aud="evil")),
    ("expired", lambda c, u: forge(c.settings, sub=str(u["_id"]), now=now_epoch(c) - 7200)),
    ("issued far in the future", lambda c, u: forge(c.settings, sub=str(u["_id"]), now=now_epoch(c) + 3600)),
    ("missing jti", lambda c, u: mint(c, u, drop=("jti",))),
    ("missing exp", lambda c, u: mint(c, u, drop=("exp",))),
    ("tampered role claim", lambda c, u: tamper_payload(mint(c, u), role="admin")),
    ("subject is not an id", lambda c, u: forge(c.settings, sub="not-an-object-id", now=now_epoch(c))),
    ("subject is an unknown user", lambda c, u: forge(c.settings, sub=str(ObjectId()), now=now_epoch(c))),
])
def test_bad_tokens_are_rejected_everywhere(ctx, name, build):
    user = ctx.make_user(email=EMAIL, role="admin")
    token = build(ctx, user)
    for path in (ME, USERS):
        response = ctx.client.get(path, headers=ctx.bearer(token))
        assert response.status_code == 401, f"{name} was accepted on {path}"
        assert response.json()["error"]["code"] == "UNAUTHENTICATED"
    assert "jwt" not in response.text.lower() and "signature" not in response.text.lower()  # no detail to an attacker


def test_a_valid_token_for_a_deleted_user_stops_working(ctx):
    user = ctx.make_user(email=EMAIL)
    token = ctx.token_for(EMAIL)
    del ctx.repos.users.docs[user["_id"]]
    assert ctx.client.get(ME, headers=ctx.bearer(token)).status_code == 401


# ----------------------------------------------------------------- the role comes from the database
def test_a_token_claiming_admin_does_not_make_a_teacher_an_admin(ctx):
    teacher = ctx.make_user(email=EMAIL, role="teacher")
    token = mint(ctx, teacher, role="admin")  # correctly signed, but the claim is wrong
    assert ctx.client.get(USERS, headers=ctx.bearer(token)).status_code == 403
    assert ctx.client.get(ME, headers=ctx.bearer(token)).json()["role"] == "teacher"


def test_losing_a_role_in_the_database_takes_effect_on_the_next_request(ctx):
    admin = ctx.make_user(email=EMAIL, role="admin")
    token = ctx.token_for(EMAIL)
    assert ctx.client.get(USERS, headers=ctx.bearer(token)).status_code == 200
    ctx.user_doc(admin["_id"])["role"] = "teacher"  # changed directly, tokens_valid_after untouched
    assert ctx.client.get(USERS, headers=ctx.bearer(token)).status_code == 403


def test_an_account_deactivated_in_the_database_is_refused_immediately(ctx):
    user = ctx.make_user(email=EMAIL)
    token = ctx.token_for(EMAIL)
    ctx.user_doc(user["_id"])["account_status"] = "inactive"
    assert ctx.client.get(ME, headers=ctx.bearer(token)).status_code == 401


def test_a_pending_account_cannot_use_a_token(ctx):
    user = ctx.make_user(email=EMAIL, role="student", status="pending_verification")
    assert ctx.client.get(ME, headers=ctx.bearer(mint(ctx, user))).status_code == 401


# ----------------------------------------------------------------- tokens_valid_after
def test_tokens_issued_before_tokens_valid_after_are_rejected_and_later_ones_accepted(ctx):
    user = ctx.make_user(email=EMAIL)
    token = ctx.token_for(EMAIL)
    iat = now_epoch(ctx)
    from datetime import datetime, timezone

    ctx.user_doc(user["_id"])["tokens_valid_after"] = datetime.fromtimestamp(iat + 1, tz=timezone.utc)
    assert ctx.client.get(ME, headers=ctx.bearer(token)).status_code == 401  # issued at iat, before iat+1
    ctx.user_doc(user["_id"])["tokens_valid_after"] = datetime.fromtimestamp(iat, tz=timezone.utc)
    assert ctx.client.get(ME, headers=ctx.bearer(token)).status_code == 200  # issued exactly at the boundary: accepted


def test_a_token_issued_after_an_invalidation_in_the_same_second_is_valid_and_an_older_one_is_not(ctx):
    user = ctx.make_user(email=EMAIL)
    old = ctx.token_for(EMAIL)
    from app.services.auth_service import valid_after_for

    ctx.user_doc(user["_id"])["tokens_valid_after"] = valid_after_for(ctx.clock())
    new = ctx.token_for(EMAIL)  # same frozen second as the invalidation
    assert ctx.client.get(ME, headers=ctx.bearer(old)).status_code == 401
    assert ctx.client.get(ME, headers=ctx.bearer(new)).status_code == 200


# ----------------------------------------------------------------- fail closed
def test_if_the_revocation_lookup_fails_every_protected_request_is_refused_with_503(ctx):
    ctx.make_user(email=EMAIL, role="admin")
    token = ctx.token_for(EMAIL)
    ctx.repos.revoked_tokens.fail = True
    for path in (ME, USERS):
        response = ctx.client.get(path, headers=ctx.bearer(token))
        assert response.status_code == 503 and response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
        assert "database" not in response.text.lower() and "traceback" not in response.text.lower()
    ctx.repos.revoked_tokens.fail = False
    assert ctx.client.get(ME, headers=ctx.bearer(token)).status_code == 200


def test_if_the_user_lookup_fails_the_request_is_refused_not_allowed(ctx, monkeypatch):
    ctx.make_user(email=EMAIL)
    token = ctx.token_for(EMAIL)

    async def broken(self, user_id):
        raise RuntimeError("database unavailable")

    monkeypatch.setattr(type(ctx.repos.users), "get", broken)
    assert ctx.client.get(ME, headers=ctx.bearer(token)).status_code == 503


def test_logout_reports_503_if_the_revocation_cannot_be_stored(ctx):
    ctx.make_user(email=EMAIL)
    token = ctx.token_for(EMAIL)
    ctx.repos.revoked_tokens.fail = True
    response = ctx.client.post("/api/v1/auth/logout", headers=ctx.bearer(token))
    assert response.status_code == 503  # never a silent 204 for a logout that did not happen


def test_a_driver_level_database_error_becomes_503_not_a_stack_trace(ctx, monkeypatch):
    from pymongo.errors import ServerSelectionTimeoutError

    ctx.make_user(email=EMAIL)

    async def down(self, email):
        raise ServerSelectionTimeoutError("cluster0-shard-00-00.mongodb.net:27017: timed out")

    monkeypatch.setattr(type(ctx.repos.users), "get_by_email", down)
    response = ctx.login(EMAIL)
    assert response.status_code == 503 and "mongodb.net" not in response.text


# ----------------------------------------------------------------- secrets never leak
def test_passwords_tokens_and_secrets_never_appear_in_logs(ctx, caplog):
    caplog.set_level(logging.DEBUG)
    ctx.add_student("STU-2025-0101", "student@example.test")
    ctx.make_user(email=EMAIL, role="teacher")
    assert ctx.client.post("/api/v1/auth/register", json={"student_code": "STU-2025-0101", "email": "student@example.test",
                                                           "password": "L0gTestPass1"}).status_code == 201
    ctx.login("student@example.test", "L0gTestPass1")
    jwt_token = ctx.token_for(EMAIL)
    ctx.login(EMAIL, "Wr0ngPassword9")
    ctx.client.post("/api/v1/auth/forgot-password", json={"email": EMAIL})
    reset_token = ctx.email.last_token()
    ctx.client.post("/api/v1/auth/reset-password", json={"token": reset_token, "new_password": "L0gTestNew2"})
    ctx.client.post("/api/v1/auth/logout", headers=ctx.bearer(jwt_token))
    ctx.client.get(ME, headers=ctx.bearer("garbage.token.value"))
    text = caplog.text
    for secret in (GOOD_PASSWORD, "L0gTestPass1", "Wr0ngPassword9", "L0gTestNew2", reset_token, jwt_token,
                   ctx.settings.jwt_secret.get_secret_value(), "test-password"):
        assert secret not in text, "a secret appeared in the logs"


def test_the_development_log_email_backend_does_write_links_but_never_passwords_or_jwts(ctx, caplog, make_settings):
    """The log backend exists to show developers the link. That is why settings forbid it in production."""
    from app.main import create_app
    from fastapi.testclient import TestClient
    from tests.fakes import FakeClock, build_memory_repositories

    settings = make_settings()
    repos = build_memory_repositories()
    repos.students.add(student_code="STU-2025-0101", email="student@example.test")
    app = create_app(settings, repos=repos, email=LogEmailBackend("no-reply@eduai.local"), clock=FakeClock())
    caplog.set_level(logging.INFO)
    with TestClient(app) as client:
        assert client.post("/api/v1/auth/register", json={"student_code": "STU-2025-0101", "email": "student@example.test",
                                                          "password": "L0gTestPass1"}).status_code == 201
        assert "/verify-email" not in caplog.text and "nothing is sent" not in caplog.text  # registration sends no email
        client.post("/api/v1/auth/forgot-password", json={"email": "student@example.test"})
    assert "/reset-password?token=" in caplog.text and "nothing is sent" in caplog.text
    assert "L0gTestPass1" not in caplog.text


def test_responses_never_contain_the_jwt_secret_or_hashes(ctx):
    user = ctx.make_user(email=EMAIL, role="admin")
    ctx.user_doc(user["_id"])["password_reset"] = {"token_hash": "a" * 64}
    token = ctx.token_for(EMAIL)
    bodies = [ctx.login(EMAIL).text, ctx.client.get(ME, headers=ctx.bearer(token)).text,
              ctx.client.get(USERS, headers=ctx.bearer(token)).text, ctx.client.get(f"{USERS}/{user['_id']}", headers=ctx.bearer(token)).text]
    for body in bodies:
        for forbidden in (ctx.settings.jwt_secret.get_secret_value(), "password_hash", "$2b$", "token_hash", "a" * 64):
            assert forbidden not in body


def test_every_response_is_marked_uncacheable_and_has_security_headers(ctx):
    ctx.make_user(email=EMAIL)
    response = ctx.login(EMAIL)
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-type-options"] == "nosniff" and response.headers["x-frame-options"] == "DENY"


def test_the_authorization_header_is_allowed_by_cors_only_for_configured_origins(ctx):
    ok = ctx.client.options("/api/v1/auth/login", headers={
        "Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "authorization,content-type"})
    assert ok.status_code == 200 and "authorization" in ok.headers["access-control-allow-headers"].lower()
    bad = ctx.client.options("/api/v1/auth/login", headers={"Origin": "http://evil.test", "Access-Control-Request-Method": "POST"})
    assert "access-control-allow-origin" not in bad.headers


def test_credentials_in_the_query_string_are_not_accepted_as_authentication(ctx):
    ctx.make_user(email=EMAIL)
    token = ctx.token_for(EMAIL)
    assert ctx.client.get(ME, params={"access_token": token, "token": token}).status_code == 401


def test_a_session_ends_when_the_clock_passes_expiry_even_if_never_logged_out(ctx):
    ctx.make_user(email=EMAIL)
    token = ctx.token_for(EMAIL)
    ctx.clock.advance(hours=2)
    assert ctx.client.get(ME, headers=ctx.bearer(token)).status_code == 401
