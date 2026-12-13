"""Forgot / reset password, change password, forced change at first sign-in, profile, and session invalidation."""
import pytest

from tests.conftest import GOOD_PASSWORD

AUTH = "/api/v1/auth"
EMAIL = "teacher@example.test"
NEW = "Br4ndNewPass"


def forgot(ctx, email=EMAIL):
    return ctx.client.post(f"{AUTH}/forgot-password", json={"email": email})


def reset(ctx, token, password=NEW):
    return ctx.client.post(f"{AUTH}/reset-password", json={"token": token, "new_password": password})


def change(ctx, token, current=GOOD_PASSWORD, new=NEW):
    return ctx.client.post(f"{AUTH}/change-password", headers=ctx.bearer(token), json={"current_password": current, "new_password": new})


def me(ctx, token):
    return ctx.client.get(f"{AUTH}/me", headers=ctx.bearer(token))


# ----------------------------------------------------------------- forgot password
def test_forgot_password_gives_the_same_answer_for_known_and_unknown_addresses(ctx):
    ctx.make_user(email=EMAIL)
    known, unknown = forgot(ctx), forgot(ctx, "nobody@example.test")
    assert known.status_code == unknown.status_code == 202
    assert known.json() == unknown.json()
    assert "will be sent" in known.json()["message"] and known.json()["email_delivery"] == "log_only"


def test_an_email_is_prepared_only_for_active_accounts(ctx):
    ctx.make_user(email=EMAIL)
    ctx.make_user(email="inactive@example.test", status="inactive")
    ctx.make_user(email="pending@example.test", role="student", status="pending_verification")
    for address in (EMAIL, "inactive@example.test", "pending@example.test", "nobody@example.test"):
        forgot(ctx, address)
    assert [m.to for m in ctx.email.sent] == [EMAIL]
    assert "/reset-password?token=" in ctx.email.sent[0].body_text


def test_the_reset_token_is_stored_hashed_and_never_returned(ctx):
    user = ctx.make_user(email=EMAIL)
    response = forgot(ctx)
    token = ctx.email.last_token()
    assert token not in response.text
    stored = ctx.user_doc(user["_id"])["password_reset"]
    assert stored["token_hash"] != token and token not in str(stored)


def test_forgot_password_is_rate_limited_per_email(ctx):
    ctx.make_user(email=EMAIL)
    statuses = [forgot(ctx).status_code for _ in range(4)]
    assert statuses == [202, 202, 202, 429]
    assert forgot(ctx, "another@example.test").status_code == 202  # other emails are not affected


# ----------------------------------------------------------------- reset password
def test_reset_changes_the_password_and_signs_out_every_old_session(ctx):
    user = ctx.make_user(email=EMAIL)
    old_session = ctx.token_for(EMAIL)
    forgot(ctx)
    assert reset(ctx, ctx.email.last_token()).status_code == 204
    assert ctx.login(EMAIL, GOOD_PASSWORD).status_code == 401
    assert me(ctx, old_session).status_code == 401  # tokens_valid_after invalidated it
    fresh = ctx.login(EMAIL, NEW)
    assert fresh.status_code == 200
    assert me(ctx, fresh.json()["access_token"]).status_code == 200  # a login right after the reset works (same second)
    assert "password_reset" not in ctx.user_doc(user["_id"])


def test_the_reset_link_works_once(ctx):
    ctx.make_user(email=EMAIL)
    forgot(ctx)
    token = ctx.email.last_token()
    assert reset(ctx, token).status_code == 204
    again = reset(ctx, token, "An0therNewPass")
    assert again.status_code == 400 and again.json()["error"]["code"] == "INVALID_TOKEN"
    assert ctx.login(EMAIL, NEW).status_code == 200


def test_the_reset_link_expires_after_thirty_minutes(ctx):
    ctx.make_user(email=EMAIL)
    forgot(ctx)
    token = ctx.email.last_token()
    ctx.clock.advance(minutes=31)
    assert reset(ctx, token).status_code == 400
    assert ctx.login(EMAIL, GOOD_PASSWORD).status_code == 200  # nothing changed


def test_a_new_request_replaces_the_previous_link(ctx):
    ctx.make_user(email=EMAIL)
    forgot(ctx)
    first = ctx.email.last_token()
    forgot(ctx)
    second = ctx.email.last_token()
    assert reset(ctx, first).status_code == 400
    assert reset(ctx, second).status_code == 204


def test_reset_enforces_the_password_policy_without_echoing_it(ctx):
    ctx.make_user(email=EMAIL)
    forgot(ctx)
    response = reset(ctx, ctx.email.last_token(), "weakpass")  # no digit
    assert response.status_code == 422
    assert "weakpass" not in response.text
    assert response.json()["error"]["details"][0]["field"] == "new_password"
    assert ctx.login(EMAIL, GOOD_PASSWORD).status_code == 200


def test_reset_clears_a_lockout(ctx):
    ctx.make_user(email=EMAIL)
    for _ in range(5):
        ctx.login(EMAIL, "Wr0ngPassword")
    assert ctx.login(EMAIL).status_code == 401
    forgot(ctx)
    assert reset(ctx, ctx.email.last_token()).status_code == 204
    assert ctx.login(EMAIL, NEW).status_code == 200


def test_a_reset_token_for_a_deactivated_account_is_refused(ctx):
    user = ctx.make_user(email=EMAIL)
    forgot(ctx)
    token = ctx.email.last_token()
    ctx.user_doc(user["_id"])["account_status"] = "inactive"
    assert reset(ctx, token).status_code == 400


def test_reset_with_garbage_or_missing_fields(ctx):
    assert reset(ctx, "x" * 43).status_code == 400
    assert ctx.client.post(f"{AUTH}/reset-password", json={"token": "short", "new_password": NEW}).status_code == 422
    assert ctx.client.post(f"{AUTH}/reset-password", json={"token": "x" * 43}).status_code == 422


# ----------------------------------------------------------------- change password
def test_change_password_returns_a_new_token_and_kills_the_old_one(ctx):
    ctx.make_user(email=EMAIL)
    old = ctx.token_for(EMAIL)
    response = change(ctx, old)
    assert response.status_code == 200
    new_token = response.json()["access_token"]
    assert me(ctx, old).status_code == 401  # session invalidation on password change
    assert me(ctx, new_token).status_code == 200  # the current session continues, even within the same second
    assert ctx.login(EMAIL, GOOD_PASSWORD).status_code == 401 and ctx.login(EMAIL, NEW).status_code == 200


def test_other_sessions_are_signed_out_when_the_password_changes(ctx):
    ctx.make_user(email=EMAIL)
    laptop, phone = ctx.token_for(EMAIL), ctx.token_for(EMAIL)
    change(ctx, laptop)
    assert me(ctx, phone).status_code == 401


def test_wrong_current_password_is_refused_and_counts_toward_the_lock(ctx):
    ctx.make_user(email=EMAIL)
    token = ctx.token_for(EMAIL)
    for _ in range(5):
        response = change(ctx, token, current="Wr0ngPassword")
        assert response.status_code == 400 and response.json()["error"]["code"] == "WRONG_PASSWORD"
    assert ctx.login(EMAIL).status_code == 401  # locked out of sign-in after five failures


def test_the_new_password_must_differ_and_meet_the_policy(ctx):
    ctx.make_user(email=EMAIL)
    token = ctx.token_for(EMAIL)
    assert change(ctx, token, new=GOOD_PASSWORD).json()["error"]["code"] == "PASSWORD_UNCHANGED"
    assert change(ctx, token, new="weak").status_code == 422
    assert me(ctx, token).status_code == 200  # nothing changed


def test_change_password_requires_authentication(ctx):
    response = ctx.client.post(f"{AUTH}/change-password", json={"current_password": GOOD_PASSWORD, "new_password": NEW})
    assert response.status_code == 401


# ----------------------------------------------------------------- forced change at first sign-in
def test_a_temporary_password_forces_a_change_before_anything_else(ctx):
    ctx.make_user(email="admin@example.test", role="admin", must_change=True)
    token = ctx.token_for("admin@example.test")
    assert ctx.client.get("/api/v1/users", headers=ctx.bearer(token)).json()["error"]["code"] == "PASSWORD_CHANGE_REQUIRED"
    assert ctx.client.get("/api/v1/users", headers=ctx.bearer(token)).status_code == 403
    assert me(ctx, token).json()["must_change_password"] is True  # /me and change-password stay available
    new_token = change(ctx, token).json()["access_token"]
    assert ctx.client.get("/api/v1/users", headers=ctx.bearer(new_token)).status_code == 200
    assert me(ctx, new_token).json()["must_change_password"] is False


# ----------------------------------------------------------------- profile
def test_profile_can_be_updated_but_not_the_role_or_email(ctx):
    ctx.make_user(email=EMAIL, role="teacher")
    token = ctx.token_for(EMAIL)
    ok = ctx.client.patch(f"{AUTH}/me", headers=ctx.bearer(token), json={"full_name": "  Meera Nair ", "phone": "+91 98765 43210"})
    assert ok.status_code == 200 and ok.json()["full_name"] == "Meera Nair" and ok.json()["phone"] == "+91 98765 43210"
    for forbidden in ({"role": "admin"}, {"email": "x@y.co"}, {"account_status": "active"}, {"password_hash": "x"}, {"must_change_password": False}):
        assert ctx.client.patch(f"{AUTH}/me", headers=ctx.bearer(token), json=forbidden).status_code == 422
    assert me(ctx, token).json()["role"] == "teacher"


@pytest.mark.parametrize("payload", [{"full_name": "A"}, {"full_name": "x" * 101}, {"phone": "call me"}, {"phone": "1" * 40}])
def test_profile_validation(ctx, payload):
    ctx.make_user(email=EMAIL)
    token = ctx.token_for(EMAIL)
    assert ctx.client.patch(f"{AUTH}/me", headers=ctx.bearer(token), json=payload).status_code == 422
