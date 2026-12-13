"""Phase 6 follow-ups approved at the Phase 5 gate:
1. the institution time zone decides what "today" is for every date rule;
2. deactivating a student record also deactivates the linked sign-in account, and reactivating restores only an
   account that was deactivated that way. Audit history is kept for both."""
from __future__ import annotations

from datetime import datetime, timezone

from bson import ObjectId

from app.services.metrics import today_range
from tests.records_helpers import API, advance, link_account, new_student, pin_clock, world
from tests.structure_helpers import ok


def set_timezone(ctx, w, name):
    return ctx.client.patch(f"{API}/settings", headers=w["a"].headers["admin"], json={"institution": {"timezone": name}})


# ============================================================================ time zone
def test_today_range_is_exact_with_a_time_zone_and_tolerant_without():
    late_utc = datetime(2026, 11, 18, 22, 0, tzinfo=timezone.utc)
    assert today_range(late_utc, "Asia/Kolkata") == (datetime(2026, 11, 19).date(),) * 2  # 03:30 next day
    assert today_range(late_utc, "America/Los_Angeles") == (datetime(2026, 11, 18).date(),) * 2
    earliest, latest = today_range(late_utc, None)
    assert (str(earliest), str(latest)) == ("2026-11-18", "2026-11-19")


def test_the_time_zone_is_validated_audited_and_visible_to_every_role(ctx):
    w = world(ctx)
    assert set_timezone(ctx, w, "Mars/Olympus").status_code == 422
    assert set_timezone(ctx, w, "").status_code == 422
    s = ok(set_timezone(ctx, w, "Asia/Kolkata"))
    assert s["institution"] == {"timezone": "Asia/Kolkata"} and s["warnings"] == []
    entry = [e for e in ctx.repos.audit.entries if e["action"] == "settings.update"][-1]
    assert entry["meta"]["institution"] == {"from": {"timezone": None}, "to": {"timezone": "Asia/Kolkata"}}
    assert ok(ctx.client.get(f"{API}/settings", headers=w["a"].headers["student"]))["institution"] == {"timezone": "Asia/Kolkata"}
    assert set_timezone(ctx, w, "Asia/Kolkata").status_code == 200  # unchanged: no second audit entry
    assert len([e for e in ctx.repos.audit.entries if e["action"] == "settings.update"]) == 1
    assert ctx.client.patch(f"{API}/settings", headers=w["a"].headers["teacher"], json={"institution": {"timezone": "UTC"}}).status_code == 403


def test_next_week_is_refused_on_a_sunday_once_the_time_zone_is_set(ctx):
    w = world(ctx)
    s = new_student(ctx, w)
    link_account(ctx, s, w["a"].student)
    advance(ctx, w, days=4, hours=5)  # Sunday 22 Nov 2026, 15:00 UTC: already Monday 23 Nov in UTC+14
    report = lambda: ctx.client.put(f"{API}/engagement/study-hours", headers=w["a"].headers["student"],  # noqa: E731
                                    json={"period_start": "2026-11-23", "hours": 4})
    assert report().status_code == 200  # tolerant rule without a time zone (documented in Phase 5)
    set_timezone(ctx, w, "Europe/London")
    refused = report()
    assert refused.status_code == 422 and "future" in refused.json()["error"]["details"][0]["message"]
    # this week (Monday 16 Nov) is still open in London
    assert ctx.client.put(f"{API}/engagement/study-hours", headers=w["a"].headers["student"],
                          json={"period_start": "2026-11-16", "hours": 4}).status_code == 200


def test_attendance_and_exam_dates_follow_the_institution_date(ctx):
    w = world(ctx)
    s = new_student(ctx, w)
    pin_clock(ctx, datetime(2026, 11, 18, 22, 0, tzinfo=timezone.utc))
    from tests.records_helpers import advance as _relogin

    _relogin(ctx, w, seconds=0)
    sheet = {"class_id": w["class_a"]["id"], "subject_id": w["s1"]["id"], "date": "2026-11-19",
             "records": [{"student_id": s["id"], "status": "present"}]}
    set_timezone(ctx, w, "Europe/London")  # 22:00 on the 18th: the 19th is tomorrow
    assert ctx.client.post(f"{API}/attendance", headers=w["a"].headers["teacher"], json=sheet).status_code == 422
    set_timezone(ctx, w, "Asia/Kolkata")  # 03:30 on the 19th: today
    ok(ctx.client.post(f"{API}/attendance", headers=w["a"].headers["teacher"], json=sheet))
    exam = {"class_id": w["class_a"]["id"], "subject_id": w["s1"]["id"], "term_id": w["term"]["id"], "exam_type": "quiz",
            "exam_title": "Quiz", "exam_date": "2026-11-20", "total_marks": 10, "records": [{"student_id": s["id"], "marks_obtained": 5}]}
    assert ctx.client.post(f"{API}/academic-records", headers=w["a"].headers["teacher"], json=exam).status_code == 422


# ============================================================================ coordinated deactivation
def test_deactivating_a_record_deactivates_the_linked_account_and_reactivation_restores_it(ctx):
    w = world(ctx)
    s = new_student(ctx, w)
    link_account(ctx, s, w["a"].student)
    student_headers = w["a"].headers["student"]
    assert ctx.client.get(f"{API}/students/me", headers=student_headers).status_code == 200
    assert ctx.client.delete(f"{API}/students/{s['id']}", headers=w["a"].headers["admin"]).status_code == 204
    user = ctx.user_doc(w["a"].student["_id"])
    assert user["account_status"] == "inactive" and user["deactivated_with_student_record"] is True
    assert ctx.client.get(f"{API}/students/me", headers=student_headers).status_code == 401  # sessions ended at once
    assert ctx.login("student@example.test").status_code == 403  # ACCOUNT_INACTIVE
    actions = [(e["action"], e["meta"].get("linked_account")) for e in ctx.repos.audit.entries if e["action"] in ("student.deactivate", "user.update")]
    assert ("user.update", None) in actions and ("student.deactivate", "deactivated") in actions
    ok(ctx.client.patch(f"{API}/students/{s['id']}", headers=w["a"].headers["admin"], json={"status": "active"}))
    user = ctx.user_doc(w["a"].student["_id"])
    assert user["account_status"] == "active" and "deactivated_with_student_record" not in user
    assert [e["meta"]["linked_account"] for e in ctx.repos.audit.entries if e["action"] == "student.reactivate"] == ["reactivated"]
    assert ctx.login("student@example.test").status_code == 200
    # the audit history is complete and nothing was deleted
    assert ObjectId(s["id"]) in ctx.repos.memory_db["students"].docs


def test_an_account_disabled_separately_stays_disabled(ctx):
    w = world(ctx)
    s = new_student(ctx, w)
    link_account(ctx, s, w["a"].student)
    admin = w["a"].headers["admin"]
    assert ctx.client.delete(f"{API}/users/{w['a'].student['_id']}", headers=admin).status_code == 204
    assert ctx.client.delete(f"{API}/students/{s['id']}", headers=admin).status_code == 204
    assert [e["meta"]["linked_account"] for e in ctx.repos.audit.entries if e["action"] == "student.deactivate"] == ["already_inactive"]
    ok(ctx.client.patch(f"{API}/students/{s['id']}", headers=admin, json={"status": "active"}))
    assert ctx.user_doc(w["a"].student["_id"])["account_status"] == "inactive"  # the administrator's decision stands
    assert [e["meta"]["linked_account"] for e in ctx.repos.audit.entries if e["action"] == "student.reactivate"] == ["unchanged"]


def test_reactivating_the_account_directly_clears_the_marker(ctx):
    w = world(ctx)
    s = new_student(ctx, w)
    link_account(ctx, s, w["a"].student)
    admin = w["a"].headers["admin"]
    ctx.client.delete(f"{API}/students/{s['id']}", headers=admin)
    ok(ctx.client.patch(f"{API}/users/{w['a'].student['_id']}", headers=admin, json={"account_status": "active"}))
    assert "deactivated_with_student_record" not in ctx.user_doc(w["a"].student["_id"])


def test_records_without_an_account_deactivate_as_before(ctx):
    w = world(ctx)
    s = new_student(ctx, w)
    assert ctx.client.delete(f"{API}/students/{s['id']}", headers=w["a"].headers["admin"]).status_code == 204
    assert [e["meta"]["linked_account"] for e in ctx.repos.audit.entries if e["action"] == "student.deactivate"] == ["none"]
