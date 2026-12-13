"""Dashboards (Phase 6): GET /analytics/overview values against a fixed fixture, computed by hand below; and isolation.

Fixture (current term Fall 2026-27; clock Wed 18 Nov 2026)
  class A (teacher Meera): S1, S2      class B (teacher Rajesh): S3
  attendance, subject CS301:  S1 present, present, absent, leave (2/4 = 50%)   S2 present x4 (100%)   S3 present, absent (50%)
  quiz in A, out of 50 (10 Nov):  S1 20 (40%), S2 45 (90%)          quiz in B, out of 10 (10 Nov): S3 7 (70%)
  assignment in A, subject CS302, out of 10, deadline 12 Nov:  S1 8 (80%)

  institution attendance: present 7, absent 2, leave 1 -> 7 / 10 = 70.0%       teacher Meera: 6 / 8 = 75.0%
  institution performance (exam results): (40 + 90 + 70) / 3 = 66.7%          teacher Meera: (40 + 90) / 2 = 65.0%
  needs attention (attendance < 75% or average < 50%): S1 (both), S3 (attendance) -> 2 of 3 = 66.7%
"""
from __future__ import annotations

import json

from tests.records_helpers import API, link_account, new_student, world
from tests.structure_helpers import ok


def build(ctx):
    w = world(ctx)
    h = w["a"].headers
    s1 = new_student(ctx, w, name="Asha One", email="s1@student.test")
    s2 = new_student(ctx, w, name="Bala Two", email="s2@student.test")
    s3 = new_student(ctx, w, name="Chen Three", email="s3@student.test", class_key="class_b")
    link_account(ctx, s1, w["a"].student)
    days = ["2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05"]
    for day, st in zip(days, ["present", "present", "absent", "leave"]):
        ok(ctx.client.post(f"{API}/attendance", headers=h["teacher"], json={"class_id": w["class_a"]["id"], "subject_id": w["s1"]["id"], "date": day,
                                                                           "records": [{"student_id": s1["id"], "status": st}, {"student_id": s2["id"], "status": "present"}]}))
    for day, st in zip(days[:2], ["present", "absent"]):
        ok(ctx.client.post(f"{API}/attendance", headers=h["other_teacher"], json={"class_id": w["class_b"]["id"], "subject_id": w["s1"]["id"], "date": day,
                                                                                 "records": [{"student_id": s3["id"], "status": st}]}))
    exam = lambda cls, total, recs: {"class_id": w[cls]["id"], "subject_id": w["s1"]["id"], "term_id": w["term"]["id"], "exam_type": "quiz",  # noqa: E731
                                     "exam_title": "Quiz 1", "exam_date": "2026-11-10", "total_marks": total, "records": recs}
    ok(ctx.client.post(f"{API}/academic-records", headers=h["teacher"],
                       json=exam("class_a", 50, [{"student_id": s1["id"], "marks_obtained": 20}, {"student_id": s2["id"], "marks_obtained": 45}])), 201)
    ok(ctx.client.post(f"{API}/academic-records", headers=h["other_teacher"], json=exam("class_b", 10, [{"student_id": s3["id"], "marks_obtained": 7}])), 201)
    a = ok(ctx.client.post(f"{API}/assignments", headers=h["teacher"], json={"title": "Lab 1", "class_id": w["class_a"]["id"], "subject_id": w["s2"]["id"],
                                                                            "maximum_marks": 10, "deadline": "2026-11-12T17:00:00+00:00"}), 201)
    ok(ctx.client.put(f"{API}/assignments/{a['id']}/scores", headers=h["teacher"], json={"scores": [{"student_id": s1["id"], "marks_obtained": 8}]}))
    return w, s1, s2, s3


def overview(ctx, w, role):
    return ok(ctx.client.get(f"{API}/analytics/overview", headers=w["a"].headers[role]))


def test_admin_dashboard_matches_the_hand_calculation(ctx):
    w, s1, s2, s3 = build(ctx)
    d = overview(ctx, w, "admin")
    k = d["kpis"]
    assert (k["students"], k["teachers"], k["classes"], k["departments"], k["students_per_teacher"]) == (3, 2, 2, 1, 1.5)
    assert (k["attendance"]["present"], k["attendance"]["absent"], k["attendance"]["leave"], k["attendance"]["pct"]) == (7, 2, 1, 70.0)
    assert k["attendance"]["previous_pct"] is None  # no earlier term
    assert (k["performance"]["avg_pct"], k["performance"]["results"], k["performance"]["category"]) == (66.7, 3, "Average")
    assert k["needs_attention"] == {"count": 2, "pct": 66.7}
    assert d["term"]["label"] == "Fall 2026-27" and d["scope"] == "current_term"
    assert [(b["bucket"], b["students"]) for b in d["distribution"]] == [("<60%", 1), ("60–69%", 0), ("70–79%", 1), ("80–89%", 0), ("90–100%", 1)]
    assert d["distribution"][0]["pct"] == 33.3
    assert d["trend"] == [{"term": d["trend"][0]["term"], "avg_pct": 66.7, "attendance_pct": 70.0}] and d["trend"][0]["term"]["label"] == "Fall 2026-27"
    assert d["by_department"] == [{"department": {"id": w["department"]["id"], "code": "CS", "name": "Computer Science"}, "avg_pct": 66.7, "results": 3}]
    assert (d["target_pct"], d["attendance_threshold"]) == (70.0, 75.0)
    names = [(x["full_name"], x["reasons"]) for x in d["needs_attention"]]
    assert names == [("Asha One", ["low_attendance", "at_risk_marks"]), ("Chen Three", ["low_attendance"])]
    assert d["needs_attention"][0]["attendance_pct"] == 50.0 and d["needs_attention"][0]["avg_marks"] == 40.0
    assert d["prediction"] == {"status": "pending"}
    titles = [a["title"] for a in d["activity"]]
    assert "Assignment marks entered" in titles and "Examination results entered" in titles and len(titles) == 8
    att = next(a for a in d["activity"] if a["action"] == "attendance.save")
    assert att["detail"].startswith("CS-301 · ") and "present" in att["detail"] and att["actor"]["full_name"] in ("Meera Nair", "Rajesh Verma")


def test_teacher_dashboard_uses_only_assigned_classes(ctx):
    w, s1, s2, s3 = build(ctx)
    d = overview(ctx, w, "teacher")
    k = d["kpis"]
    assert (k["students"], k["classes"], k["subjects"]) == (2, 1, 2)
    assert (k["attendance"]["pct"], k["attendance"]["held"], k["attendance"]["target"]) == (75.0, 8, 90.0)
    assert (k["performance"]["avg_pct"], k["performance"]["results"]) == (65.0, 2)
    assert k["needs_attention"] == {"count": 1}
    assert [x["full_name"] for x in d["needs_attention"]] == ["Asha One"]
    by_subject = {r["subject"]["code"]: (r["avg_pct"], r["assessments"]) for r in d["by_subject"]}
    assert by_subject == {"CS301": (65.0, 2), "CS302": (80.0, 1)}
    assert len(d["weekly_trend"]) == 8 and d["weekly_trend"][-1]["week_start"] == "2026-11-16"
    week = next(x for x in d["weekly_trend"] if x["week_start"] == "2026-11-09")
    assert (week["avg_pct"], week["assessments"]) == (70.0, 3)  # (40 + 90 + 80) / 3
    assert all(x["avg_pct"] is None for x in d["weekly_trend"] if x["week_start"] != "2026-11-09")
    assert [(m["month"], m["pct"]) for m in d["monthly_attendance"]] == [("2026-11", 75.0)]
    # isolation: nothing from class B
    text = json.dumps(d)
    assert s3["student_code"] not in text and "Chen Three" not in text and w["class_b"]["id"] not in text
    other = overview(ctx, w, "other_teacher")
    assert (other["kpis"]["students"], other["kpis"]["attendance"]["pct"], other["kpis"]["performance"]["avg_pct"]) == (1, 50.0, 70.0)
    assert [x["full_name"] for x in other["needs_attention"]] == ["Chen Three"]
    assert s1["student_code"] not in json.dumps(other) and "Asha One" not in json.dumps(other)
    assert all(a["detail"] is None or "CS-301 · A" not in a["detail"] for a in other["activity"])


def test_student_dashboard_returns_only_the_students_own_record(ctx):
    w, s1, s2, s3 = build(ctx)
    d = overview(ctx, w, "student")
    assert d["student"]["id"] == s1["id"] and d["student"]["class"]["id"] == w["class_a"]["id"]
    k = d["kpis"]
    assert (k["attendance"]["pct"], k["attendance"]["below_threshold"], k["attendance"]["this_month_pct"]) == (50.0, True, 50.0)
    assert (k["exams"]["avg_pct"], k["exams"]["results"], k["exams"]["category"]) == (40.0, 1, "At Risk")
    assert (k["assignments"]["due"], k["assignments"]["scored"], k["assignments"]["completion_pct"], k["assignments"]["avg_pct"]) == (1, 1, 100.0, 80.0)
    assert d["progress"] == [{"month": "2026-11", "avg_pct": 60.0, "assessments": 2}]
    assert {r["subject"]["code"]: r["avg_pct"] for r in d["by_subject"]} == {"CS301": 40.0, "CS302": 80.0}
    assert [(r["title"], r["kind"], r["marks"], r["max"]) for r in d["recent_results"]] == [("Lab 1", "assignment", 8, 10), ("Quiz 1", "exam", 20, 50)]
    assert d["recommendations"] == [] and d["prediction"] == {"status": "pending"}
    text = json.dumps(d)
    for other in (s2, s3):
        assert other["student_code"] not in text and other["full_name"] not in text
    assert "activity" not in d and "needs_attention" not in d


def test_empty_institution_returns_nulls_not_zeros(ctx):
    w = world(ctx)
    d = overview(ctx, w, "admin")
    k = d["kpis"]
    assert (k["students"], k["attendance"]["pct"], k["performance"]["avg_pct"], k["needs_attention"]) == (0, None, None, {"count": 0, "pct": None})
    assert all(b["pct"] is None for b in d["distribution"]) and d["trend"] == [] and d["by_department"] == [] and d["needs_attention"] == []
    t = overview(ctx, w, "teacher")
    assert t["kpis"]["students"] == 0 and t["kpis"]["attendance"]["pct"] is None and t["by_subject"] == [] and t["monthly_attendance"] == []
    assert all(x["avg_pct"] is None for x in t["weekly_trend"])
    # a student account not yet linked to a record has no dashboard data
    r = ctx.client.get(f"{API}/analytics/overview", headers=w["a"].headers["student"])
    assert r.status_code == 404


def test_without_a_current_term_figures_cover_all_records(ctx):
    w, *_ = build(ctx)
    ok(ctx.client.patch(f"{API}/terms/{w['term']['id']}", headers=w["a"].headers["admin"], json={"is_current": False}))
    d = overview(ctx, w, "admin")
    assert d["term"] is None and d["scope"] == "all_records" and d["kpis"]["attendance"]["pct"] == 70.0


def test_overview_requires_sign_in_and_a_teacher_without_classes_sees_nothing(ctx):
    w, *_ = build(ctx)
    assert ctx.client.get(f"{API}/analytics/overview").status_code == 401
    ctx.make_user(email="new@example.test", role="teacher", full_name="New Teacher")
    d = ok(ctx.client.get(f"{API}/analytics/overview", headers=ctx.bearer(ctx.token_for("new@example.test"))))
    assert (d["kpis"]["students"], d["kpis"]["classes"], d["needs_attention"], d["activity"]) == (0, 0, [], [])
