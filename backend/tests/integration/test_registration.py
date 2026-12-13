"""Student registration and email verification (decision D-01)."""
from datetime import timedelta

import pytest

from tests.conftest import GOOD_PASSWORD

REGISTER = "/api/v1/auth/register"
VERIFY = "/api/v1/auth/verify-email"
CODE, EMAIL = "STU-2025-0101", "student@example.test"


def register(ctx, code=CODE, email=EMAIL, password=GOOD_PASSWORD, **extra):
    return ctx.client.post(REGISTER, json={"student_code": code, "email": email, "password": password, **extra})


def only_user(ctx):
    users = list(ctx.repos.users.docs.values())
    assert len(users) == 1
    return users[0]


# ----------------------------------------------------------------- registration
def test_matching_student_gets_a_pending_account_and_a_verification_email(ctx):
    student = ctx.add_student(CODE, EMAIL, full_name="Aarav Sharma")
    response = register(ctx)
    assert response.status_code == 202
    body = response.json()
    assert body["email_delivery"] == "log_only"  # honest: nothing was really delivered
    assert "verification link will be sent" in body["message"]
    user = only_user(ctx)
    assert user["role"] == "student" and user["account_status"] == "pending_verification"
    assert user["full_name"] == "Aarav Sharma"  # the name comes from the student record
    assert user["email_verification"]["student_id"] == student["_id"]
    assert len(ctx.email.sent) == 1 and ctx.email.sent[0].to == EMAIL
    assert "/verify-email?token=" in ctx.email.sent[0].body_text


def test_the_stored_token_is_a_hash_and_the_password_is_never_stored_in_clear(ctx):
    ctx.add_student(CODE, EMAIL)
    register(ctx)
    token = ctx.email.last_token()
    user = only_user(ctx)
    assert user["email_verification"]["token_hash"] != token and token not in str(user)
    assert GOOD_PASSWORD not in str(user) and user["password_hash"].startswith("$2")


@pytest.mark.parametrize(
    "case",
    ["wrong_code", "wrong_email", "inactive_student", "already_linked", "no_student_at_all"],
)
def test_every_failure_returns_exactly_the_same_response_and_sends_nothing(ctx, case):
    from bson import ObjectId

    ctx.add_student(CODE, EMAIL)
    ctx.add_student("STU-2025-0999", "inactive@example.test", status="inactive")
    ctx.add_student("STU-2025-0888", "linked@example.test", user_id=ObjectId())
    reference = register(ctx, code="STU-2025-7777", email="nobody@example.test")  # no match at all
    ctx.repos.users.docs.clear()
    ctx.email.sent.clear()
    ctx.app.state.limiters["register_code"].reset()

    attempts = {
        "wrong_code": dict(code="STU-2025-0102", email=EMAIL),
        "wrong_email": dict(code=CODE, email="other@example.test"),
        "inactive_student": dict(code="STU-2025-0999", email="inactive@example.test"),
        "already_linked": dict(code="STU-2025-0888", email="linked@example.test"),
        "no_student_at_all": dict(code="STU-2025-7777", email="nobody@example.test"),
    }
    response = register(ctx, **attempts[case])
    assert (response.status_code, response.json()) == (reference.status_code, reference.json())
    assert not ctx.repos.users.docs and not ctx.email.sent


def test_a_match_looks_the_same_as_a_miss_to_the_client(ctx):
    ctx.add_student(CODE, EMAIL)
    hit = register(ctx)
    miss = register(ctx, code="STU-2025-7777", email="nobody@example.test")
    assert (hit.status_code, hit.json()) == (miss.status_code, miss.json())


def test_email_and_student_code_are_normalised(ctx):
    ctx.add_student(CODE, EMAIL)
    response = register(ctx, code="  stu-2025-0101 ", email="  Student@Example.TEST ")
    assert response.status_code == 202 and len(ctx.email.sent) == 1


@pytest.mark.parametrize("extra", [{"role": "admin"}, {"role": "student"}, {"account_status": "active"}, {"full_name": "X Y"}])
def test_register_rejects_role_and_any_other_extra_field(ctx, extra):
    ctx.add_student(CODE, EMAIL)
    response = register(ctx, **extra)
    assert response.status_code == 422 and response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert not ctx.repos.users.docs


@pytest.mark.parametrize("password", ["short1", "nonumbersatall", "12345678", "a1" + "x" * 80])
def test_weak_passwords_are_refused_without_echoing_them(ctx, password):
    ctx.add_student(CODE, EMAIL)
    response = register(ctx, password=password)
    assert response.status_code == 422
    assert password not in response.text and not ctx.repos.users.docs


def test_a_repeat_registration_while_pending_resends_a_fresh_link_and_voids_the_old_one(ctx):
    ctx.add_student(CODE, EMAIL)
    register(ctx)
    first = ctx.email.last_token()
    register(ctx, password="An0therPassword")
    second = ctx.email.last_token()
    assert first != second and len(ctx.repos.users.docs) == 1 and len(ctx.email.sent) == 2
    bad = ctx.client.post(VERIFY, json={"token": first, "password": GOOD_PASSWORD})
    assert bad.status_code == 400 and bad.json()["error"]["code"] == "INVALID_TOKEN"
    good = ctx.client.post(VERIFY, json={"token": second, "password": "An0therPassword"})
    assert good.status_code == 204


def test_registering_against_an_existing_active_account_does_nothing(ctx):
    ctx.add_student(CODE, EMAIL)
    ctx.make_user(email=EMAIL, role="student")
    before = dict(only_user(ctx))
    response = register(ctx)
    assert response.status_code == 202 and not ctx.email.sent
    assert only_user(ctx)["password_hash"] == before["password_hash"]


def test_a_staff_account_with_the_same_email_is_never_touched_or_converted(ctx):
    ctx.add_student(CODE, EMAIL)
    ctx.make_user(email=EMAIL, role="admin")
    register(ctx)
    assert only_user(ctx)["role"] == "admin" and not ctx.email.sent


def test_registration_is_rate_limited_per_student_code(ctx):
    ctx.add_student(CODE, EMAIL)
    statuses = [register(ctx, email=f"x{i}@example.test").status_code for i in range(6)]
    assert statuses[:5] == [202] * 5 and statuses[5] == 429
    limited = register(ctx, email="y@example.test")
    assert limited.status_code == 429 and "retry-after" in limited.headers


def test_registration_is_rate_limited_per_ip(ctx):
    codes = [f"STU-2025-{i:04d}" for i in range(12)]
    statuses = [register(ctx, code=c, email=f"{c.lower()}@example.test").status_code for c in codes]
    assert statuses.count(429) == 2  # limit is 10 per hour per IP


def test_a_failed_email_delivery_does_not_change_the_response(ctx):
    ctx.add_student(CODE, EMAIL)
    ctx.email.fail_with = RuntimeError("smtp down")
    response = register(ctx)
    assert response.status_code == 202 and "sent" not in response.json()["message"].lower().replace("will be sent", "")


def test_response_never_claims_the_email_was_sent(ctx):
    ctx.add_student(CODE, EMAIL)
    body = register(ctx).json()
    assert "has been sent" not in body["message"] and "was sent" not in body["message"]


# ----------------------------------------------------------------- verification
def verify(ctx, token, password=GOOD_PASSWORD):
    return ctx.client.post(VERIFY, json={"token": token, "password": password})


def registered(ctx):
    student = ctx.add_student(CODE, EMAIL)
    register(ctx)
    return student, ctx.email.last_token()


def test_verification_activates_the_account_and_links_the_student_record(ctx):
    student, token = registered(ctx)
    assert verify(ctx, token).status_code == 204
    user = only_user(ctx)
    assert user["account_status"] == "active" and "email_verification" not in user
    assert ctx.repos.students.docs[student["_id"]]["user_id"] == user["_id"]
    me = ctx.client.get("/api/v1/auth/me", headers=ctx.bearer(ctx.token_for(EMAIL))).json()
    assert me["student_code"] == CODE and me["student_id"] == str(student["_id"]) and me["role"] == "student"


def test_cannot_sign_in_before_verifying(ctx):
    registered(ctx)
    wrong = ctx.login(EMAIL, "Wr0ngPassword")
    right = ctx.login(EMAIL)
    assert wrong.status_code == 401
    assert right.status_code == 403 and right.json()["error"]["code"] == "EMAIL_NOT_VERIFIED"


def test_a_wrong_password_does_not_verify_and_keeps_the_account_pending(ctx):
    _, token = registered(ctx)
    response = verify(ctx, token, "Wr0ngPassword")
    assert response.status_code == 400 and response.json()["error"]["code"] == "WRONG_PASSWORD"
    assert only_user(ctx)["account_status"] == "pending_verification"
    assert verify(ctx, token).status_code == 204  # the right password still works


def test_five_wrong_passwords_void_the_link(ctx):
    _, token = registered(ctx)
    for _ in range(5):
        assert verify(ctx, token, "Wr0ngPassword").status_code == 400
    response = verify(ctx, token)
    assert response.status_code == 400 and response.json()["error"]["code"] == "INVALID_TOKEN"
    assert only_user(ctx)["account_status"] == "pending_verification"


def test_attacker_who_registers_with_a_victims_details_cannot_get_the_account_activated(ctx):
    """Student ID and email are not secret. The attacker picks the password; only the victim receives the link."""
    ctx.add_student(CODE, EMAIL)
    register(ctx, password="Attack3rChosen1")
    victim_link_token = ctx.email.last_token()  # delivered to the victim's mailbox, never to the attacker
    # The victim, who does not know the attacker's password, cannot complete verification with their own:
    assert verify(ctx, victim_link_token, "V1ctimOwnPass").status_code == 400
    assert only_user(ctx)["account_status"] == "pending_verification"
    # The attacker has no token, so cannot verify at all:
    assert verify(ctx, "A" * 43, "Attack3rChosen1").status_code == 400
    assert ctx.login(EMAIL, "Attack3rChosen1").status_code == 403  # still not active


def test_the_victim_can_recover_by_registering_again_with_their_own_password(ctx):
    ctx.add_student(CODE, EMAIL)
    register(ctx, password="Attack3rChosen1")
    register(ctx, password="V1ctimOwnPass")
    token = ctx.email.last_token()
    assert verify(ctx, token, "V1ctimOwnPass").status_code == 204
    assert ctx.login(EMAIL, "Attack3rChosen1").status_code == 401
    assert ctx.login(EMAIL, "V1ctimOwnPass").status_code == 200


def test_unknown_token_is_rejected(ctx):
    registered(ctx)
    response = verify(ctx, "z" * 43)
    assert response.status_code == 400 and response.json()["error"]["code"] == "INVALID_TOKEN"


def test_expired_link_is_rejected(ctx):
    _, token = registered(ctx)
    ctx.clock.advance(hours=24, seconds=1)
    assert verify(ctx, token).status_code == 400
    assert only_user(ctx)["account_status"] == "pending_verification"


def test_the_link_works_only_once(ctx):
    _, token = registered(ctx)
    assert verify(ctx, token).status_code == 204
    assert verify(ctx, token).status_code == 400


def test_if_the_student_record_was_linked_elsewhere_in_the_meantime_verification_fails_safely(ctx):
    from bson import ObjectId

    student, token = registered(ctx)
    ctx.repos.students.docs[student["_id"]]["user_id"] = ObjectId()  # someone else got the link first
    response = verify(ctx, token)
    assert response.status_code == 400
    user = only_user(ctx)
    assert user["account_status"] == "pending_verification" and "email_verification" not in user


def test_two_accounts_can_never_link_to_the_same_student_record(ctx):
    student, token = registered(ctx)
    assert verify(ctx, token).status_code == 204
    assert ctx.repos.students.docs[student["_id"]]["user_id"] == only_user(ctx)["_id"]
    register(ctx)  # student is now linked, so there is no match any more
    assert len(ctx.repos.users.docs) == 1


def test_verification_requires_the_password_field(ctx):
    _, token = registered(ctx)
    response = ctx.client.post(VERIFY, json={"token": token})
    assert response.status_code == 422


def test_verification_is_rate_limited_per_ip(ctx):
    statuses = [verify(ctx, "q" * 43).status_code for _ in range(22)]
    assert statuses.count(429) == 2 and statuses[0] == 400
