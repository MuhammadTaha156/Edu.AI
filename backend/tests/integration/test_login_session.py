"""Login, lockout, /me, logout and token revocation."""
from datetime import timedelta

import pytest

from tests.conftest import GOOD_PASSWORD
from tests.tokens import forge

LOGIN, ME, LOGOUT = "/api/v1/auth/login", "/api/v1/auth/me", "/api/v1/auth/logout"
EMAIL = "teacher@example.test"
GENERIC = "Invalid email or password, or too many attempts. Try again later."


# ----------------------------------------------------------------- login
def test_successful_login_returns_a_bearer_token_and_the_user_without_secrets(ctx):
    ctx.make_user(email=EMAIL, role="teacher", full_name="Meera Nair")
    response = ctx.login(EMAIL)
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer" and body["expires_in"] == 3600
    assert body["user"]["email"] == EMAIL and body["user"]["role"] == "teacher" and body["user"]["full_name"] == "Meera Nair"
    text = response.text
    for forbidden in ("password_hash", "$2b$", "token_hash", "email_verification", "password_reset", GOOD_PASSWORD):
        assert forbidden not in text
    assert response.headers["cache-control"] == "no-store"


def test_login_is_case_insensitive_for_the_email(ctx):
    ctx.make_user(email=EMAIL)
    assert ctx.login("  Teacher@EXAMPLE.test ").status_code == 200


def test_wrong_password_and_unknown_email_are_indistinguishable(ctx):
    ctx.make_user(email=EMAIL)
    wrong = ctx.login(EMAIL, "Wr0ngPassword")
    unknown = ctx.login("nobody@example.test", "Wr0ngPassword")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()
    assert wrong.json()["error"]["message"] == GENERIC and wrong.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_five_failures_lock_the_account_for_fifteen_minutes(ctx):
    ctx.make_user(email=EMAIL)
    for _ in range(5):
        assert ctx.login(EMAIL, "Wr0ngPassword").status_code == 401
    locked = ctx.login(EMAIL)  # the CORRECT password is refused while locked, with the same generic answer
    assert locked.status_code == 401 and locked.json()["error"]["message"] == GENERIC
    ctx.clock.advance(minutes=14)
    assert ctx.login(EMAIL).status_code == 401
    ctx.clock.advance(minutes=2)
    assert ctx.login(EMAIL).status_code == 200


def test_a_successful_login_resets_the_failure_counter(ctx):
    user = ctx.make_user(email=EMAIL)
    for _ in range(4):
        ctx.login(EMAIL, "Wr0ngPassword")
    assert ctx.login(EMAIL).status_code == 200
    assert ctx.user_doc(user["_id"])["failed_login_count"] == 0
    for _ in range(4):
        ctx.login(EMAIL, "Wr0ngPassword")
    assert ctx.login(EMAIL).status_code == 200  # 4 + 4 failures with a success between never locks


def test_failures_are_per_account(ctx):
    ctx.make_user(email=EMAIL)
    ctx.make_user(email="other@example.test")
    for _ in range(5):
        ctx.login(EMAIL, "Wr0ngPassword")
    assert ctx.login("other@example.test").status_code == 200


def test_inactive_account_cannot_sign_in_but_only_a_correct_password_learns_why(ctx):
    ctx.make_user(email=EMAIL, status="inactive")
    assert ctx.login(EMAIL, "Wr0ngPassword").status_code == 401
    right = ctx.login(EMAIL)
    assert right.status_code == 403 and right.json()["error"]["code"] == "ACCOUNT_INACTIVE"


def test_an_expired_temporary_password_is_refused(ctx):
    ctx.make_user(email=EMAIL, must_change=True, temporary_password_expires_at=ctx.clock() + timedelta(days=7))
    assert ctx.login(EMAIL).status_code == 200
    ctx.clock.advance(days=8)
    response = ctx.login(EMAIL)
    assert response.status_code == 403 and response.json()["error"]["code"] == "TEMPORARY_PASSWORD_EXPIRED"


def test_login_rate_limit_per_ip(ctx):
    statuses = [ctx.login("nobody@example.test", "Wr0ngPassword").status_code for _ in range(32)]
    assert statuses.count(429) == 2 and statuses[0] == 401


def test_a_very_long_password_is_a_normal_failure_not_a_server_error(ctx):
    ctx.make_user(email=EMAIL)
    assert ctx.login(EMAIL, "x" * 250).status_code == 401


@pytest.mark.parametrize("payload", [
    {"email": {"$ne": ""}, "password": GOOD_PASSWORD},
    {"email": EMAIL, "password": {"$ne": ""}},
    {"email": ["a@b.co"], "password": GOOD_PASSWORD},
    {"email": EMAIL},
    {"password": GOOD_PASSWORD},
    {"email": EMAIL, "password": GOOD_PASSWORD, "role": "admin"},
])
def test_malformed_or_injection_style_bodies_are_rejected_with_422(ctx, payload):
    ctx.make_user(email=EMAIL)
    response = ctx.client.post(LOGIN, json=payload)
    assert response.status_code == 422


def test_failed_logins_are_audited_without_secrets(ctx):
    ctx.make_user(email=EMAIL)
    ctx.login(EMAIL, "Wr0ngPassword")
    entries = ctx.repos.audit.entries
    assert any(e["action"] == "login.failed" for e in entries)
    dump = str(entries)
    assert "Wr0ngPassword" not in dump and GOOD_PASSWORD not in dump


# ----------------------------------------------------------------- /auth/me
def test_me_returns_the_current_user(ctx):
    ctx.make_user(email=EMAIL, role="admin")
    response = ctx.client.get(ME, headers=ctx.bearer(ctx.token_for(EMAIL)))
    assert response.status_code == 200 and response.json()["role"] == "admin"
    assert "password_hash" not in response.text


@pytest.mark.parametrize("headers", [
    {},
    {"Authorization": "Bearer"},
    {"Authorization": "Bearer "},
    {"Authorization": "Bearer not.a.token"},
    {"Authorization": "Basic dXNlcjpwYXNz"},
    {"Authorization": "Token abc"},
])
def test_missing_or_malformed_credentials_get_401_with_a_challenge(ctx, headers):
    response = ctx.client.get(ME, headers=headers)
    assert response.status_code == 401
    assert response.headers.get("www-authenticate") == "Bearer"
    assert response.json()["error"]["code"] == "UNAUTHENTICATED"


# ----------------------------------------------------------------- logout and revocation
def test_logout_revokes_the_token_immediately(ctx):
    ctx.make_user(email=EMAIL)
    token = ctx.token_for(EMAIL)
    assert ctx.client.get(ME, headers=ctx.bearer(token)).status_code == 200
    assert ctx.client.post(LOGOUT, headers=ctx.bearer(token)).status_code == 204
    assert ctx.client.get(ME, headers=ctx.bearer(token)).status_code == 401


def test_logging_out_twice_returns_204_both_times(ctx):
    ctx.make_user(email=EMAIL)
    token = ctx.token_for(EMAIL)
    assert ctx.client.post(LOGOUT, headers=ctx.bearer(token)).status_code == 204
    assert ctx.client.post(LOGOUT, headers=ctx.bearer(token)).status_code == 204
    assert len(ctx.repos.revoked_tokens.docs) == 1  # upsert, not a duplicate


def test_logout_revokes_only_the_presented_token(ctx):
    ctx.make_user(email=EMAIL)
    first, second = ctx.token_for(EMAIL), ctx.token_for(EMAIL)
    ctx.client.post(LOGOUT, headers=ctx.bearer(first))
    assert ctx.client.get(ME, headers=ctx.bearer(first)).status_code == 401
    assert ctx.client.get(ME, headers=ctx.bearer(second)).status_code == 200  # other sessions are untouched


def test_one_user_cannot_revoke_another_users_token(ctx):
    ctx.make_user(email=EMAIL)
    ctx.make_user(email="b@example.test")
    a, b = ctx.token_for(EMAIL), ctx.token_for("b@example.test")
    ctx.client.post(LOGOUT, headers=ctx.bearer(a))
    assert ctx.client.get(ME, headers=ctx.bearer(b)).status_code == 200
    assert list(ctx.repos.revoked_tokens.docs.values())[0]["user_id"] != str(ctx.user_doc(
        next(u["_id"] for u in ctx.repos.users.docs.values() if u["email"] == "b@example.test")
    )["_id"])


def test_logout_ignores_any_body_so_a_jti_cannot_be_supplied(ctx):
    ctx.make_user(email=EMAIL)
    victim = ctx.token_for(EMAIL)
    attacker = ctx.token_for(EMAIL)
    ctx.client.post(LOGOUT, headers=ctx.bearer(attacker), json={"jti": "anything", "user_id": "anyone"})
    assert ctx.client.get(ME, headers=ctx.bearer(victim)).status_code == 200


def test_the_revocation_record_outlives_the_token_so_it_can_be_removed_safely_by_ttl(ctx):
    ctx.make_user(email=EMAIL)
    token = ctx.token_for(EMAIL)
    ctx.client.post(LOGOUT, headers=ctx.bearer(token))
    record = next(iter(ctx.repos.revoked_tokens.docs.values()))
    assert record["expires_at"] > ctx.clock() + timedelta(minutes=60)


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer garbage"}])
def test_logout_without_a_valid_token_is_401(ctx, headers):
    assert ctx.client.post(LOGOUT, headers=headers).status_code == 401


def test_logout_with_an_expired_token_is_401(ctx):
    user = ctx.make_user(email=EMAIL)
    token = forge(ctx.settings, sub=str(user["_id"]), now=int(ctx.clock().timestamp()) - 7200)
    assert ctx.client.post(LOGOUT, headers=ctx.bearer(token)).status_code == 401


def test_token_expires_after_one_hour(ctx):
    ctx.make_user(email=EMAIL)
    token = ctx.token_for(EMAIL)
    ctx.clock.advance(minutes=59)
    assert ctx.client.get(ME, headers=ctx.bearer(token)).status_code == 200
    ctx.clock.advance(minutes=3)
    assert ctx.client.get(ME, headers=ctx.bearer(token)).status_code == 401
