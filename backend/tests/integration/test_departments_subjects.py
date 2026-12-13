"""Departments and subjects: validation, uniqueness, relationships, authorization, audit."""
import pytest

from tests.structure_helpers import API, actors, department, field_error, ok, subject


@pytest.fixture
def a(ctx):
    return actors(ctx)


# ============================================================================ departments
def test_admin_creates_a_department_with_a_normalised_code(ctx, a):
    dep = department(ctx, a, name="  Computer Science ", code=" cs ")
    assert dep["name"] == "Computer Science" and dep["code"] == "CS" and dep["status"] == "active" and dep["head"] is None


def test_department_names_are_unique_regardless_of_case(ctx, a):
    department(ctx, a)
    r = ctx.client.post(f"{API}/departments", headers=a.headers["admin"], json={"name": "computer SCIENCE", "code": "CSE"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "CONFLICT" and field_error(r) == "name"


def test_department_codes_are_unique(ctx, a):
    department(ctx, a)
    r = ctx.client.post(f"{API}/departments", headers=a.headers["admin"], json={"name": "Cyber Security", "code": "cs"})
    assert r.status_code == 409 and field_error(r) == "code"


@pytest.mark.parametrize("body", [
    {"name": "X", "code": "CS"}, {"name": "Computer Science", "code": "C"}, {"name": "Computer Science", "code": "C S"},
    {"name": "Computer Science", "code": "-CS"}, {"name": "Computer Science"}, {"code": "CS"},
    {"name": "Computer Science", "code": "CS", "status": "inactive"},  # status is not settable on create
    {"name": "Computer Science", "code": "CS", "head_user_id": "nope"},
    {"name": "Computer Science", "code": "CS", "created_at": "2020-01-01"},
])
def test_invalid_department_bodies_are_rejected(ctx, a, body):
    assert ctx.client.post(f"{API}/departments", headers=a.headers["admin"], json=body).status_code == 422


def test_the_department_head_must_be_an_active_teacher_or_admin(ctx, a):
    dep = department(ctx, a, head_user_id=str(a.teacher["_id"]))
    assert dep["head"]["full_name"] == "Meera Nair"
    r = ctx.client.post(f"{API}/departments", headers=a.headers["admin"],
                        json={"name": "Physics", "code": "PHY", "head_user_id": str(a.student["_id"])})
    assert r.status_code == 422 and field_error(r) == "head_user_id"
    inactive = ctx.make_user(email="gone@example.test", role="teacher", status="inactive")
    r = ctx.client.post(f"{API}/departments", headers=a.headers["admin"],
                        json={"name": "Physics", "code": "PHY", "head_user_id": str(inactive["_id"])})
    assert r.status_code == 422
    r = ctx.client.post(f"{API}/departments", headers=a.headers["admin"],
                        json={"name": "Physics", "code": "PHY", "head_user_id": "665f1c2e8f1b2a3c4d5e6f70"})
    assert r.status_code == 422


def test_department_update_and_clearing_the_head(ctx, a):
    dep = department(ctx, a, head_user_id=str(a.teacher["_id"]))
    r = ok(ctx.client.patch(f"{API}/departments/{dep['id']}", headers=a.headers["admin"],
                            json={"name": "Computing", "head_user_id": None, "status": "inactive"}))
    assert r["name"] == "Computing" and r["head"] is None and r["status"] == "inactive"


def test_department_update_conflict_and_unknown_ids(ctx, a):
    department(ctx, a)
    other = department(ctx, a, name="Mathematics", code="MATH")
    r = ctx.client.patch(f"{API}/departments/{other['id']}", headers=a.headers["admin"], json={"code": "cs"})
    assert r.status_code == 409
    for bad in ("665f1c2e8f1b2a3c4d5e6f70", "not-an-id"):
        assert ctx.client.patch(f"{API}/departments/{bad}", headers=a.headers["admin"], json={"name": "Whatever"}).status_code == 404


def test_listing_departments_with_search_filters_and_pages(ctx, a):
    for name, code in [("Computer Science", "CS"), ("Mathematics", "MATH"), ("Physics", "PHY"), ("Chemistry", "CHEM")]:
        department(ctx, a, name=name, code=code)
    d = ok(ctx.client.get(f"{API}/departments", headers=a.headers["admin"], params={"page_size": 2}))
    assert d["total"] == 4 and [x["name"] for x in d["items"]] == ["Chemistry", "Computer Science"]
    assert ok(ctx.client.get(f"{API}/departments", headers=a.headers["admin"], params={"q": "math"}))["total"] == 1
    assert ok(ctx.client.get(f"{API}/departments", headers=a.headers["admin"], params={"q": ".*"}))["total"] == 0  # escaped
    phy = next(x for x in d["items"] if x["code"] == "CHEM")
    ctx.client.patch(f"{API}/departments/{phy['id']}", headers=a.headers["admin"], json={"status": "inactive"})
    assert ok(ctx.client.get(f"{API}/departments", headers=a.headers["admin"], params={"status": "inactive"}))["total"] == 1


def test_department_access_rules(ctx, a):
    dep = department(ctx, a)
    assert ctx.client.get(f"{API}/departments", headers=a.headers["teacher"]).status_code == 200  # teachers read
    assert ctx.client.get(f"{API}/departments", headers=a.headers["student"]).status_code == 403
    assert ctx.client.get(f"{API}/departments").status_code == 401
    for who in ("teacher", "student"):
        assert ctx.client.post(f"{API}/departments", headers=a.headers[who], json={"name": "Physics", "code": "PHY"}).status_code == 403
        assert ctx.client.patch(f"{API}/departments/{dep['id']}", headers=a.headers[who], json={"name": "Hacked"}).status_code == 403
    assert ok(ctx.client.get(f"{API}/departments", headers=a.headers["admin"]))["items"][0]["name"] == "Computer Science"


def test_department_changes_are_audited(ctx, a):
    dep = department(ctx, a)
    ctx.client.patch(f"{API}/departments/{dep['id']}", headers=a.headers["admin"], json={"name": "Computing"})
    entries = [e for e in ctx.repos.audit.entries if e["entity"] == "department"]
    assert [e["action"] for e in entries] == ["department.create", "department.update"]
    assert entries[1]["meta"]["name"] == {"from": "Computer Science", "to": "Computing"}
    assert entries[1]["actor_id"] == a.admin["_id"]


# ============================================================================ subjects
def test_admin_creates_a_subject_in_an_active_department(ctx, a):
    dep = department(ctx, a)
    s = subject(ctx, a, dep["id"], code=" cs301 ", credit_hours=3.5)
    assert s["code"] == "CS301" and s["department"]["code"] == "CS" and s["credit_hours"] == 3.5


def test_subject_department_must_exist_and_be_active(ctx, a):
    dep = department(ctx, a)
    r = ctx.client.post(f"{API}/subjects", headers=a.headers["admin"],
                        json={"code": "X1", "name": "Ghost", "department_id": "665f1c2e8f1b2a3c4d5e6f70"})
    assert r.status_code == 422 and field_error(r) == "department_id"
    ctx.client.patch(f"{API}/departments/{dep['id']}", headers=a.headers["admin"], json={"status": "inactive"})
    r = ctx.client.post(f"{API}/subjects", headers=a.headers["admin"], json={"code": "CS302", "name": "Algorithms", "department_id": dep["id"]})
    assert r.status_code == 422 and "inactive" in r.json()["error"]["details"][0]["message"]


def test_a_subject_keeps_its_department_after_that_department_is_deactivated(ctx, a):
    dep = department(ctx, a)
    s = subject(ctx, a, dep["id"])
    ctx.client.patch(f"{API}/departments/{dep['id']}", headers=a.headers["admin"], json={"status": "inactive"})
    r = ok(ctx.client.patch(f"{API}/subjects/{s['id']}", headers=a.headers["admin"], json={"name": "Data Structures I"}))
    assert r["department"]["status"] == "inactive" and r["name"] == "Data Structures I"  # nothing cascaded or blocked


def test_moving_a_subject_requires_an_active_target_department(ctx, a):
    cs = department(ctx, a)
    math = department(ctx, a, name="Mathematics", code="MATH")
    s = subject(ctx, a, cs["id"])
    assert ok(ctx.client.patch(f"{API}/subjects/{s['id']}", headers=a.headers["admin"], json={"department_id": math["id"]}))["department"]["code"] == "MATH"
    ctx.client.patch(f"{API}/departments/{cs['id']}", headers=a.headers["admin"], json={"status": "inactive"})
    assert ctx.client.patch(f"{API}/subjects/{s['id']}", headers=a.headers["admin"], json={"department_id": cs["id"]}).status_code == 422


def test_subject_codes_are_unique(ctx, a):
    dep = department(ctx, a)
    subject(ctx, a, dep["id"])
    r = ctx.client.post(f"{API}/subjects", headers=a.headers["admin"], json={"code": "cs301", "name": "Other", "department_id": dep["id"]})
    assert r.status_code == 409 and field_error(r) == "code"


@pytest.mark.parametrize("credit", [-1, 21, 2.3, True, "three"])
def test_credit_hours_validation(ctx, a, credit):
    dep = department(ctx, a)
    r = ctx.client.post(f"{API}/subjects", headers=a.headers["admin"],
                        json={"code": "CS301", "name": "Data Structures", "department_id": dep["id"], "credit_hours": credit})
    assert r.status_code == 422


def test_credit_hours_can_be_cleared(ctx, a):
    dep = department(ctx, a)
    s = subject(ctx, a, dep["id"], credit_hours=3)
    assert ok(ctx.client.patch(f"{API}/subjects/{s['id']}", headers=a.headers["admin"], json={"credit_hours": None}))["credit_hours"] is None


def test_subject_listing_and_access(ctx, a):
    cs = department(ctx, a)
    math = department(ctx, a, name="Mathematics", code="MATH")
    subject(ctx, a, cs["id"], code="CS301", name="Data Structures")
    subject(ctx, a, cs["id"], code="CS302", name="Operating Systems")
    subject(ctx, a, math["id"], code="MA201", name="Linear Algebra")
    assert ok(ctx.client.get(f"{API}/subjects", headers=a.headers["teacher"], params={"department_id": cs["id"]}))["total"] == 2
    assert ok(ctx.client.get(f"{API}/subjects", headers=a.headers["teacher"], params={"q": "algebra"}))["total"] == 1
    assert [x["code"] for x in ok(ctx.client.get(f"{API}/subjects", headers=a.headers["admin"]))["items"]] == ["CS301", "CS302", "MA201"]
    assert ctx.client.get(f"{API}/subjects", headers=a.headers["student"]).status_code == 403
    assert ctx.client.post(f"{API}/subjects", headers=a.headers["teacher"], json={"code": "X1", "name": "Hack", "department_id": cs["id"]}).status_code == 403
    assert ctx.client.get(f"{API}/subjects", headers=a.headers["admin"], params={"department_id": "bad"}).status_code == 422


# ============================================================================ teacher profile department (Phase 3 follow-up)
def test_a_teachers_department_must_exist_and_be_active(ctx, a):
    dep = department(ctx, a)
    body = {"full_name": "New Teacher", "email": "new@example.test", "role": "teacher",
            "teacher_profile": {"department_id": "665f1c2e8f1b2a3c4d5e6f70"}}
    r = ctx.client.post(f"{API}/users", headers=a.headers["admin"], json=body)
    assert r.status_code == 422 and field_error(r) == "teacher_profile.department_id"
    body["teacher_profile"]["department_id"] = dep["id"]
    created = ok(ctx.client.post(f"{API}/users", headers=a.headers["admin"], json=body), 201)
    assert created["user"]["teacher_profile"]["department_id"] == dep["id"]
    ctx.client.patch(f"{API}/departments/{dep['id']}", headers=a.headers["admin"], json={"status": "inactive"})
    # keeping the same (now inactive) department is fine; moving to it from elsewhere is not
    keep = ctx.client.patch(f"{API}/users/{created['user']['id']}", headers=a.headers["admin"],
                            json={"teacher_profile": {"department_id": dep["id"], "designation": "Lecturer"}})
    assert keep.status_code == 200
    r = ctx.client.patch(f"{API}/users/{a.teacher['_id']}", headers=a.headers["admin"], json={"teacher_profile": {"department_id": dep["id"]}})
    assert r.status_code == 422
