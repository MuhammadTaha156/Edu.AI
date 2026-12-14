"""Student registration without email verification (decision D-01, as changed in December 2026).

A student registers with the Student ID and the email on their student record. When both match one active student
record that has no account yet, the account is created, linked to the record and activated at once. Every failure
returns the same 400 REGISTRATION_FAILED answer, so the response does not reveal which check failed.
"""
import pytest
from bson import ObjectId

from tests.conftest import GOOD_PASSWORD

REGISTER = "/api/v1/auth/register"
CODE, EMAIL = "STU-2025-0101", "student@example.test"
SUCCESS = "Registration successful! You can now sign in."


def register(ctx, code=CODE, email=EMAIL, password=GOOD_PASSWORD, **extra):
    return ctx.client.post(REGISTER, json={"student_code": code, "email": email, "password": password, **extra})


def only_user(ctx):
    users = list(ctx.repos.users.docs.values())
    assert len(users) == 1
    return users[0]


def failed(response):
    return response.status_code == 400 and response.json()["error"]["code"] == "REGISTRATION_FAILED"


def audit(ctx, action):
    return [e for e in ctx.repos.audit.entries if e["action"] == action]


# ----------------------------------------------------------------- success
def test_a_matching_student_is_registered_activated_and_linked_at_once(ctx):
    student = ctx.add_student(CODE, EMAIL, full_name="Aarav Sharma")
    response = register(ctx)
    assert response.status_code == 201 and response.json() == {"message": SUCCESS}
    user = only_user(ctx)
    assert user["role"] == "student" and user["account_status"] == "active"
    assert user["full_name"] == "Aarav Sharma"  # the name comes from the student record
    assert "email_verification" not in user and user["must_change_password"] is False
    assert ctx.repos.students.docs[student["_id"]]["user_id"] == user["_id"]
    # nothing is emailed, and nothing claims an email was sent
    assert not ctx.email.sent and "email" not in response.text.lower()
    (entry,) = audit(ctx, "register.created")
    assert entry["entity_id"] == user["_id"] and entry["meta"]["student_id"] == student["_id"]


def test_the_student_signs_in_straight_away_and_sees_their_record(ctx):
    student = ctx.add_student(CODE, EMAIL)
    assert register(ctx).status_code == 201
    login = ctx.login(EMAIL)
    assert login.status_code == 200
    me = ctx.client.get("/api/v1/auth/me", headers=ctx.bearer(login.json()["access_token"])).json()
    assert me["role"] == "student" and me["student_code"] == CODE and me["student_id"] == str(student["_id"])


def test_the_password_is_stored_only_as_a_bcrypt_hash(ctx):
    ctx.add_student(CODE, EMAIL)
    register(ctx)
    user = only_user(ctx)
    assert GOOD_PASSWORD not in str(user) and user["password_hash"].startswith("$2")


def test_institution_specific_student_ids_work(ctx):
    """Student IDs are matched exactly as stored (upper-cased); e.g. an imported ID such as F23-0224."""
    ctx.add_student("F23-0224", "f23@example.test")
    assert register(ctx, code=" f23-0224 ", email=" F23@Example.TEST ").status_code == 201
    assert ctx.login("f23@example.test").status_code == 200


# ----------------------------------------------------------------- refusals (all identical to the client)
@pytest.mark.parametrize("case", ["unknown_id", "wrong_email", "another_students_id", "inactive_student", "already_linked"])
def test_every_refusal_gives_the_same_answer_and_creates_nothing(ctx, case):
    ctx.add_student(CODE, EMAIL)
    ctx.add_student("STU-2025-0202", "other@example.test")
    ctx.add_student("STU-2025-0999", "inactive@example.test", status="inactive")
    ctx.add_student("STU-2025-0888", "linked@example.test", user_id=ObjectId())
    reference = register(ctx, code="STU-2025-7777", email="nobody@example.test")
    ctx.app.state.limiters["register_code"].reset()
    attempts = {
        "unknown_id": dict(code="STU-2025-0102", email=EMAIL),
        "wrong_email": dict(code=CODE, email="someone@example.test"),
        "another_students_id": dict(code="STU-2025-0202", email=EMAIL),  # own email, someone else's ID
        "inactive_student": dict(code="STU-2025-0999", email="inactive@example.test"),
        "already_linked": dict(code="STU-2025-0888", email="linked@example.test"),
    }
    response = register(ctx, **attempts[case])
    assert failed(response) and (response.status_code, response.json()) == (reference.status_code, reference.json())
    assert "Student ID" in response.json()["error"]["message"]  # generic guidance, no detail about which check failed
    assert not ctx.repos.users.docs and not ctx.email.sent
    assert all(e["meta"]["reason"] == "no_match" for e in audit(ctx, "register.failed"))


def test_a_second_registration_for_the_same_student_is_refused_and_changes_nothing(ctx):
    ctx.add_student(CODE, EMAIL)
    assert register(ctx).status_code == 201
    before = dict(only_user(ctx))
    again = register(ctx, password="An0therPassword")
    assert failed(again)
    assert only_user(ctx)["password_hash"] == before["password_hash"]
    assert ctx.login(EMAIL, "An0therPassword").status_code == 401 and ctx.login(EMAIL).status_code == 200


def test_an_existing_active_account_with_that_email_is_never_overwritten(ctx):
    ctx.add_student(CODE, EMAIL)  # record not linked, but an active account already uses the email
    ctx.make_user(email=EMAIL, role="student")
    before = dict(only_user(ctx))
    response = register(ctx, password="An0therPassword")
    assert failed(response) and only_user(ctx)["password_hash"] == before["password_hash"]
    assert audit(ctx, "register.failed")[-1]["meta"]["reason"] == "account_exists"


@pytest.mark.parametrize("role", ["admin", "teacher"])
def test_a_staff_account_with_the_same_email_is_never_touched_or_converted(ctx, role):
    student = ctx.add_student(CODE, EMAIL)
    ctx.make_user(email=EMAIL, role=role)
    assert failed(register(ctx))
    assert only_user(ctx)["role"] == role and ctx.repos.students.docs[student["_id"]]["user_id"] is None


def test_an_inactive_account_cannot_be_reactivated_by_registering(ctx):
    ctx.add_student(CODE, EMAIL)
    ctx.make_user(email=EMAIL, role="student", status="inactive")
    assert failed(register(ctx))
    assert only_user(ctx)["account_status"] == "inactive"


# ----------------------------------------------------------------- unfinished registrations
def test_an_unfinished_registration_from_the_old_email_flow_is_completed_by_registering_again(ctx):
    student = ctx.add_student(CODE, EMAIL)
    ctx.make_user(email=EMAIL, role="student", status="pending_verification", password="Old3rPassword",
                  email_verification={"token_hash": "x" * 64, "attempts": 0})
    assert ctx.login(EMAIL, "Old3rPassword").json()["error"]["code"] == "REGISTRATION_INCOMPLETE"
    assert register(ctx).status_code == 201
    user = only_user(ctx)
    assert user["account_status"] == "active" and "email_verification" not in user
    assert ctx.repos.students.docs[student["_id"]]["user_id"] == user["_id"]
    assert ctx.login(EMAIL, "Old3rPassword").status_code == 401 and ctx.login(EMAIL).status_code == 200


def test_if_the_record_is_linked_by_someone_else_mid_registration_nothing_is_activated(ctx, monkeypatch):
    student = ctx.add_student(CODE, EMAIL)
    repo_type = type(ctx.repos.students)

    async def lost_race(self, student_id, user_id):
        return False

    original = repo_type.link_user
    monkeypatch.setattr(repo_type, "link_user", lost_race)
    assert failed(register(ctx))
    user = only_user(ctx)
    assert user["account_status"] == "pending_verification"  # never active without a linked record
    assert ctx.login(EMAIL).json()["error"]["code"] == "REGISTRATION_INCOMPLETE"
    assert audit(ctx, "register.failed")[-1]["meta"]["reason"] == "already_linked"
    monkeypatch.setattr(repo_type, "link_user", original)
    ctx.app.state.limiters["register_code"].reset()
    assert register(ctx).status_code == 201  # registering again completes it
    assert ctx.repos.students.docs[student["_id"]]["user_id"] == only_user(ctx)["_id"]


# ----------------------------------------------------------------- input rules
def test_email_and_student_code_are_normalised(ctx):
    ctx.add_student(CODE, EMAIL)
    assert register(ctx, code="  stu-2025-0101 ", email="  Student@Example.TEST ").status_code == 201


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


# ----------------------------------------------------------------- rate limits
def test_registration_is_rate_limited_per_student_code(ctx):
    ctx.add_student(CODE, EMAIL)
    statuses = [register(ctx, email=f"x{i}@example.test").status_code for i in range(6)]
    assert statuses[:5] == [400] * 5 and statuses[5] == 429
    limited = register(ctx)  # even the right details are refused while limited
    assert limited.status_code == 429 and "retry-after" in limited.headers and not ctx.repos.users.docs


def test_registration_is_rate_limited_per_ip(ctx):
    codes = [f"STU-2025-{i:04d}" for i in range(12)]
    statuses = [register(ctx, code=c, email=f"{c.lower()}@example.test").status_code for c in codes]
    assert statuses.count(429) == 2  # limit is 10 per hour per IP


# ----------------------------------------------------------------- the verification step is gone
def test_there_is_no_email_verification_endpoint_any_more(ctx):
    response = ctx.client.post("/api/v1/auth/verify-email", json={"token": "a" * 43, "password": GOOD_PASSWORD})
    assert response.status_code in (404, 405)


def test_forgot_password_still_works_for_a_registered_student(ctx):
    ctx.add_student(CODE, EMAIL)
    register(ctx)
    response = ctx.client.post("/api/v1/auth/forgot-password", json={"email": EMAIL})
    assert response.status_code == 202 and response.json()["email_delivery"] == "log_only"
    token = ctx.email.last_token()
    assert ctx.client.post("/api/v1/auth/reset-password", json={"token": token, "new_password": "N3wPassword9"}).status_code == 204
    assert ctx.login(EMAIL, "N3wPassword9").status_code == 200
