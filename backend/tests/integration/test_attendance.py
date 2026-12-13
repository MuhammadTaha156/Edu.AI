"""Attendance: percentage rules, sheet saving (upsert), validation, summaries and scope (Phase 5)."""
from __future__ import annotations

from datetime import date, datetime, timezone

import pytest

from app.services.metrics import attendance_pct, attendance_summary, latest_today
from tests.records_helpers import API, audit_actions, link_account, new_student, roster, world
from tests.structure_helpers import field_error, ok


# ============================================================================ the formula (hand-calculated cases)
@pytest.mark.parametrize("present,absent,leave,expected", [
    (10, 0, 0, 100.0),   # all present
    (0, 4, 0, 0.0),      # all absent
    (3, 1, 0, 75.0),     # mixed
    (3, 0, 1, 75.0),     # leave counts as held, not attended (D-05)
    (2, 1, 1, 50.0),
    (1, 2, 0, 33.3),     # rounded to one decimal
    (2, 1, 0, 66.7),
    (0, 0, 0, None),     # no classes held: undefined, never 0 % or 100 %
])
def test_attendance_percentage(present, absent, leave, expected):
    assert attendance_pct(present, absent, leave) == expected


def test_summary_shape():
    assert attendance_summary({"present": 3, "leave": 1}) == {"held": 4, "attended": 3, "present": 3, "absent": 0, "leave": 1, "pct": 75.0}


def test_future_means_after_today_everywhere():
    now = datetime(2026, 11, 18, 23, 0, tzinfo=timezone.utc)  # already the 19th east of UTC+1
    assert latest_today(now) == date(2026, 11, 19)


# ============================================================================ saving
def sheet(w, students, statuses, day="2026-11-16", subject="s1", cls="class_a"):
    return {"class_id": w[cls]["id"], "subject_id": w[subject]["id"], "date": day,
            "records": [{"student_id": s["id"], "status": st} for s, st in zip(students, statuses)]}


def test_save_and_resave_replaces_instead_of_duplicating(ctx):
    w = world(ctx)
    st = roster(ctx, w, 3)
    h = w["a"].headers["teacher"]
    first = ok(ctx.client.post(f"{API}/attendance", headers=h, json=sheet(w, st, ["present", "absent", "leave"])))
    assert (first["saved"], first["created"], first["changed"]) == (3, 3, 0)
    assert first["summary"] == {"held": 3, "attended": 1, "present": 1, "absent": 1, "leave": 1, "pct": 33.3}
    assert first["term"]["label"] == "Fall 2026-27"
    again = ok(ctx.client.post(f"{API}/attendance", headers=h, json=sheet(w, st, ["present", "present", "leave"])))
    assert (again["created"], again["changed"], again["unchanged"]) == (0, 1, 2)
    docs = list(ctx.repos.memory_db["attendance"].docs.values())
    assert len(docs) == 3  # one record per student, subject and day
    assert {d["status"] for d in docs if str(d["student_id"]) == st[1]["id"]} == {"present"}
    assert all(d["term_id"] is not None and d["recorded_by"] == w["a"].teacher["_id"] for d in docs)
    # another subject on the same day is a separate record
    ok(ctx.client.post(f"{API}/attendance", headers=h, json=sheet(w, st[:1], ["absent"], subject="s2")))
    assert len(ctx.repos.memory_db["attendance"].docs) == 4
    entries = [e for e in ctx.repos.audit.entries if e["action"] == "attendance.save"]
    assert len(entries) == 3 and entries[1]["meta"]["changed"] == 1 and entries[0]["meta"]["students"] == 3
    # calendar dates are stored as ISO text: BSON has no date-only type (a real MongoDB refused the entry before)
    assert entries[0]["meta"]["date"] == "2026-11-16"


def test_sheet_validation(ctx):
    w = world(ctx)
    st = roster(ctx, w, 2)
    other = new_student(ctx, w, name="Other Class", class_key="class_b")
    h = w["a"].headers["teacher"]
    post = lambda body: ctx.client.post(f"{API}/attendance", headers=h, json=body)  # noqa: E731
    future = post(sheet(w, st, ["present", "present"], day="2026-11-21"))
    assert future.status_code == 422 and field_error(future) == "date"
    outside = post(sheet(w, st, ["present", "present"], day="2026-07-15"))
    assert outside.status_code == 422 and "No academic term" in outside.json()["error"]["details"][0]["message"]
    stranger = post({**sheet(w, st, ["present", "present"]), "records": [{"student_id": other["id"], "status": "present"}]})
    assert stranger.status_code == 422 and field_error(stranger) == "records.0.student_id"
    twice = post({**sheet(w, st, ["present"]), "records": [{"student_id": st[0]["id"], "status": "present"}] * 2})
    assert twice.status_code == 422
    assert post({**sheet(w, st, ["late", "present"])}).status_code == 422  # unknown status
    assert post({**sheet(w, st, [])}).status_code == 422  # empty sheet
    wrong_subject = post(sheet(w, st, ["present", "present"], subject="s2", cls="class_b"))
    assert wrong_subject.status_code == 404  # not this teacher's class
    assert not ctx.repos.memory_db["attendance"].docs


def test_only_an_assigned_teacher_records(ctx):
    w = world(ctx)
    st = roster(ctx, w, 1)
    h = w["a"].headers
    body = sheet(w, st, ["present"])
    assert ctx.client.post(f"{API}/attendance", headers=h["admin"], json=body).status_code == 403
    assert ctx.client.post(f"{API}/attendance", headers=h["other_teacher"], json=body).status_code == 404
    assert ctx.client.post(f"{API}/attendance", headers=h["student"], json=body).status_code == 403
    assert ctx.client.post(f"{API}/attendance", json=body).status_code == 401
    ok(ctx.client.post(f"{API}/attendance", headers=h["teacher"], json=body))


def test_a_class_in_another_academic_year_cannot_use_this_term(ctx):
    w = world(ctx)
    from tests.structure_helpers import klass, term

    term(ctx, w["a"], academic_year="2025-26", term_name="Spring", start="2026-01-05", end="2026-05-30")
    old = klass(ctx, w["a"], w["department"]["id"], class_name="OLD", section="A", academic_year="2025-26",
                teacher_ids=[str(w["a"].teacher["_id"])], subject_ids=[w["s1"]["id"]])
    w["old"] = old
    s = new_student(ctx, w, name="Old Timer", class_key="old")
    r = ctx.client.post(f"{API}/attendance", headers=w["a"].headers["teacher"], json=sheet(w, [s], ["present"], cls="old"))
    assert r.status_code == 422 and "academic year" in r.json()["error"]["details"][0]["message"]
    ok(ctx.client.post(f"{API}/attendance", headers=w["a"].headers["teacher"], json=sheet(w, [s], ["present"], day="2026-03-02", cls="old")))


# ============================================================================ reading
def test_summary_history_and_scope(ctx):
    w = world(ctx)
    s, peer = roster(ctx, w, 2)
    h = w["a"].headers
    plan = [("2026-10-05", "s1", "present"), ("2026-10-06", "s1", "absent"), ("2026-11-02", "s1", "present"),
            ("2026-11-03", "s1", "leave"), ("2026-11-02", "s2", "present")]
    for day, subj, status in plan:
        ok(ctx.client.post(f"{API}/attendance", headers=h["teacher"], json=sheet(w, [s], [status], day=day, subject=subj)))
    summary = ok(ctx.client.get(f"{API}/attendance/summary/{s['id']}", headers=h["teacher"]))
    assert (summary["held"], summary["attended"], summary["overall_pct"], summary["below_threshold"]) == (5, 3, 60.0, True)
    by_subject = {x["subject"]["code"]: x["pct"] for x in summary["by_subject"]}
    assert by_subject == {"CS301": 50.0, "CS302": 100.0}
    assert [(m["month"], m["pct"]) for m in summary["monthly"]] == [("2026-10", 50.0), ("2026-11", 66.7)]
    termed = ok(ctx.client.get(f"{API}/attendance/summary/{s['id']}", headers=h["admin"], params={"term_id": w["term"]["id"]}))
    assert termed["held"] == 5 and termed["term"]["id"] == w["term"]["id"]
    history = ok(ctx.client.get(f"{API}/attendance/student/{s['id']}", headers=h["admin"], params={"page_size": 2}))
    assert history["total"] == 5 and len(history["items"]) == 2 and history["items"][0]["date"] == "2026-11-03"
    assert history["items"][0]["recorded_by"]["full_name"] == "Meera Nair"
    assert ok(ctx.client.get(f"{API}/attendance/student/{s['id']}", headers=h["admin"], params={"subject_id": w["s2"]["id"]}))["total"] == 1
    empty = ok(ctx.client.get(f"{API}/attendance/summary/{peer['id']}", headers=h["admin"]))
    assert empty["overall_pct"] is None and empty["below_threshold"] is False
    # scope
    assert ctx.client.get(f"{API}/attendance/summary/{s['id']}", headers=h["other_teacher"]).status_code == 404
    assert ctx.client.get(f"{API}/attendance/summary/{s['id']}", headers=h["student"]).status_code == 404
    link_account(ctx, s, w["a"].student)
    assert ok(ctx.client.get(f"{API}/attendance/summary/me", headers=h["student"]))["held"] == 5
    assert ok(ctx.client.get(f"{API}/attendance/student/me", headers=h["student"]))["total"] == 5
    assert ctx.client.get(f"{API}/attendance/summary/{peer['id']}", headers=h["student"]).status_code == 404
    assert ctx.client.get(f"{API}/attendance", headers=h["student"]).status_code == 403
    # list endpoint scope and filters
    assert ok(ctx.client.get(f"{API}/attendance", headers=h["teacher"]))["total"] == 5
    assert ok(ctx.client.get(f"{API}/attendance", headers=h["other_teacher"]))["total"] == 0
    assert ctx.client.get(f"{API}/attendance", headers=h["other_teacher"], params={"class_id": w["class_a"]["id"]}).status_code == 404
    ranged = ok(ctx.client.get(f"{API}/attendance", headers=h["admin"], params={"date_from": "2026-11-01", "date_to": "2026-11-02"}))
    assert ranged["total"] == 2
    assert ctx.client.get(f"{API}/attendance", headers=h["admin"], params={"date_from": "2026-11-02", "date_to": "2026-11-01"}).status_code == 422


def test_class_summary_for_the_attendance_screen(ctx):
    w = world(ctx)
    st = roster(ctx, w, 4)
    h = w["a"].headers["teacher"]
    days = {"2026-11-12": ["present", "present", "absent", "present"], "2026-11-13": ["present", "absent", "absent", "leave"],
            "2026-11-16": ["present", "present", "present", "present"]}
    for day, statuses in days.items():
        ok(ctx.client.post(f"{API}/attendance", headers=h, json=sheet(w, st, statuses, day=day)))
    r = ok(ctx.client.get(f"{API}/attendance/class-summary", headers=h,
                          params={"class_id": w["class_a"]["id"], "subject_id": w["s1"]["id"], "date": "2026-11-13"}))
    assert r["day"]["pct"] == 25.0 and r["threshold"] == 75.0
    low = {x["full_name"]: x["pct"] for x in r["low_attendance"]["students"]}
    assert low == {st[1]["full_name"]: 66.7, st[2]["full_name"]: 33.3, st[3]["full_name"]: 66.7}
    assert [t["pct"] for t in r["trend"]] == [75.0, 25.0]  # days up to the selected date only
    assert r["last_30_days"]["pct"] == 50.0
    assert ctx.client.get(f"{API}/attendance/class-summary", headers=w["a"].headers["other_teacher"],
                          params={"class_id": w["class_a"]["id"], "subject_id": w["s1"]["id"], "date": "2026-11-13"}).status_code == 404
    assert "attendance.save" in audit_actions(ctx)
