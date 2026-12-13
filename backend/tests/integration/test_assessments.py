"""Assignments with embedded scores, and examination results (Phase 5)."""
from __future__ import annotations

from datetime import timedelta

from bson import ObjectId

from app.services import assignments_service
from tests.records_helpers import API, advance, audit_actions, link_account, new_student, roster, world
from tests.structure_helpers import field_error, ok


def assignment(ctx, w, *, title="Lab 1", deadline="2026-11-25T17:00:00+00:00", max_marks=20, role="teacher", **extra):
    body = {"title": title, "class_id": w["class_a"]["id"], "subject_id": w["s1"]["id"], "maximum_marks": max_marks,
            "deadline": deadline, **extra}
    return ctx.client.post(f"{API}/assignments", headers=w["a"].headers[role], json=body)


def scores(ctx, w, aid, entries, role="teacher"):
    return ctx.client.put(f"{API}/assignments/{aid}/scores", headers=w["a"].headers[role], json={"scores": entries})


# ============================================================================ assignments
def test_create_assignment_derives_the_term_and_validates(ctx):
    w = world(ctx)
    a = ok(assignment(ctx, w), 201)
    assert a["term"]["id"] == w["term"]["id"] and a["status"] == "active" and a["scored"] == 0 and a["avg_pct"] is None
    assert a["created_by"]["full_name"] == "Meera Nair" and "assignment.create" in audit_actions(ctx)
    assert assignment(ctx, w, role="admin").status_code == 403  # recording is for teachers
    assert assignment(ctx, w, role="other_teacher").status_code == 404
    assert assignment(ctx, w, max_marks=0).status_code == 422
    assert assignment(ctx, w, deadline="2026-11-25T17:00:00").status_code == 422  # time zone required
    no_term = assignment(ctx, w, deadline="2027-03-01T17:00:00+00:00")
    assert no_term.status_code == 422 and field_error(no_term) == "deadline"
    wrong = ctx.client.post(f"{API}/assignments", headers=w["a"].headers["teacher"],
                            json={"title": "X1", "class_id": w["class_a"]["id"], "subject_id": str(ObjectId()), "maximum_marks": 5,
                                  "deadline": "2026-11-25T17:00:00+00:00"})
    assert wrong.status_code == 422 and field_error(wrong) == "subject_id"


def test_scores_bounds_membership_and_removal(ctx):
    w = world(ctx)
    s1, s2 = roster(ctx, w, 2)
    stranger = new_student(ctx, w, name="Other Class", class_key="class_b")
    a = ok(assignment(ctx, w), 201)
    too_high = scores(ctx, w, a["id"], [{"student_id": s1["id"], "marks_obtained": 21}])
    assert too_high.status_code == 422 and field_error(too_high) == "scores.0.marks_obtained"
    assert scores(ctx, w, a["id"], [{"student_id": s1["id"], "marks_obtained": -1}]).status_code == 422
    assert scores(ctx, w, a["id"], [{"student_id": stranger["id"], "marks_obtained": 5}]).status_code == 422
    dup = scores(ctx, w, a["id"], [{"student_id": s1["id"], "marks_obtained": 5}, {"student_id": s1["id"], "marks_obtained": 6}])
    assert dup.status_code == 422
    future = scores(ctx, w, a["id"], [{"student_id": s1["id"], "marks_obtained": 5, "submitted_at": "2026-12-01T09:00:00+00:00"}])
    assert future.status_code == 422
    saved = ok(scores(ctx, w, a["id"], [{"student_id": s1["id"], "marks_obtained": 18, "submitted_at": "2026-11-17T09:00:00+00:00"},
                                        {"student_id": s2["id"], "marks_obtained": 10}]))
    assert saved["saved"] == {"added": 2, "changed": 0, "removed": 0} and saved["avg_pct"] == 70.0
    rows = {r["student"]["id"]: r for r in saved["scores"]}
    assert rows[s1["id"]]["pct"] == 90.0 and rows[s1["id"]]["category"] == "Good" and rows[s1["id"]]["late"] is False
    changed = ok(scores(ctx, w, a["id"], [{"student_id": s2["id"], "marks_obtained": 12}, {"student_id": s1["id"], "marks_obtained": None}]))
    assert changed["saved"] == {"added": 0, "changed": 1, "removed": 1} and changed["scored"] == 1
    doc = ctx.repos.memory_db["assignments"].docs[ObjectId(a["id"])]
    assert [(s["student_id"], s["marks_obtained"]) for s in doc["scores"]] == [(ObjectId(s2["id"]), 12)]
    entry = [e for e in ctx.repos.audit.entries if e["action"] == "assignment.scores"][-1]
    assert entry["meta"]["changed"][0]["from"] == 10 and entry["meta"]["removed"][0]["from"] == 18
    # an unchanged save writes nothing
    before = len(ctx.repos.audit.entries)
    ok(scores(ctx, w, a["id"], [{"student_id": s2["id"], "marks_obtained": 12}]))
    assert len(ctx.repos.audit.entries) == before
    assert scores(ctx, w, a["id"], [{"student_id": s2["id"], "marks_obtained": 1}], role="other_teacher").status_code == 404
    assert scores(ctx, w, a["id"], [{"student_id": s2["id"], "marks_obtained": 1}], role="admin").status_code == 403


def test_embedded_scores_are_capped(ctx, monkeypatch):
    w = world(ctx)
    st = roster(ctx, w, 3)
    monkeypatch.setattr(assignments_service, "MAX_SCORES", 2)
    a = ok(assignment(ctx, w), 201)
    r = scores(ctx, w, a["id"], [{"student_id": s["id"], "marks_obtained": 1} for s in st])
    assert r.status_code == 422 and "at most 2" in r.json()["error"]["details"][0]["message"]
    big = ctx.client.put(f"{API}/assignments/{a['id']}/scores", headers=w["a"].headers["teacher"],
                         json={"scores": [{"student_id": str(ObjectId()), "marks_obtained": 1}] * 301})
    assert big.status_code == 422  # request limit is 300 entries


def test_concurrent_score_saves_do_not_overwrite_each_other(ctx):
    w = world(ctx)
    s1, = roster(ctx, w, 1)
    a = ok(assignment(ctx, w), 201)
    svc = ctx.app.state.assignments
    original = svc.repos.assignments.update_where

    async def someone_else_saved_first(query, update):
        ctx.repos.memory_db["assignments"].docs[query["_id"]]["updated_at"] += timedelta(seconds=1)
        return await original(query, update)

    svc.repos.assignments.update_where = someone_else_saved_first
    try:
        r = scores(ctx, w, a["id"], [{"student_id": s1["id"], "marks_obtained": 5}])
    finally:
        svc.repos.assignments.update_where = original
    assert r.status_code == 409


def test_status_is_derived_from_deadline_and_grading(ctx):
    w = world(ctx)
    s1, s2 = roster(ctx, w, 2)
    a = ok(assignment(ctx, w, deadline="2026-11-19T17:00:00+00:00"), 201)
    ok(scores(ctx, w, a["id"], [{"student_id": s1["id"], "marks_obtained": 5}]))
    get = lambda: ok(ctx.client.get(f"{API}/assignments/{a['id']}", headers=w["a"].headers["admin"]))  # noqa: E731
    assert get()["status"] == "active"
    advance(ctx, w, days=2)
    assert get()["status"] == "grading"
    listed = ok(ctx.client.get(f"{API}/assignments", headers=w["a"].headers["teacher"], params={"status": "grading"}))
    assert listed["total"] == 1 and ok(ctx.client.get(f"{API}/assignments", headers=w["a"].headers["teacher"], params={"status": "active"}))["total"] == 0
    ok(scores(ctx, w, a["id"], [{"student_id": s2["id"], "marks_obtained": 7}]))
    assert get()["status"] == "completed"
    # an inactive student does not keep an assignment in grading
    s3 = new_student(ctx, w, name="Late Joiner")
    assert get()["status"] == "grading"
    ctx.client.delete(f"{API}/students/{s3['id']}", headers=w["a"].headers["admin"])
    assert get()["status"] == "completed"


def test_only_the_creator_edits_and_marks_cannot_drop_below_a_score(ctx):
    w = world(ctx)
    s1, = roster(ctx, w, 1)
    a = ok(assignment(ctx, w), 201)
    ok(scores(ctx, w, a["id"], [{"student_id": s1["id"], "marks_obtained": 15}]))
    patch = lambda role, body: ctx.client.patch(f"{API}/assignments/{a['id']}", headers=w["a"].headers[role], json=body)  # noqa: E731
    low = patch("teacher", {"maximum_marks": 10})
    assert low.status_code == 422 and field_error(low) == "maximum_marks"
    edited = ok(patch("teacher", {"title": "Lab 1 (revised)", "maximum_marks": 25, "description": "Graph search"}))
    assert edited["title"] == "Lab 1 (revised)" and edited["maximum_marks"] == 25
    assert patch("admin", {"title": "No"}).status_code == 403
    assert patch("other_teacher", {"title": "No"}).status_code == 404
    assert patch("teacher", {"class_id": w["class_b"]["id"]}).status_code == 422  # class cannot change
    # a second teacher assigned to the class still cannot edit someone else's assignment
    ok(ctx.client.patch(f"{API}/classes/{w['class_a']['id']}", headers=w["a"].headers["admin"],
                        json={"teacher_ids": [str(w["a"].teacher["_id"]), str(w["a"].other_teacher["_id"])]}))
    r = patch("other_teacher", {"title": "No"})
    assert r.status_code == 403
    entry = [e for e in ctx.repos.audit.entries if e["action"] == "assignment.update"][-1]
    assert entry["meta"]["maximum_marks"] == {"from": 20, "to": 25}


def test_student_view_of_assignments(ctx):
    w = world(ctx)
    s, = roster(ctx, w, 1)
    link_account(ctx, s, w["a"].student)
    graded = ok(assignment(ctx, w, title="Graded", deadline="2026-11-10T17:00:00+00:00"), 201)
    late = ok(assignment(ctx, w, title="Late", deadline="2026-11-11T17:00:00+00:00"), 201)
    ok(assignment(ctx, w, title="Missing", deadline="2026-11-12T17:00:00+00:00"), 201)
    ok(assignment(ctx, w, title="Open", deadline="2026-11-30T17:00:00+00:00"), 201)
    ok(assignment(ctx, w, title="Before enrolment", deadline="2026-07-30T17:00:00+00:00", term_id=w["term"]["id"]), 201)
    ok(scores(ctx, w, graded["id"], [{"student_id": s["id"], "marks_obtained": 16, "submitted_at": "2026-11-10T09:00:00+00:00"}]))
    ok(scores(ctx, w, late["id"], [{"student_id": s["id"], "marks_obtained": 10, "submitted_at": "2026-11-12T09:00:00+00:00"}]))
    mine = ok(ctx.client.get(f"{API}/assignments/student/me", headers=w["a"].headers["student"]))
    states = {i["title"]: i["state"] for i in mine["items"]}
    assert states == {"Graded": "graded", "Late": "late", "Missing": "missing", "Open": "open"}
    assert mine["average_pct"] == 65.0
    assert ctx.client.get(f"{API}/assignments", headers=w["a"].headers["student"]).status_code == 403
    assert ctx.client.get(f"{API}/assignments/{graded['id']}", headers=w["a"].headers["student"]).status_code == 403
    assert ctx.client.get(f"{API}/assignments/student/{s['id']}", headers=w["a"].headers["other_teacher"]).status_code == 404


# ============================================================================ examinations
def session(ctx, w, records, *, exam_type="midterm", title="Midterm", day="2026-11-10", total=50, role="teacher", subject="s1", **extra):
    body = {"class_id": w["class_a"]["id"], "subject_id": w[subject]["id"], "term_id": w["term"]["id"], "exam_type": exam_type,
            "exam_title": title, "exam_date": day, "total_marks": total, "records": records, **extra}
    return ctx.client.post(f"{API}/academic-records", headers=w["a"].headers[role], json=body)


def test_exam_session_shares_one_group_id_and_validates(ctx):
    w = world(ctx)
    s1, s2, s3 = roster(ctx, w, 3)
    created = ok(session(ctx, w, [{"student_id": s1["id"], "marks_obtained": 45}, {"student_id": s2["id"], "marks_obtained": 20}]), 201)
    gid = created["exam_group_id"]
    assert created["saved"] == 2 and created["status"] == "grading" and created["recorded"] == 2 and created["roster_size"] == 3
    assert created["avg_pct"] == 65.0
    docs = list(ctx.repos.memory_db["academic_records"].docs.values())
    assert {d["exam_group_id"] for d in docs} == {gid} and {d["semester"] for d in docs} == {5} and {d["academic_year"] for d in docs} == {"2026-27"}
    results = {r["student"]["id"]: r for r in created["results"]}
    assert results[s3["id"]]["marks_obtained"] is None and results[s1["id"]]["category"] == "Good"
    assert session(ctx, w, [{"student_id": s1["id"], "marks_obtained": 51}]).status_code == 422
    assert session(ctx, w, [{"student_id": s1["id"], "marks_obtained": 1}], day="2026-11-25").status_code == 422  # future
    outside = session(ctx, w, [{"student_id": s1["id"], "marks_obtained": 1}], day="2026-07-01")
    assert outside.status_code == 422 and field_error(outside) == "exam_date"
    ok(session(ctx, w, [{"student_id": s1["id"], "marks_obtained": 1}], exam_type="previous", title="Semester 4 final", day="2026-05-20"), 201)
    assert session(ctx, w, [{"student_id": s1["id"], "marks_obtained": 1}], exam_type="oral").status_code == 422
    assert session(ctx, w, [{"student_id": s1["id"], "marks_obtained": 1}], role="admin").status_code == 403
    assert session(ctx, w, [{"student_id": s1["id"], "marks_obtained": 1}], role="other_teacher").status_code == 404
    assert "exam.create" in audit_actions(ctx)


def test_adding_results_later_and_corrections_are_audited(ctx):
    w = world(ctx)
    s1, s2 = roster(ctx, w, 2)
    gid = ok(session(ctx, w, [{"student_id": s1["id"], "marks_obtained": 30}]), 201)["exam_group_id"]
    put = lambda records, role="teacher": ctx.client.put(f"{API}/academic-records/exams/{gid}/records",  # noqa: E731
                                                          headers=w["a"].headers[role], json={"records": records})
    r = ok(put([{"student_id": s1["id"], "marks_obtained": 32}, {"student_id": s2["id"], "marks_obtained": 40}]))
    assert r["saved"] == {"added": 1, "corrected": 1} and r["status"] == "completed" and r["avg_pct"] == 72.0
    assert len(ctx.repos.memory_db["academic_records"].docs) == 2  # no duplicates
    correction = [e for e in ctx.repos.audit.entries if e["action"] == "academic_record.correct"][-1]
    assert correction["meta"]["marks_obtained"] == {"from": 30, "to": 32}
    assert "exam.results_added" in audit_actions(ctx)
    assert put([{"student_id": s1["id"], "marks_obtained": 1}], role="other_teacher").status_code == 404
    record_id = next(x["record_id"] for x in r["results"] if x["student"]["id"] == s2["id"])
    fixed = ok(ctx.client.patch(f"{API}/academic-records/{record_id}", headers=w["a"].headers["admin"],
                                json={"marks_obtained": 41, "reason": "Re-marked question 3"}))
    assert fixed["marks_obtained"] == 41 and fixed["corrected_at"] is not None
    last = [e for e in ctx.repos.audit.entries if e["action"] == "academic_record.correct"][-1]
    assert last["meta"]["reason"] == "Re-marked question 3" and last["actor_id"] == w["a"].admin["_id"]
    assert ctx.client.patch(f"{API}/academic-records/{record_id}", headers=w["a"].headers["admin"], json={"marks_obtained": 51}).status_code == 422
    assert ctx.client.patch(f"{API}/academic-records/{record_id}", headers=w["a"].headers["other_teacher"], json={"marks_obtained": 1}).status_code == 404
    assert ctx.client.patch(f"{API}/academic-records/{record_id}", headers=w["a"].headers["student"], json={"marks_obtained": 1}).status_code == 403


def test_exam_sessions_list_records_and_student_results(ctx):
    w = world(ctx)
    s1, s2 = roster(ctx, w, 2)
    ok(session(ctx, w, [{"student_id": s1["id"], "marks_obtained": 8}, {"student_id": s2["id"], "marks_obtained": 6}],
               exam_type="quiz", title="Quiz 1", day="2026-10-01", total=10), 201)
    ok(session(ctx, w, [{"student_id": s1["id"], "marks_obtained": 70}], exam_type="final", title="Final", day="2026-11-17", total=100,
               subject="s2"), 201)
    h = w["a"].headers
    sessions = ok(ctx.client.get(f"{API}/academic-records/exams", headers=h["teacher"]))
    assert [x["exam_title"] for x in sessions["items"]] == ["Final", "Quiz 1"]  # newest first
    assert sessions["items"][1]["avg_pct"] == 70.0 and sessions["items"][1]["status"] == "completed"
    assert ok(ctx.client.get(f"{API}/academic-records/exams", headers=h["teacher"], params={"exam_type": "quiz"}))["total"] == 1
    assert ok(ctx.client.get(f"{API}/academic-records/exams", headers=h["other_teacher"]))["total"] == 0
    assert ok(ctx.client.get(f"{API}/academic-records", headers=h["admin"], params={"subject_id": w["s1"]["id"]}))["total"] == 2
    gid = sessions["items"][0]["exam_group_id"]
    assert ctx.client.get(f"{API}/academic-records/exams/{gid}", headers=h["other_teacher"]).status_code == 404
    assert ctx.client.get(f"{API}/academic-records/exams/unknown", headers=h["admin"]).status_code == 404
    link_account(ctx, s1, w["a"].student)
    mine = ok(ctx.client.get(f"{API}/academic-records/student/me", headers=h["student"]))
    assert mine["total"] == 2 and mine["average_pct"] == 75.0 and mine["category"] == "Good"
    assert ctx.client.get(f"{API}/academic-records/student/{s2['id']}", headers=h["student"]).status_code == 404
    assert ctx.client.get(f"{API}/academic-records/exams", headers=h["student"]).status_code == 403
