"""Students: directory, enrollment, profile, history, rosters and their permissions (Phase 5)."""
from __future__ import annotations

from bson import ObjectId

from tests.records_helpers import API, audit_actions, link_account, new_student, roster, world
from tests.structure_helpers import field_error, ok


# ============================================================================ create
def test_admin_creates_a_student_with_a_generated_id_and_derived_department(ctx):
    w = world(ctx)
    s = new_student(ctx, w, name="Aarav Sharma", email="  Aarav@Student.TEST ")
    assert s["student_code"] == "STU-2026-0001"
    assert s["email"] == "aarav@student.test"
    assert s["department"]["id"] == w["department"]["id"]
    assert s["class"]["id"] == w["class_a"]["id"] and s["semester"] == 5  # defaults to the class's semester
    assert s["status"] == "active" and s["account_linked"] is False
    second = new_student(ctx, w, name="Maya Patel")
    assert second["student_code"] == "STU-2026-0002"
    older = new_student(ctx, w, name="Liam Chen", enrollment="2025-08-01")
    assert older["student_code"] == "STU-2025-0001"  # the year comes from the enrollment date
    assert audit_actions(ctx).count("student.create") == 3
    stored = ctx.repos.memory_db["students"].docs[ObjectId(s["id"])]
    assert stored["user_id"] is None and stored["created_by"] == w["a"].admin["_id"]


def test_student_code_is_never_taken_from_the_client(ctx):
    w = world(ctx)
    body = {"full_name": "X Y", "email": "x@student.test", "class_id": w["class_a"]["id"], "program": "P",
            "enrollment_date": "2026-08-01", "student_code": "STU-1999-0001"}
    r = ctx.client.post(f"{API}/students", headers=w["a"].headers["admin"], json=body)
    assert r.status_code == 422


def test_creation_validation(ctx):
    w = world(ctx)
    h = w["a"].headers["admin"]
    base = {"full_name": "Ok Name", "email": "ok@student.test", "class_id": w["class_a"]["id"], "program": "B.Tech", "enrollment_date": "2026-08-01"}
    future = ctx.client.post(f"{API}/students", headers=h, json={**base, "enrollment_date": "2027-02-01"})
    assert future.status_code == 422 and field_error(future) == "enrollment_date"
    bad_email = ctx.client.post(f"{API}/students", headers=h, json={**base, "email": "nope"})
    assert bad_email.status_code == 422
    bad_sem = ctx.client.post(f"{API}/students", headers=h, json={**base, "semester": 13})
    assert bad_sem.status_code == 422
    no_class = ctx.client.post(f"{API}/students", headers=h, json={**base, "class_id": str(ObjectId())})
    assert no_class.status_code == 422 and field_error(no_class) == "class_id"
    staff = ctx.client.post(f"{API}/students", headers=h, json={**base, "email": "teacher@example.test"})
    assert staff.status_code == 409 and field_error(staff) == "email"
    ok(ctx.client.post(f"{API}/students", headers=h, json=base), 201)
    dup = ctx.client.post(f"{API}/students", headers=h, json={**base, "full_name": "Other"})
    assert dup.status_code == 409 and field_error(dup) == "email"
    ok(ctx.client.patch(f"{API}/classes/{w['class_b']['id']}", headers=h, json={"status": "inactive"}))
    inactive = ctx.client.post(f"{API}/students", headers=h, json={**base, "email": "z@student.test", "class_id": w["class_b"]["id"]})
    assert inactive.status_code == 422 and "inactive" in inactive.json()["error"]["details"][0]["message"]


def test_teacher_creates_students_only_in_their_own_classes(ctx):
    w = world(ctx)
    mine = new_student(ctx, w, name="Mine One", as_role="teacher")
    assert mine["class"]["id"] == w["class_a"]["id"]
    body = {"full_name": "Not Mine", "email": "nm@student.test", "class_id": w["class_b"]["id"], "program": "P", "enrollment_date": "2026-08-01"}
    r = ctx.client.post(f"{API}/students", headers=w["a"].headers["teacher"], json=body)
    assert r.status_code == 422 and field_error(r) == "class_id"
    assert ctx.client.post(f"{API}/students", headers=w["a"].headers["student"], json=body).status_code == 403
    assert ctx.client.post(f"{API}/students", json=body).status_code == 401


# ============================================================================ directory
def test_directory_search_filters_scope_and_pagination(ctx):
    w = world(ctx)
    a_students = roster(ctx, w, 3, "class_a")
    roster(ctx, w, 2, "class_b")
    h = w["a"].headers
    everything = ok(ctx.client.get(f"{API}/students", headers=h["admin"]))
    assert everything["total"] == 5 and everything["metrics_term"]["label"] == "Fall 2026-27"
    mine = ok(ctx.client.get(f"{API}/students", headers=h["teacher"]))
    assert mine["total"] == 3 and {s["id"] for s in mine["items"]} == {s["id"] for s in a_students}
    # a teacher asking for another teacher's class gets nothing, not an error that reveals it
    assert ok(ctx.client.get(f"{API}/students", headers=h["teacher"], params={"class_id": w["class_b"]["id"]}))["total"] == 0
    assert ok(ctx.client.get(f"{API}/students", headers=h["admin"], params={"class_id": w["class_b"]["id"]}))["total"] == 2
    assert ok(ctx.client.get(f"{API}/students", headers=h["admin"], params={"q": a_students[0]["student_code"]}))["total"] == 1
    assert ok(ctx.client.get(f"{API}/students", headers=h["admin"], params={"q": "STUDENT ab"}))["total"] == 1  # case-insensitive name
    assert ok(ctx.client.get(f"{API}/students", headers=h["admin"], params={"q": ".*"}))["total"] == 0  # not a regex
    assert ok(ctx.client.get(f"{API}/students", headers=h["admin"], params={"semester": 4}))["total"] == 0
    assert ok(ctx.client.get(f"{API}/students", headers=h["admin"], params={"department_id": w["department"]["id"]}))["total"] == 5
    page1 = ok(ctx.client.get(f"{API}/students", headers=h["admin"], params={"page_size": 2, "page": 1}))
    page3 = ok(ctx.client.get(f"{API}/students", headers=h["admin"], params={"page_size": 2, "page": 3}))
    beyond = ok(ctx.client.get(f"{API}/students", headers=h["admin"], params={"page_size": 2, "page": 4}))
    assert len(page1["items"]) == 2 and len(page3["items"]) == 1 and beyond["items"] == [] and beyond["total"] == 5
    assert ctx.client.get(f"{API}/students", headers=h["admin"], params={"page_size": 101}).status_code == 422
    assert ctx.client.get(f"{API}/students", headers=h["admin"], params={"page": 0}).status_code == 422
    assert ctx.client.get(f"{API}/students", headers=h["student"]).status_code == 403


def test_directory_figures_and_performance_filter(ctx):
    w = world(ctx)
    good, weak, empty = roster(ctx, w, 3)
    h = w["a"].headers["teacher"]
    sheet = {"class_id": w["class_a"]["id"], "subject_id": w["s1"]["id"], "date": "2026-11-16",
             "records": [{"student_id": good["id"], "status": "present"}, {"student_id": weak["id"], "status": "absent"}]}
    ok(ctx.client.post(f"{API}/attendance", headers=h, json=sheet))
    exam = {"class_id": w["class_a"]["id"], "subject_id": w["s1"]["id"], "term_id": w["term"]["id"], "exam_type": "quiz",
            "exam_title": "Quiz 1", "exam_date": "2026-11-10", "total_marks": 20,
            "records": [{"student_id": good["id"], "marks_obtained": 18}, {"student_id": weak["id"], "marks_obtained": 7}]}
    ok(ctx.client.post(f"{API}/academic-records", headers=h, json=exam), 201)
    rows = {r["id"]: r for r in ok(ctx.client.get(f"{API}/students", headers=h))["items"]}
    assert (rows[good["id"]]["avg_marks"], rows[good["id"]]["attendance_pct"], rows[good["id"]]["performance_status"]) == (90.0, 100.0, "Good")
    assert (rows[weak["id"]]["avg_marks"], rows[weak["id"]]["attendance_pct"], rows[weak["id"]]["performance_status"]) == (35.0, 0.0, "At Risk")
    assert (rows[empty["id"]]["avg_marks"], rows[empty["id"]]["attendance_pct"], rows[empty["id"]]["performance_status"]) == (None, None, None)
    at_risk = ok(ctx.client.get(f"{API}/students", headers=h, params={"performance": "At Risk"}))
    assert [r["id"] for r in at_risk["items"]] == [weak["id"]] and at_risk["total"] == 1


# ============================================================================ profile and access
def test_profile_access_rules(ctx):
    w = world(ctx)
    mine = new_student(ctx, w, name="Mine One")
    theirs = new_student(ctx, w, name="Theirs One", class_key="class_b")
    h = w["a"].headers
    assert ok(ctx.client.get(f"{API}/students/{mine['id']}", headers=h["teacher"]))["student_code"] == mine["student_code"]
    assert ctx.client.get(f"{API}/students/{theirs['id']}", headers=h["teacher"]).status_code == 404  # not 403: no probing
    assert ctx.client.get(f"{API}/students/{theirs['id']}", headers=h["admin"]).status_code == 200
    assert ctx.client.get(f"{API}/students/not-an-id", headers=h["admin"]).status_code == 404
    # the student account sees only its own record, through `me` or its own id
    assert ctx.client.get(f"{API}/students/me", headers=h["student"]).status_code == 404  # not linked yet
    link_account(ctx, mine, w["a"].student)
    me = ok(ctx.client.get(f"{API}/students/me", headers=h["student"]))
    assert me["id"] == mine["id"] and me["account_linked"] is True
    assert ctx.client.get(f"{API}/students/{mine['id']}", headers=h["student"]).status_code == 200
    assert ctx.client.get(f"{API}/students/{theirs['id']}", headers=h["student"]).status_code == 404
    assert ctx.client.get(f"{API}/students/me", headers=h["teacher"]).status_code == 404


def test_profile_kpis_and_indicators(ctx):
    w = world(ctx)
    s, other = roster(ctx, w, 2)
    h = w["a"].headers["teacher"]
    for day, status in (("2026-11-02", "present"), ("2026-11-03", "present"), ("2026-11-04", "absent"), ("2026-11-05", "leave")):
        ok(ctx.client.post(f"{API}/attendance", headers=h, json={"class_id": w["class_a"]["id"], "subject_id": w["s1"]["id"], "date": day,
                                                                "records": [{"student_id": s["id"], "status": status}]}))
    exam = {"class_id": w["class_a"]["id"], "subject_id": w["s1"]["id"], "term_id": w["term"]["id"], "exam_type": "midterm",
            "exam_title": "Midterm", "exam_date": "2026-10-20", "total_marks": 50, "records": [{"student_id": s["id"], "marks_obtained": 30}]}
    ok(ctx.client.post(f"{API}/academic-records", headers=h, json=exam), 201)
    a1 = ok(ctx.client.post(f"{API}/assignments", headers=h, json={"title": "Lab 1", "class_id": w["class_a"]["id"], "subject_id": w["s1"]["id"],
                                                                  "maximum_marks": 10, "deadline": "2026-11-01T17:00:00+00:00"}), 201)
    ok(ctx.client.post(f"{API}/assignments", headers=h, json={"title": "Lab 2", "class_id": w["class_a"]["id"], "subject_id": w["s1"]["id"],
                                                             "maximum_marks": 10, "deadline": "2026-11-10T17:00:00+00:00"}), 201)
    ok(ctx.client.put(f"{API}/assignments/{a1['id']}/scores", headers=h,
                      json={"scores": [{"student_id": s["id"], "marks_obtained": 8, "submitted_at": "2026-11-02T09:00:00+00:00"}]}))
    p = ok(ctx.client.get(f"{API}/students/{s['id']}", headers=h))
    att = p["kpis"]["attendance"]
    assert (att["held"], att["attended"], att["leave"], att["pct"], att["threshold"], att["below_threshold"]) == (4, 2, 1, 50.0, 75.0, True)
    assert p["kpis"]["exams"] == {"avg_pct": 60.0, "results": 1, "category": "Average"}
    assert p["kpis"]["assignments"] == {"due": 2, "scored": 1, "missing": 1, "late": 1, "on_time": 0, "completion_pct": 50.0, "avg_pct": 80.0}
    status = {i["key"]: i["status"] for i in p["indicators"]}
    assert status == {"attendance": "watch", "exams": "on_track", "assignments": "watch"}
    assert p["prediction"]["status"] == "pending"
    blank = ok(ctx.client.get(f"{API}/students/{other['id']}", headers=h))
    assert {i["key"]: i["status"] for i in blank["indicators"]} == {"attendance": "no_data", "exams": "no_data", "assignments": "watch"}
    assert blank["kpis"]["attendance"]["pct"] is None and blank["kpis"]["exams"]["avg_pct"] is None
    assert blank["kpis"]["assignments"]["missing"] == 2  # both deadlines passed, nothing graded


# ============================================================================ update, enrollment, deactivate
def test_update_rules_and_audit(ctx):
    w = world(ctx)
    s = new_student(ctx, w, name="Move Me")
    h = w["a"].headers
    moved = ok(ctx.client.patch(f"{API}/students/{s['id']}", headers=h["admin"], json={"class_id": w["class_b"]["id"], "phone": "+91 99"}))
    assert moved["class"]["id"] == w["class_b"]["id"] and moved["phone"] == "+91 99"
    entry = [e for e in ctx.repos.audit.entries if e["action"] == "student.update"][-1]
    assert set(entry["meta"]) >= {"class_id", "phone"} and entry["meta"]["class_id"]["to"] == w["class_b"]["id"]
    # the teacher of class A no longer sees the student
    assert ctx.client.get(f"{API}/students/{s['id']}", headers=h["teacher"]).status_code == 404
    assert ctx.client.patch(f"{API}/students/{s['id']}", headers=h["teacher"], json={"full_name": "X Y"}).status_code == 404
    # the new teacher may edit, but not move the student into a class they do not teach, nor change the status
    other = h["other_teacher"]
    assert ok(ctx.client.patch(f"{API}/students/{s['id']}", headers=other, json={"full_name": "Moved Student"}))["full_name"] == "Moved Student"
    r = ctx.client.patch(f"{API}/students/{s['id']}", headers=other, json={"class_id": w["class_a"]["id"]})
    assert r.status_code == 422 and field_error(r) == "class_id"
    assert ctx.client.patch(f"{API}/students/{s['id']}", headers=other, json={"status": "inactive"}).status_code == 403
    # email is editable until an account is linked
    assert ok(ctx.client.patch(f"{API}/students/{s['id']}", headers=h["admin"], json={"email": "new@student.test"}))["email"] == "new@student.test"
    link_account(ctx, s, w["a"].student)
    locked = ctx.client.patch(f"{API}/students/{s['id']}", headers=h["admin"], json={"email": "again@student.test"})
    assert locked.status_code == 422 and field_error(locked) == "email"
    # no-op update writes no audit entry
    before = len(ctx.repos.audit.entries)
    ok(ctx.client.patch(f"{API}/students/{s['id']}", headers=h["admin"], json={"full_name": "Moved Student"}))
    assert len(ctx.repos.audit.entries) == before
    assert ctx.client.patch(f"{API}/students/{s['id']}", headers=h["admin"], json={"student_code": "STU-1-1"}).status_code == 422


def test_deactivate_is_admin_only_and_keeps_records(ctx):
    w = world(ctx)
    s = new_student(ctx, w)
    h = w["a"].headers
    ok(ctx.client.post(f"{API}/attendance", headers=h["teacher"], json={"class_id": w["class_a"]["id"], "subject_id": w["s1"]["id"],
                                                                       "date": "2026-11-16", "records": [{"student_id": s["id"], "status": "present"}]}))
    assert ctx.client.delete(f"{API}/students/{s['id']}", headers=h["teacher"]).status_code == 403
    assert ctx.client.delete(f"{API}/students/{s['id']}", headers=h["admin"]).status_code == 204
    assert ok(ctx.client.get(f"{API}/students/{s['id']}", headers=h["admin"]))["status"] == "inactive"
    assert ctx.repos.memory_db["attendance"].docs  # nothing deleted
    assert "student.deactivate" in audit_actions(ctx)
    assert ok(ctx.client.patch(f"{API}/students/{s['id']}", headers=h["admin"], json={"status": "active"}))["status"] == "active"
    assert "student.reactivate" in audit_actions(ctx)
    # an inactive student cannot be marked
    ctx.client.delete(f"{API}/students/{s['id']}", headers=h["admin"])
    r = ctx.client.post(f"{API}/attendance", headers=h["teacher"], json={"class_id": w["class_a"]["id"], "subject_id": w["s1"]["id"],
                                                                         "date": "2026-11-17", "records": [{"student_id": s["id"], "status": "present"}]})
    assert r.status_code == 422


# ============================================================================ roster
def test_class_roster_with_attendance_for_a_subject(ctx):
    w = world(ctx)
    s1, s2 = roster(ctx, w, 2)
    h = w["a"].headers
    for day, a_status in (("2026-11-16", "present"), ("2026-11-17", "absent")):
        ok(ctx.client.post(f"{API}/attendance", headers=h["teacher"], json={"class_id": w["class_a"]["id"], "subject_id": w["s1"]["id"], "date": day,
                                                                           "records": [{"student_id": s1["id"], "status": a_status},
                                                                                       {"student_id": s2["id"], "status": "present"}]}))
    ok(ctx.client.post(f"{API}/attendance", headers=h["teacher"], json={"class_id": w["class_a"]["id"], "subject_id": w["s2"]["id"], "date": "2026-11-16",
                                                                       "records": [{"student_id": s1["id"], "status": "present"}]}))
    r = ok(ctx.client.get(f"{API}/classes/{w['class_a']['id']}/students", headers=h["teacher"], params={"subject_id": w["s1"]["id"]}))
    rows = {i["id"]: i for i in r["items"]}
    assert r["total"] == 2 and rows[s1["id"]]["attendance_pct"] == 50.0 and rows[s1["id"]]["below_threshold"] is True
    assert rows[s2["id"]]["attendance_pct"] == 100.0
    whole = {i["id"]: i for i in ok(ctx.client.get(f"{API}/classes/{w['class_a']['id']}/students", headers=h["admin"]))["items"]}
    assert whole[s1["id"]]["attendance"]["held"] == 3 and whole[s1["id"]]["attendance_pct"] == 66.7
    assert ctx.client.get(f"{API}/classes/{w['class_a']['id']}/students", headers=h["other_teacher"]).status_code == 404
    assert ctx.client.get(f"{API}/classes/{w['class_a']['id']}/students", headers=h["student"]).status_code == 403
    bad = ctx.client.get(f"{API}/classes/{w['class_b']['id']}/students", headers=h["admin"], params={"subject_id": w["s2"]["id"]})
    assert bad.status_code == 422
    # class list counts follow enrollment
    listed = {c["id"]: c for c in ok(ctx.client.get(f"{API}/classes", headers=h["admin"]))["items"]}
    assert listed[w["class_a"]["id"]]["student_count"] == 2 and listed[w["class_b"]["id"]]["student_count"] == 0


# ============================================================================ history
def test_academic_history_groups_by_term_and_subject(ctx):
    w = world(ctx)
    s = new_student(ctx, w)
    h = w["a"].headers["teacher"]
    for subject_key, marks in (("s1", 40), ("s1", 30), ("s2", 15)):
        exam = {"class_id": w["class_a"]["id"], "subject_id": w[subject_key]["id"], "term_id": w["term"]["id"], "exam_type": "quiz",
                "exam_title": f"Quiz {marks}", "exam_date": "2026-11-02", "total_marks": 50, "records": [{"student_id": s["id"], "marks_obtained": marks}]}
        ok(ctx.client.post(f"{API}/academic-records", headers=h, json=exam), 201)
    ok(ctx.client.post(f"{API}/attendance", headers=h, json={"class_id": w["class_a"]["id"], "subject_id": w["s1"]["id"], "date": "2026-11-16",
                                                            "records": [{"student_id": s["id"], "status": "present"}]}))
    history = ok(ctx.client.get(f"{API}/students/{s['id']}/history", headers=h))
    assert len(history["terms"]) == 1
    t = history["terms"][0]
    assert t["term"]["label"] == "Fall 2026-27" and t["class"]["id"] == w["class_a"]["id"] and t["semester"] == 5
    assert t["exam_avg"] == 56.7 and t["attendance"]["pct"] == 100.0 and t["category"] == "Average"
    by_code = {r["subject"]["code"]: r for r in t["subjects"]}
    assert (by_code["CS301"]["exam_avg"], by_code["CS301"]["exam_count"]) == (70.0, 2)
    assert (by_code["CS302"]["exam_avg"], by_code["CS302"]["category"]) == (30.0, "At Risk")
    link_account(ctx, s, w["a"].student)
    assert ok(ctx.client.get(f"{API}/students/me/history", headers=w["a"].headers["student"]))["student"]["id"] == s["id"]
    assert ctx.client.get(f"{API}/students/{s['id']}/history", headers=w["a"].headers["other_teacher"]).status_code == 404


# ============================================================================ D-01 still works with Phase 5 records
def test_a_student_created_here_can_register_and_link_their_account(ctx):
    w = world(ctx)
    s = new_student(ctx, w, name="Reg Ister", email="reg@student.test")
    r = ctx.client.post(f"{API}/auth/register", json={"student_code": s["student_code"], "email": "reg@student.test", "password": "Sup3rSecret1"})
    assert r.status_code == 202
    token = ctx.email.last_token()
    assert ctx.client.post(f"{API}/auth/verify-email", json={"token": token, "password": "Sup3rSecret1"}).status_code == 204
    login = ok(ctx.client.post(f"{API}/auth/login", json={"email": "reg@student.test", "password": "Sup3rSecret1"}))
    me = ok(ctx.client.get(f"{API}/students/me", headers=ctx.bearer(login["access_token"])))
    assert me["id"] == s["id"] and me["account_linked"] is True
