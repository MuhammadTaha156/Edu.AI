"""Admin user management and the role-based access matrix."""
import pytest

from tests.conftest import GOOD_PASSWORD

USERS = "/api/v1/users"
ADMIN = "admin@example.test"


@pytest.fixture
def admin(ctx):
    user = ctx.make_user(email=ADMIN, role="admin")
    return {"user": user, "headers": ctx.bearer(ctx.token_for(ADMIN))}


def create(ctx, admin, **body):
    payload = {"full_name": "Meera Nair", "email": "meera@example.test", "role": "teacher", **body}
    return ctx.client.post(USERS, headers=admin["headers"], json=payload)


# ----------------------------------------------------------------- RBAC matrix
ENDPOINTS = [
    ("POST", USERS, {"full_name": "Meera Nair", "email": "new@example.test", "role": "teacher"}, 201),
    ("GET", USERS, None, 200),
    ("GET", USERS + "/{id}", None, 200),
    ("PATCH", USERS + "/{id}", {"full_name": "Changed Name"}, 200),
    ("DELETE", USERS + "/{id}", None, 204),
]


@pytest.mark.parametrize("method,path,body,admin_status", ENDPOINTS)
def test_user_management_is_admin_only(ctx, method, path, body, admin_status):
    admin_user = ctx.make_user(email=ADMIN, role="admin")
    target = ctx.make_user(email="target@example.test", role="teacher")
    ctx.make_user(email="teacher@example.test", role="teacher")
    ctx.make_user(email="student@example.test", role="student")
    url = path.replace("{id}", str(target["_id"]))

    def call(headers):
        return ctx.client.request(method, url, headers=headers, json=body) if body is not None else ctx.client.request(method, url, headers=headers)

    assert call({}).status_code == 401  # anonymous
    for email in ("student@example.test", "teacher@example.test"):  # wrong roles
        response = call(ctx.bearer(ctx.token_for(email)))
        assert response.status_code == 403 and response.json()["error"]["code"] == "FORBIDDEN"
    assert call(ctx.bearer(ctx.token_for(ADMIN))).status_code == admin_status
    assert admin_user  # the admin exists


def test_every_authenticated_role_can_read_its_own_profile(ctx):
    for role in ("admin", "teacher", "student"):
        ctx.make_user(email=f"{role}@example.test", role=role)
        response = ctx.client.get("/api/v1/auth/me", headers=ctx.bearer(ctx.token_for(f"{role}@example.test")))
        assert response.status_code == 200 and response.json()["role"] == role


def test_an_account_never_sees_another_accounts_data_through_me(ctx):
    ctx.make_user(email="a@example.test")
    ctx.make_user(email="b@example.test")
    assert ctx.client.get("/api/v1/auth/me", headers=ctx.bearer(ctx.token_for("a@example.test"))).json()["email"] == "a@example.test"


# ----------------------------------------------------------------- create
def test_creating_a_teacher_returns_a_one_time_temporary_password_and_an_active_account(ctx, admin):
    response = create(ctx, admin, teacher_profile={"employee_id": "T-104", "designation": "Senior Lecturer"})
    assert response.status_code == 201
    body = response.json()
    user, setup = body["user"], body["setup"]
    assert user["role"] == "teacher" and user["account_status"] == "active" and user["must_change_password"] is True
    assert user["teacher_profile"]["employee_id"] == "T-104"
    assert len(setup["temporary_password"]) >= 8 and "shown only once" in setup["note"]
    stored = ctx.user_doc(user["id"])
    assert stored["password_hash"].startswith("$2") and setup["temporary_password"] not in str(stored)
    assert stored["temporary_password_expires_at"] > ctx.clock()


def test_the_temporary_password_cannot_be_retrieved_again(ctx, admin):
    created = create(ctx, admin).json()
    secret = created["setup"]["temporary_password"]
    for url in (f"{USERS}/{created['user']['id']}", USERS):
        assert secret not in ctx.client.get(url, headers=admin["headers"]).text


def test_the_new_teacher_can_sign_in_with_it_and_must_change_it(ctx, admin):
    created = create(ctx, admin).json()
    login = ctx.login("meera@example.test", created["setup"]["temporary_password"])
    assert login.status_code == 200 and login.json()["user"]["must_change_password"] is True
    token = login.json()["access_token"]
    changed = ctx.client.post("/api/v1/auth/change-password", headers=ctx.bearer(token),
                              json={"current_password": created["setup"]["temporary_password"], "new_password": "Teach3rOwnPass"})
    assert changed.status_code == 200
    assert ctx.login("meera@example.test", created["setup"]["temporary_password"]).status_code == 401


def test_admin_created_accounts_are_approved_with_no_extra_step(ctx, admin):
    user = create(ctx, admin).json()["user"]
    assert ctx.user_doc(user["id"])["account_status"] == "active"


def test_an_admin_can_create_another_admin_who_must_change_the_password(ctx, admin):
    created = create(ctx, admin, email="second@example.test", role="admin").json()
    assert created["user"]["role"] == "admin"
    token = ctx.login("second@example.test", created["setup"]["temporary_password"]).json()["access_token"]
    assert ctx.client.get(USERS, headers=ctx.bearer(token)).json()["error"]["code"] == "PASSWORD_CHANGE_REQUIRED"


@pytest.mark.parametrize("body", [
    {"role": "student"},                                  # students are never created here
    {"role": "superuser"},
    {"email": "not-an-email"},
    {"full_name": "A"},
    {"password": "Sup3rSecret1"},                         # cannot choose a password
    {"account_status": "inactive"},                       # cannot choose a status
    {"must_change_password": False},
    {"role": "admin", "teacher_profile": {"employee_id": "x"}},
    {"teacher_profile": {"department_id": "not-an-object-id"}},
])
def test_invalid_or_mass_assignment_bodies_are_rejected(ctx, admin, body):
    response = create(ctx, admin, **body)
    assert response.status_code == 422, response.text
    assert len(ctx.repos.users.docs) == 1  # only the admin exists


def test_duplicate_email_is_a_conflict(ctx, admin):
    assert create(ctx, admin).status_code == 201
    response = create(ctx, admin, full_name="Someone Else")
    assert response.status_code == 409 and response.json()["error"]["code"] == "CONFLICT"


def test_email_is_normalised_on_create(ctx, admin):
    assert create(ctx, admin, email="  Meera@Example.TEST ").json()["user"]["email"] == "meera@example.test"


# ----------------------------------------------------------------- list and read
def test_listing_supports_filters_search_and_pagination_and_hides_secrets(ctx, admin):
    for i in range(5):
        ctx.make_user(email=f"t{i}@example.test", role="teacher", full_name=f"Teacher {i}")
    ctx.make_user(email="s@example.test", role="student", status="pending_verification",
                  email_verification={"token_hash": "h" * 64})
    page = ctx.client.get(USERS, headers=admin["headers"], params={"page": 1, "page_size": 3}).json()
    assert page["total"] == 7 and len(page["items"]) == 3 and page["page"] == 1 and page["page_size"] == 3
    assert ctx.client.get(USERS, headers=admin["headers"], params={"role": "teacher"}).json()["total"] == 5
    assert ctx.client.get(USERS, headers=admin["headers"], params={"status": "pending_verification"}).json()["total"] == 1
    assert ctx.client.get(USERS, headers=admin["headers"], params={"q": "teacher 3"}).json()["total"] == 1
    text = ctx.client.get(USERS, headers=admin["headers"]).text
    for forbidden in ("password_hash", "token_hash", "email_verification", "password_reset", "$2b$"):
        assert forbidden not in text


def test_search_text_is_never_treated_as_a_regular_expression(ctx, admin):
    ctx.make_user(email="a@example.test", full_name="Alice")
    assert ctx.client.get(USERS, headers=admin["headers"], params={"q": ".*"}).json()["total"] == 0


@pytest.mark.parametrize("params", [{"page": 0}, {"page_size": 0}, {"page_size": 101}, {"role": "root"}, {"status": "weird"}, {"q": "x" * 101}])
def test_invalid_query_parameters_are_rejected(ctx, admin, params):
    assert ctx.client.get(USERS, headers=admin["headers"], params=params).status_code == 422


def test_unknown_and_malformed_ids_are_404(ctx, admin):
    for bad in ("665f1c2e8f1b2a3c4d5e6f70", "not-an-id", "123"):
        assert ctx.client.get(f"{USERS}/{bad}", headers=admin["headers"]).status_code == 404


# ----------------------------------------------------------------- update, deactivate, sessions
def test_changing_a_role_signs_that_user_out_and_takes_effect(ctx, admin):
    teacher = ctx.make_user(email="t@example.test", role="teacher")
    token = ctx.token_for("t@example.test")
    response = ctx.client.patch(f"{USERS}/{teacher['_id']}", headers=admin["headers"], json={"role": "admin"})
    assert response.status_code == 200 and response.json()["user"]["role"] == "admin"
    assert ctx.client.get("/api/v1/auth/me", headers=ctx.bearer(token)).status_code == 401  # old session ended
    assert ctx.client.get(USERS, headers=ctx.bearer(ctx.token_for("t@example.test"))).status_code == 200  # new session has the new role


def test_deactivation_ends_sessions_at_once_and_blocks_sign_in(ctx, admin):
    teacher = ctx.make_user(email="t@example.test", role="teacher")
    token = ctx.token_for("t@example.test")
    assert ctx.client.delete(f"{USERS}/{teacher['_id']}", headers=admin["headers"]).status_code == 204
    assert ctx.client.get("/api/v1/auth/me", headers=ctx.bearer(token)).status_code == 401
    assert ctx.login("t@example.test").json()["error"]["code"] == "ACCOUNT_INACTIVE"
    assert ctx.user_doc(teacher["_id"])["account_status"] == "inactive"  # soft delete: the record is kept


def test_deactivating_twice_is_harmless(ctx, admin):
    teacher = ctx.make_user(email="t@example.test")
    assert ctx.client.delete(f"{USERS}/{teacher['_id']}", headers=admin["headers"]).status_code == 204
    assert ctx.client.delete(f"{USERS}/{teacher['_id']}", headers=admin["headers"]).status_code == 204


def test_reactivating_does_not_revive_old_tokens(ctx, admin):
    teacher = ctx.make_user(email="t@example.test")
    old = ctx.token_for("t@example.test")
    ctx.client.delete(f"{USERS}/{teacher['_id']}", headers=admin["headers"])
    ctx.client.patch(f"{USERS}/{teacher['_id']}", headers=admin["headers"], json={"account_status": "active"})
    assert ctx.client.get("/api/v1/auth/me", headers=ctx.bearer(old)).status_code == 401
    assert ctx.login("t@example.test").status_code == 200


def test_sign_out_everywhere(ctx, admin):
    teacher = ctx.make_user(email="t@example.test")
    a, b = ctx.token_for("t@example.test"), ctx.token_for("t@example.test")
    ctx.client.patch(f"{USERS}/{teacher['_id']}", headers=admin["headers"], json={"sign_out_everywhere": True})
    assert [ctx.client.get("/api/v1/auth/me", headers=ctx.bearer(t)).status_code for t in (a, b)] == [401, 401]
    assert ctx.login("t@example.test").status_code == 200


def test_admin_can_issue_a_new_temporary_password_which_forces_a_change(ctx, admin):
    teacher = ctx.make_user(email="t@example.test")
    old = ctx.token_for("t@example.test")
    response = ctx.client.patch(f"{USERS}/{teacher['_id']}", headers=admin["headers"], json={"issue_temporary_password": True})
    temp = response.json()["setup"]["temporary_password"]
    assert ctx.client.get("/api/v1/auth/me", headers=ctx.bearer(old)).status_code == 401
    assert ctx.login("t@example.test", GOOD_PASSWORD).status_code == 401
    login = ctx.login("t@example.test", temp)
    assert login.status_code == 200 and login.json()["user"]["must_change_password"] is True


def test_an_admin_cannot_lock_themselves_out(ctx, admin):
    me_id = admin["user"]["_id"]
    for body in ({"account_status": "inactive"}, {"role": "teacher"}):
        response = ctx.client.patch(f"{USERS}/{me_id}", headers=admin["headers"], json=body)
        assert response.status_code == 409, body
    assert ctx.client.delete(f"{USERS}/{me_id}", headers=admin["headers"]).status_code == 409
    assert ctx.client.get("/api/v1/auth/me", headers=admin["headers"]).status_code == 200


def test_student_accounts_cannot_change_role_or_get_temporary_passwords(ctx, admin):
    student = ctx.make_user(email="s@example.test", role="student")
    assert ctx.client.patch(f"{USERS}/{student['_id']}", headers=admin["headers"], json={"role": "admin"}).status_code == 422
    assert ctx.client.patch(f"{USERS}/{student['_id']}", headers=admin["headers"], json={"issue_temporary_password": True}).status_code == 422


def test_a_pending_student_cannot_be_activated_by_patch(ctx, admin):
    student = ctx.make_user(email="s@example.test", role="student", status="pending_verification")
    response = ctx.client.patch(f"{USERS}/{student['_id']}", headers=admin["headers"], json={"account_status": "active"})
    assert response.status_code == 409


@pytest.mark.parametrize("body", [
    {"email": "x@example.test"}, {"password": "Sup3rSecret1"}, {"password_hash": "x"}, {"account_status": "pending_verification"},
    {"tokens_valid_after": "2030-01-01T00:00:00Z"}, {"must_change_password": False}, {"role": "student"}, {"sign_out_everywhere": "yes"},
])
def test_update_rejects_fields_an_admin_may_not_set(ctx, admin, body):
    teacher = ctx.make_user(email="t@example.test")
    assert ctx.client.patch(f"{USERS}/{teacher['_id']}", headers=admin["headers"], json=body).status_code == 422


def test_audit_trail_records_account_changes_without_secrets(ctx, admin):
    created = create(ctx, admin).json()
    ctx.client.patch(f"{USERS}/{created['user']['id']}", headers=admin["headers"], json={"issue_temporary_password": True})
    ctx.client.delete(f"{USERS}/{created['user']['id']}", headers=admin["headers"])
    actions = [e["action"] for e in ctx.repos.audit.entries]
    assert {"user.create", "user.update"} <= set(actions)
    dump = str(ctx.repos.audit.entries)
    assert created["setup"]["temporary_password"] not in dump and "$2b$" not in dump and GOOD_PASSWORD not in dump
