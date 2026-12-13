"""Study hours and participation (D-03): ranges, steps, entry windows, ownership, source, uniqueness, revisions.

The clock is Wednesday 18 Nov 2026: allowed study weeks are Mon 9 Nov and Mon 16 Nov; allowed participation months
are October and November 2026.
"""
from __future__ import annotations

from bson import ObjectId

from tests.records_helpers import API, advance, link_account, new_student, roster, world
from tests.structure_helpers import field_error, ok


def study(ctx, w, week, hours, role="student"):
    return ctx.client.put(f"{API}/engagement/study-hours", headers=w["a"].headers[role], json={"period_start": week, "hours": hours})


def linked_student(ctx, w):
    s = new_student(ctx, w)
    link_account(ctx, s, w["a"].student)
    return s


# ============================================================================ study hours
def test_student_reports_study_hours_with_period_and_source(ctx):
    w = world(ctx)
    s = linked_student(ctx, w)
    r = ok(study(ctx, w, "2026-11-16", 12.5))
    assert (r["value"], r["period_start"], r["period_end"], r["source"], r["revision"], r["outcome"]) == (
        12.5, "2026-11-16", "2026-11-22", "student_self_report", 1, "created")
    assert r["term"]["id"] == w["term"]["id"] and r["class"] is None and r["subject"] is None
    doc = next(iter(ctx.repos.memory_db["student_engagement"].docs.values()))
    assert doc["student_id"] == ObjectId(s["id"]) and doc["metric"] == "study_hours_per_week" and doc["recorded_by"] == w["a"].student["_id"]
    again = ok(study(ctx, w, "2026-11-16", 14))
    assert (again["revision"], again["outcome"], again["id"]) == (2, "updated", r["id"])
    assert len(ctx.repos.memory_db["student_engagement"].docs) == 1  # one value per week
    same = ok(study(ctx, w, "2026-11-16", 14))
    assert same["outcome"] == "unchanged" and same["revision"] == 2
    edits = [e for e in ctx.repos.audit.entries if e["action"] == "engagement.study_hours"]
    assert [e["meta"]["value"] for e in edits] == [{"from": None, "to": 12.5}, {"from": 12.5, "to": 14.0}]
    history = ok(ctx.client.get(f"{API}/engagement/study-hours/me", headers=w["a"].headers["student"]))
    assert [i["value"] for i in history["items"]] == [14.0] and history["window"] == {"first_week": "2026-11-09", "last_week": "2026-11-16"}
    assert history["rules"]["study_hours_max"] == 80


def test_study_hours_rules(ctx):
    w = world(ctx)
    linked_student(ctx, w)
    assert ok(study(ctx, w, "2026-11-09", 0))["value"] == 0  # previous week is allowed; zero is a valid value
    not_monday = study(ctx, w, "2026-11-17", 5)
    assert not_monday.status_code == 422 and field_error(not_monday) == "period_start"
    future = study(ctx, w, "2026-11-23", 5)
    assert future.status_code == 422 and "future" in future.json()["error"]["details"][0]["message"]
    too_old = study(ctx, w, "2026-11-02", 5)
    assert too_old.status_code == 422 and "administrator" in too_old.json()["error"]["details"][0]["message"]
    assert study(ctx, w, "2026-11-16", 80.5).status_code == 422
    assert study(ctx, w, "2026-11-16", -1).status_code == 422
    step = study(ctx, w, "2026-11-16", 10.25)
    assert step.status_code == 422 and "steps of 0.5" in step.json()["error"]["details"][0]["message"]
    assert study(ctx, w, "2026-11-16", True).status_code == 422
    assert ok(study(ctx, w, "2026-11-16", 80))["value"] == 80


def test_the_window_moves_with_time(ctx):
    w = world(ctx)
    linked_student(ctx, w)
    ok(study(ctx, w, "2026-11-09", 6))
    advance(ctx, w, days=7)  # now Wednesday 25 Nov: weeks of 16 and 23 Nov are open, 9 Nov is closed
    closed = study(ctx, w, "2026-11-09", 7)
    assert closed.status_code == 422
    ok(study(ctx, w, "2026-11-23", 7))


def test_only_the_student_reports_their_own_hours(ctx):
    w = world(ctx)
    s = new_student(ctx, w)
    assert study(ctx, w, "2026-11-16", 5).status_code == 404  # account not linked to a student record yet
    link_account(ctx, s, w["a"].student)
    for role in ("teacher", "admin"):
        assert study(ctx, w, "2026-11-16", 5, role=role).status_code == 403
    ok(study(ctx, w, "2026-11-16", 5))
    assert ok(ctx.client.get(f"{API}/engagement/study-hours/{s['id']}", headers=w["a"].headers["teacher"]))["items"][0]["value"] == 5
    assert ctx.client.get(f"{API}/engagement/study-hours/{s['id']}", headers=w["a"].headers["other_teacher"]).status_code == 404
    ctx.client.delete(f"{API}/students/{s['id']}", headers=w["a"].headers["admin"])
    # deactivating the record also deactivated the linked account (Phase 6), so the session has ended
    assert study(ctx, w, "2026-11-16", 6).status_code == 401


# ============================================================================ participation
def participation(ctx, w, month, records, role="teacher", subject="s1", cls="class_a"):
    return ctx.client.put(f"{API}/engagement/participation", headers=w["a"].headers[role],
                          json={"class_id": w[cls]["id"], "subject_id": w[subject]["id"], "period_start": month, "records": records})


def test_teacher_records_monthly_participation(ctx):
    w = world(ctx)
    s1, s2 = roster(ctx, w, 2)
    r = ok(participation(ctx, w, "2026-11-01", [{"student_id": s1["id"], "score": 72}, {"student_id": s2["id"], "score": 40}]))
    assert (r["saved"], r["created"], r["updated"]) == (2, 2, 0) and r["editable"] is True and r["period_end"] == "2026-11-30"
    assert {i["student"]["id"]: i["score"] for i in r["items"]} == {s1["id"]: 72, s2["id"]: 40}
    docs = list(ctx.repos.memory_db["student_engagement"].docs.values())
    assert {d["source"] for d in docs} == {"teacher_observation"} and {d["metric"] for d in docs} == {"class_participation"}
    assert all(d["class_id"] == ObjectId(w["class_a"]["id"]) and d["subject_id"] == ObjectId(w["s1"]["id"]) for d in docs)
    again = ok(participation(ctx, w, "2026-11-01", [{"student_id": s1["id"], "score": 75}]))
    assert (again["updated"], again["created"]) == (1, 0)
    assert next(i for i in again["items"] if i["student"]["id"] == s1["id"])["revision"] == 2
    # the same month for another subject is a separate record
    ok(participation(ctx, w, "2026-11-01", [{"student_id": s1["id"], "score": 50}], subject="s2"))
    assert len(ctx.repos.memory_db["student_engagement"].docs) == 3
    read = ok(ctx.client.get(f"{API}/engagement/participation", headers=w["a"].headers["admin"],
                             params={"class_id": w["class_a"]["id"], "subject_id": w["s1"]["id"], "period_start": "2026-11-01"}))
    assert read["editable"] is False  # administrators correct individual values instead


def test_participation_rules_and_scope(ctx):
    w = world(ctx)
    s1, = roster(ctx, w, 1)
    other = new_student(ctx, w, name="Other Class", class_key="class_b")
    rec = [{"student_id": s1["id"], "score": 60}]
    assert ok(participation(ctx, w, "2026-10-01", rec))["created"] == 1  # previous month allowed
    assert participation(ctx, w, "2026-11-15", rec).status_code == 422  # not the first of the month
    assert participation(ctx, w, "2026-12-01", rec).status_code == 422  # future month
    assert participation(ctx, w, "2026-09-01", rec).status_code == 422  # outside the window
    assert participation(ctx, w, "2026-11-01", [{"student_id": s1["id"], "score": 60.5}]).status_code == 422  # whole numbers only
    assert participation(ctx, w, "2026-11-01", [{"student_id": s1["id"], "score": 101}]).status_code == 422
    assert participation(ctx, w, "2026-11-01", [{"student_id": other["id"], "score": 50}]).status_code == 422
    assert participation(ctx, w, "2026-11-01", rec, role="other_teacher").status_code == 404
    assert participation(ctx, w, "2026-11-01", rec, role="admin").status_code == 403
    assert participation(ctx, w, "2026-11-01", rec, role="student").status_code == 403


# ============================================================================ administrator correction and features
def test_admin_corrects_outside_the_window_with_an_audited_reason(ctx):
    w = world(ctx)
    s = linked_student(ctx, w)
    rid = ok(study(ctx, w, "2026-11-09", 10))["id"]
    advance(ctx, w, days=21)  # the student can no longer edit that week
    assert study(ctx, w, "2026-11-09", 11).status_code == 422
    patch = lambda body, role="admin": ctx.client.patch(f"{API}/engagement/{rid}", headers=w["a"].headers[role], json=body)  # noqa: E731
    assert patch({"value": 11, "reason": "Confirmed by tutor"}, role="teacher").status_code == 403
    assert patch({"value": 11}).status_code == 422  # a reason is required
    assert patch({"value": 10.3, "reason": "typo fix"}).status_code == 422  # same step rule
    fixed = ok(patch({"value": 11, "reason": "Confirmed by tutor"}))
    assert (fixed["value"], fixed["source"], fixed["revision"]) == (11, "admin_correction", 2)
    entry = [e for e in ctx.repos.audit.entries if e["action"] == "engagement.correct"][-1]
    assert entry["meta"]["value"] == {"from": 10.0, "to": 11.0} and entry["meta"]["reason"] == "Confirmed by tutor"
    assert entry["meta"]["source"] == {"from": "student_self_report", "to": "admin_correction"}
    assert ok(ctx.client.get(f"{API}/engagement/study-hours/{s['id']}", headers=w["a"].headers["admin"]))["items"][0]["revision"] == 2


async def _features(ctx, student_id, term_id):
    return await ctx.app.state.engagement.get_engagement_features(student_id, term_id)


def test_engagement_features_for_prediction(ctx):
    import asyncio

    w = world(ctx)
    s = linked_student(ctx, w)
    s2 = new_student(ctx, w, name="Peer Two")
    ok(study(ctx, w, "2026-11-09", 10))
    ok(study(ctx, w, "2026-11-16", 14))
    ok(participation(ctx, w, "2026-10-01", [{"student_id": s["id"], "score": 40}]))
    ok(participation(ctx, w, "2026-11-01", [{"student_id": s["id"], "score": 70}, {"student_id": s2["id"], "score": 90}]))
    ok(participation(ctx, w, "2026-11-01", [{"student_id": s["id"], "score": 80}], subject="s2"))
    f = asyncio.run(_features(ctx, s["id"], w["term"]["id"]))
    assert f["study_hours_per_week"]["value"] == 12.0 and f["study_hours_per_week"]["records_used"] == 2
    assert str(f["study_hours_per_week"]["period"]["from"]) == "2026-11-09"
    assert f["class_participation"]["value"] == 75.0 and f["class_participation"]["records_used"] == 2  # latest month only
    empty = asyncio.run(_features(ctx, s2["id"], w["term"]["id"]))
    assert empty["study_hours_per_week"]["value"] is None and empty["study_hours_per_week"]["records_used"] == 0
