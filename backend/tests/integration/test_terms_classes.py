"""Academic terms and classes: validation, relationships, the single-current-term rule, teacher scoping."""
import pytest
from bson import ObjectId

from tests.structure_helpers import API, actors, basic_structure, department, field_error, klass, ok, subject, term


@pytest.fixture
def a(ctx):
    return actors(ctx)


# ============================================================================ academic terms
def test_create_term_with_default_label(ctx, a):
    t = term(ctx, a)
    assert t["label"] == "Fall 2025-26" and t["start_date"] == "2025-08-01" and t["end_date"] == "2025-12-20" and t["is_current"] is False


def test_dates_are_stored_as_utc_midnight(ctx, a):
    t = term(ctx, a)
    stored = ctx.repos.memory_db["academic_terms"].docs[ObjectId(t["id"])]
    assert stored["start_date"].tzinfo is not None and stored["start_date"].hour == 0


@pytest.mark.parametrize("body,field", [
    ({"academic_year": "2025-27"}, "academic_year"),           # not consecutive
    ({"academic_year": "25-26"}, "academic_year"),
    ({"term": "Winter"}, "term"),
    ({"start_date": "2025-12-20", "end_date": "2025-08-01"}, ""),  # end before start
    ({"start_date": "2025-08-01", "end_date": "2025-08-01"}, ""),
    ({"start_date": "not-a-date"}, "start_date"),
    ({"is_current": "yes"}, "is_current"),
    ({"extra": 1}, "extra"),
])
def test_invalid_terms_are_rejected(ctx, a, body, field):
    payload = {"academic_year": "2025-26", "term": "Fall", "start_date": "2025-08-01", "end_date": "2025-12-20", **body}
    r = ctx.client.post(f"{API}/terms", headers=a.headers["admin"], json=payload)
    assert r.status_code == 422
    if field:
        assert field_error(r) == field


def test_dates_must_fall_in_the_academic_year_and_last_at_most_a_year(ctx, a):
    r = ctx.client.post(f"{API}/terms", headers=a.headers["admin"],
                        json={"academic_year": "2025-26", "term": "Fall", "start_date": "2027-01-01", "end_date": "2027-03-01"})
    assert r.status_code == 422 and field_error(r) == "start_date"
    r = ctx.client.post(f"{API}/terms", headers=a.headers["admin"],
                        json={"academic_year": "2025-26", "term": "Fall", "start_date": "2025-01-01", "end_date": "2026-12-31"})
    assert r.status_code == 422 and field_error(r) == "end_date"


def test_overlapping_terms_are_refused(ctx, a):
    term(ctx, a)
    r = ctx.client.post(f"{API}/terms", headers=a.headers["admin"],
                        json={"academic_year": "2025-26", "term": "Spring", "start_date": "2025-12-01", "end_date": "2026-05-01"})
    assert r.status_code == 409 and "overlap" in r.json()["error"]["message"]
    term(ctx, a, term_name="Spring", start="2026-01-10", end="2026-05-30")  # adjacent is fine


def test_the_same_term_cannot_exist_twice_in_a_year(ctx, a):
    term(ctx, a)
    r = ctx.client.post(f"{API}/terms", headers=a.headers["admin"],
                        json={"academic_year": "2025-26", "term": "Fall", "start_date": "2026-08-01", "end_date": "2026-12-20"})
    assert r.status_code in (409, 422)  # out-of-year dates or duplicate: either way it is refused
    r = ctx.client.post(f"{API}/terms", headers=a.headers["admin"],
                        json={"academic_year": "2025-26", "term": "Fall", "start_date": "2026-01-02", "end_date": "2026-02-01"})
    assert r.status_code == 409 and field_error(r) == "term"


def test_only_one_term_is_ever_current(ctx, a):
    fall = term(ctx, a, is_current=True)
    spring = term(ctx, a, term_name="Spring", start="2026-01-10", end="2026-05-30", is_current=True)
    listed = ok(ctx.client.get(f"{API}/terms", headers=a.headers["admin"]))["items"]
    current = [t for t in listed if t["is_current"]]
    assert [t["id"] for t in current] == [spring["id"]]
    ok(ctx.client.patch(f"{API}/terms/{fall['id']}", headers=a.headers["admin"], json={"is_current": True}))
    current = [t["id"] for t in ok(ctx.client.get(f"{API}/terms", headers=a.headers["admin"]))["items"] if t["is_current"]]
    assert current == [fall["id"]]
    ok(ctx.client.patch(f"{API}/terms/{fall['id']}", headers=a.headers["admin"], json={"is_current": False}))
    assert ok(ctx.client.get(f"{API}/terms", headers=a.headers["admin"], params={"is_current": True}))["total"] == 0


def test_the_database_itself_refuses_a_second_current_term(ctx, a):
    import asyncio

    from pymongo.errors import DuplicateKeyError

    term(ctx, a, is_current=True)
    collection = ctx.repos.memory_db["academic_terms"]  # unique constraints mirror the production index definitions
    with pytest.raises(DuplicateKeyError):
        asyncio.run(collection.insert_one({"academic_year": "2026-27", "term": "Fall", "is_current": True}))


def test_term_update_rules(ctx, a):
    t = term(ctx, a)
    r = ok(ctx.client.patch(f"{API}/terms/{t['id']}", headers=a.headers["admin"], json={"label": "Autumn 2025", "end_date": "2025-12-22"}))
    assert r["label"] == "Autumn 2025" and r["end_date"] == "2025-12-22"
    for body in ({"academic_year": "2026-27"}, {"term": "Spring"}):  # identity fields cannot change
        assert ctx.client.patch(f"{API}/terms/{t['id']}", headers=a.headers["admin"], json=body).status_code == 422
    assert ctx.client.patch(f"{API}/terms/{t['id']}", headers=a.headers["admin"], json={"end_date": "2025-07-01"}).status_code == 422
    term(ctx, a, term_name="Spring", start="2026-01-10", end="2026-05-30")
    r = ctx.client.patch(f"{API}/terms/{t['id']}", headers=a.headers["admin"], json={"end_date": "2026-02-01"})
    assert r.status_code == 409  # would overlap Spring
    assert ctx.client.patch(f"{API}/terms/{ObjectId()}", headers=a.headers["admin"], json={"label": "x"}).status_code == 404


def test_every_signed_in_role_reads_terms_but_only_admins_write(ctx, a):
    t = term(ctx, a)
    for who in ("teacher", "student"):
        assert ok(ctx.client.get(f"{API}/terms", headers=a.headers[who]))["total"] == 1
        assert ctx.client.post(f"{API}/terms", headers=a.headers[who],
                               json={"academic_year": "2026-27", "term": "Fall", "start_date": "2026-08-01", "end_date": "2026-12-20"}).status_code == 403
        assert ctx.client.patch(f"{API}/terms/{t['id']}", headers=a.headers[who], json={"is_current": True}).status_code == 403
    assert ctx.client.get(f"{API}/terms").status_code == 401


def test_terms_list_newest_first_and_filter_by_year(ctx, a):
    term(ctx, a)
    term(ctx, a, term_name="Spring", start="2026-01-10", end="2026-05-30")
    term(ctx, a, academic_year="2026-27", start="2026-08-01", end="2026-12-20")
    items = ok(ctx.client.get(f"{API}/terms", headers=a.headers["admin"]))["items"]
    assert [t["label"] for t in items] == ["Fall 2026-27", "Spring 2025-26", "Fall 2025-26"]
    assert ok(ctx.client.get(f"{API}/terms", headers=a.headers["admin"], params={"academic_year": "2025-26"}))["total"] == 2
    assert ctx.client.get(f"{API}/terms", headers=a.headers["admin"], params={"academic_year": "2025"}).status_code == 422


# ============================================================================ classes
def test_admin_creates_a_class_with_teachers_and_subjects(ctx, a):
    s = basic_structure(ctx, a)
    c = s["class"]
    assert c["class_name"] == "CS-301" and c["section"] == "A" and c["semester"] == 5 and c["status"] == "active"
    assert c["department"]["code"] == "CS" and c["teacher_count"] == 1 and c["subject_count"] == 1 and c["student_count"] == 0
    assert [t["full_name"] for t in c["teachers"]] == ["Meera Nair"] and [x["code"] for x in c["subjects"]] == ["CS301"]
    stored = ctx.repos.memory_db["classes"].docs[ObjectId(c["id"])]
    assert stored["teacher_ids"] == [a.teacher["_id"]] and isinstance(stored["department_id"], ObjectId)  # real references


def test_a_class_needs_an_academic_term_for_its_year(ctx, a):
    dep = department(ctx, a)
    r = klass(ctx, a, dep["id"], status=None)
    assert r.status_code == 422 and field_error(r) == "academic_year" and "Create the term first" in r.json()["error"]["details"][0]["message"]


@pytest.mark.parametrize("who,why", [("student", "is not a teacher"), ("admin", "is not a teacher"), ("inactive", "not an active"),
                                     ("unknown", "not found")])
def test_class_teachers_must_be_active_teacher_accounts(ctx, a, who, why):
    dep = department(ctx, a)
    term(ctx, a)
    ids = {"student": a.student["_id"], "admin": a.admin["_id"], "unknown": ObjectId(),
           "inactive": ctx.make_user(email="old@example.test", role="teacher", status="inactive")["_id"]}
    r = klass(ctx, a, dep["id"], teacher_ids=[str(ids[who])], status=None)
    assert r.status_code == 422 and field_error(r) == "teacher_ids" and why in r.json()["error"]["details"][0]["message"]


def test_class_subjects_and_department_must_be_active(ctx, a):
    dep = department(ctx, a)
    term(ctx, a)
    sub = subject(ctx, a, dep["id"])
    ctx.client.patch(f"{API}/subjects/{sub['id']}", headers=a.headers["admin"], json={"status": "inactive"})
    r = klass(ctx, a, dep["id"], subject_ids=[sub["id"]], status=None)
    assert r.status_code == 422 and field_error(r) == "subject_ids"
    r = klass(ctx, a, dep["id"], subject_ids=[str(ObjectId())], status=None)
    assert r.status_code == 422
    ctx.client.patch(f"{API}/departments/{dep['id']}", headers=a.headers["admin"], json={"status": "inactive"})
    r = klass(ctx, a, dep["id"], status=None)
    assert r.status_code == 422 and field_error(r) == "department_id"


def test_class_name_section_and_year_are_unique_ignoring_case(ctx, a):
    s = basic_structure(ctx, a)
    r = klass(ctx, a, s["department"]["id"], class_name="cs-301", section="a", status=None)
    assert r.status_code == 409 and r.json()["error"]["code"] == "CONFLICT"
    klass(ctx, a, s["department"]["id"], section="B")  # another section is fine


@pytest.mark.parametrize("body", [{"semester": 0}, {"semester": 13}, {"semester": "5"}, {"semester": True}, {"semester": 5.5},
                                  {"section": "A B"}, {"class_name": "!"}, {"teacher_ids": ["bad"]}, {"academic_year": "2025-2026"},
                                  {"teacher_ids": [str(ObjectId()) for _ in range(21)]}, {"status": "inactive"}])
def test_invalid_class_bodies_are_rejected(ctx, a, body):
    dep = department(ctx, a)
    term(ctx, a)
    payload = {"class_name": "CS-301", "section": "A", "department_id": dep["id"], "semester": 5, "academic_year": "2025-26", **body}
    assert ctx.client.post(f"{API}/classes", headers=a.headers["admin"], json=payload).status_code == 422


def test_duplicate_ids_in_a_request_are_collapsed(ctx, a):
    dep = department(ctx, a)
    term(ctx, a)
    tid = str(a.teacher["_id"])
    c = klass(ctx, a, dep["id"], teacher_ids=[tid, tid, tid.upper()])
    assert c["teacher_count"] == 1


def test_teachers_see_only_their_own_classes(ctx, a):
    s = basic_structure(ctx, a)
    other = klass(ctx, a, s["department"]["id"], section="B", teacher_ids=[str(a.other_teacher["_id"])])
    mine = ok(ctx.client.get(f"{API}/classes", headers=a.headers["teacher"]))
    assert mine["total"] == 1 and mine["items"][0]["id"] == s["class"]["id"]
    # trying to widen the scope with teacher_id is ignored for teachers
    widened = ok(ctx.client.get(f"{API}/classes", headers=a.headers["teacher"], params={"teacher_id": str(a.other_teacher["_id"])}))
    assert [c["id"] for c in widened["items"]] == [s["class"]["id"]]
    assert ok(ctx.client.get(f"{API}/classes/{s['class']['id']}", headers=a.headers["teacher"]))["section"] == "A"
    r = ctx.client.get(f"{API}/classes/{other['id']}", headers=a.headers["teacher"])
    assert r.status_code == 404  # same answer as a class that does not exist
    assert ok(ctx.client.get(f"{API}/classes", headers=a.headers["admin"]))["total"] == 2
    assert ok(ctx.client.get(f"{API}/classes", headers=a.headers["admin"], params={"teacher_id": str(a.other_teacher["_id"])}))["total"] == 1


def test_class_write_and_read_access(ctx, a):
    s = basic_structure(ctx, a)
    cid = s["class"]["id"]
    for who in ("teacher", "student"):
        assert ctx.client.patch(f"{API}/classes/{cid}", headers=a.headers[who], json={"semester": 6}).status_code == 403
        assert ctx.client.post(f"{API}/classes", headers=a.headers[who], json={}).status_code in (403, 422)
    assert ctx.client.get(f"{API}/classes", headers=a.headers["student"]).status_code == 403
    assert ctx.client.get(f"{API}/classes/{cid}", headers=a.headers["student"]).status_code == 403
    assert ctx.client.get(f"{API}/classes").status_code == 401


def test_class_update_assignments_and_audit(ctx, a):
    s = basic_structure(ctx, a)
    cid = s["class"]["id"]
    sub2 = subject(ctx, a, s["department"]["id"], code="CS302", name="Operating Systems")
    r = ok(ctx.client.patch(f"{API}/classes/{cid}", headers=a.headers["admin"],
                            json={"teacher_ids": [str(a.other_teacher["_id"])], "subject_ids": [s["subject"]["id"], sub2["id"]], "semester": 6}))
    assert [t["full_name"] for t in r["teachers"]] == ["Rajesh Verma"] and r["subject_count"] == 2 and r["semester"] == 6
    entry = [e for e in ctx.repos.audit.entries if e["action"] == "class.update"][-1]
    assert entry["meta"]["teacher_ids"] == {"added": [str(a.other_teacher["_id"])], "removed": [str(a.teacher["_id"])]}
    assert entry["meta"]["semester"] == {"from": 5, "to": 6}
    # the previous teacher no longer sees it
    assert ok(ctx.client.get(f"{API}/classes", headers=a.headers["teacher"]))["total"] == 0


def test_an_already_assigned_teacher_may_stay_after_deactivation_but_cannot_be_newly_assigned(ctx, a):
    s = basic_structure(ctx, a)
    cid = s["class"]["id"]
    a_doc = ctx.user_doc(a.teacher["_id"])
    a_doc["account_status"] = "inactive"
    r = ctx.client.patch(f"{API}/classes/{cid}", headers=a.headers["admin"],
                         json={"teacher_ids": [str(a.teacher["_id"]), str(a.other_teacher["_id"])]})
    assert r.status_code == 200  # Meera stays (already assigned); Rajesh is newly added and active
    other = klass(ctx, a, s["department"]["id"], section="C")
    r = ctx.client.patch(f"{API}/classes/{other['id']}", headers=a.headers["admin"], json={"teacher_ids": [str(a.teacher["_id"])]})
    assert r.status_code == 422


def test_changing_the_academic_year_needs_a_term_and_uniqueness_is_rechecked(ctx, a):
    s = basic_structure(ctx, a)
    cid = s["class"]["id"]
    r = ctx.client.patch(f"{API}/classes/{cid}", headers=a.headers["admin"], json={"academic_year": "2026-27"})
    assert r.status_code == 422
    term(ctx, a, academic_year="2026-27", start="2026-08-01", end="2026-12-20")
    assert ok(ctx.client.patch(f"{API}/classes/{cid}", headers=a.headers["admin"], json={"academic_year": "2026-27"}))["academic_year"] == "2026-27"
    second = klass(ctx, a, s["department"]["id"], section="A")  # 2025-26 again, so no clash
    r = ctx.client.patch(f"{API}/classes/{second['id']}", headers=a.headers["admin"], json={"academic_year": "2026-27"})
    assert r.status_code == 409


def test_class_filters_and_student_counts(ctx, a):
    s = basic_structure(ctx, a)
    math = department(ctx, a, name="Mathematics", code="MATH")
    m = klass(ctx, a, math["id"], class_name="MA-201", semester=3)
    ctx.repos.students.add(student_code="STU-1", email="s1@example.test")["_id"]
    for i, cid in enumerate([s["class"]["id"], s["class"]["id"], m["id"]]):
        doc = ctx.repos.students.add(student_code=f"STU-{i + 10}", email=f"x{i}@example.test")
        ctx.repos.students.docs[doc["_id"]]["class_id"] = ObjectId(cid)
    ctx.repos.students.docs[doc["_id"]]["status"] = "inactive"  # inactive students are not counted
    listed = {c["class_name"]: c for c in ok(ctx.client.get(f"{API}/classes", headers=a.headers["admin"]))["items"]}
    assert listed["CS-301"]["student_count"] == 2 and listed["MA-201"]["student_count"] == 0
    assert ok(ctx.client.get(f"{API}/classes", headers=a.headers["admin"], params={"department_id": math["id"]}))["total"] == 1
    assert ok(ctx.client.get(f"{API}/classes", headers=a.headers["admin"], params={"semester": 3}))["total"] == 1
    assert ok(ctx.client.get(f"{API}/classes", headers=a.headers["admin"], params={"q": "cs-"}))["total"] == 1
    assert ctx.client.get(f"{API}/classes", headers=a.headers["admin"], params={"semester": 13}).status_code == 422


def test_unknown_or_malformed_class_ids(ctx, a):
    basic_structure(ctx, a)
    for bad in (str(ObjectId()), "nope"):
        assert ctx.client.get(f"{API}/classes/{bad}", headers=a.headers["admin"]).status_code == 404
        assert ctx.client.patch(f"{API}/classes/{bad}", headers=a.headers["admin"], json={"semester": 2}).status_code == 404
