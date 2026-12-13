"""System settings (D-04 thresholds, risk policy versioning) and the administrator audit log."""
import copy

from app.services.settings_service import TIMEZONE_WARNING

import pytest

from tests.structure_helpers import API, actors, department, ok, term

DEFAULT_RISK = {"weights": {"model": 50, "attendance": 20, "trend": 15, "assignments": 15},
                "attendance_gap": 15, "declining_drop_points": 10, "medium_from": 30, "high_from": 60}


@pytest.fixture
def a(ctx):
    return actors(ctx)


def get_settings(ctx, a, who="admin"):
    return ok(ctx.client.get(f"{API}/settings", headers=a.headers[who]))


def patch(ctx, a, body, who="admin"):
    return ctx.client.patch(f"{API}/settings", headers=a.headers[who], json=body)


# ============================================================================ reading
def test_defaults_match_the_approved_decisions_and_reading_writes_nothing(ctx, a):
    s = get_settings(ctx, a)
    assert s["category_thresholds"] == {"at_risk_below": 50.0, "good_from": 70.0}  # D-04
    assert s["attendance"] == {"threshold": 75.0, "target": 90.0}
    assert s["risk_policy"]["version"] == 1 and s["risk_policy"]["weights"] == {"model": 50.0, "attendance": 20.0, "trend": 15.0, "assignments": 15.0}
    assert s["risk_policy"]["medium_from"] == 30.0 and s["risk_policy"]["high_from"] == 60.0
    assert s["engagement_rules"] == {"study_hours_max": 80.0, "study_hours_step": 0.5} and s["participation_range"] == {"min": 0, "max": 100}  # D-03
    assert s["is_default"] is True and s["updated_by"] is None
    assert s["model"]["status"] == "not_available"
    assert s["warnings"] == [TIMEZONE_WARNING] and s["institution"] == {"timezone": None}  # no time zone set yet
    assert not ctx.repos.memory_db["system_settings"].docs  # GET never creates the document


def test_teachers_and_students_see_only_thresholds_and_the_current_term(ctx, a):
    t = term(ctx, a, is_current=True)
    for who in ("teacher", "student"):
        s = get_settings(ctx, a, who)
        assert set(s) == {"category_thresholds", "attendance", "current_term", "institution"}
        assert s["current_term"]["id"] == t["id"]
    assert ctx.client.get(f"{API}/settings").status_code == 401


def test_admin_view_shows_the_current_term_from_academic_terms(ctx, a):
    assert get_settings(ctx, a)["current_term"] is None
    t = term(ctx, a, is_current=True)
    assert get_settings(ctx, a)["current_term"]["label"] == t["label"]


# ============================================================================ updating
def test_only_admins_can_change_settings(ctx, a):
    for who in ("teacher", "student"):
        assert patch(ctx, a, {"attendance": {"threshold": 70, "target": 90}}, who).status_code == 403
    assert ctx.client.patch(f"{API}/settings", json={"attendance": {"threshold": 70, "target": 90}}).status_code == 401


def test_first_save_stores_a_complete_document_and_records_who_saved(ctx, a):
    s = ok(patch(ctx, a, {"attendance": {"threshold": 70, "target": 85}}))
    assert s["attendance"] == {"threshold": 70.0, "target": 85.0} and s["is_default"] is False
    assert s["updated_by"]["full_name"] == "Ada Admin" and s["updated_at"] is not None
    stored = ctx.repos.memory_db["system_settings"].docs["global"]
    assert {"category_thresholds", "attendance", "risk_policy", "engagement_rules"} <= set(stored)
    assert stored["category_thresholds"] == {"at_risk_below": 50.0, "good_from": 70.0}  # untouched groups keep defaults


def test_risk_policy_version_increases_only_when_the_policy_changes(ctx, a):
    assert ok(patch(ctx, a, {"risk_policy": DEFAULT_RISK}))["risk_policy"]["version"] == 1  # identical: no change
    changed = copy.deepcopy(DEFAULT_RISK)
    changed["weights"] = {"model": 40, "attendance": 30, "trend": 15, "assignments": 15}
    assert ok(patch(ctx, a, {"risk_policy": changed}))["risk_policy"]["version"] == 2
    assert ok(patch(ctx, a, {"risk_policy": changed}))["risk_policy"]["version"] == 2
    changed["high_from"] = 65
    assert ok(patch(ctx, a, {"risk_policy": changed}))["risk_policy"]["version"] == 3
    # changing another group leaves the version alone
    assert ok(patch(ctx, a, {"attendance": {"threshold": 70, "target": 90}}))["risk_policy"]["version"] == 3


def test_the_client_cannot_set_the_risk_policy_version(ctx, a):
    body = copy.deepcopy(DEFAULT_RISK)
    body["version"] = 99
    assert patch(ctx, a, {"risk_policy": body}).status_code == 422


@pytest.mark.parametrize("body", [
    {"category_thresholds": {"at_risk_below": 70, "good_from": 50}},          # order
    {"category_thresholds": {"at_risk_below": 60, "good_from": 60}},
    {"category_thresholds": {"at_risk_below": 0, "good_from": 70}},
    {"category_thresholds": {"at_risk_below": 50, "good_from": 101}},
    {"category_thresholds": {"at_risk_below": 50}},                          # whole group required
    {"category_thresholds": {"at_risk_below": True, "good_from": 70}},       # booleans are not numbers
    {"attendance": {"threshold": 95, "target": 90}},
    {"attendance": {"threshold": -1, "target": 90}},
    {"risk_policy": {**DEFAULT_RISK, "weights": {"model": 50, "attendance": 20, "trend": 15, "assignments": 10}}},  # sums to 95
    {"risk_policy": {**DEFAULT_RISK, "medium_from": 60, "high_from": 30}},
    {"risk_policy": {**DEFAULT_RISK, "attendance_gap": 0}},
    {"risk_policy": {**DEFAULT_RISK, "weights": {"model": 100, "attendance": 0, "trend": 0}}},
    {"engagement_rules": {"study_hours_max": 80, "study_hours_step": 0.3}},
    {"engagement_rules": {"study_hours_max": 200, "study_hours_step": 0.5}},
    {"engagement_rules": {"study_hours_max": 80, "study_hours_step": 0.5, "participation_max": 50}},  # D-03 fixed
    {},
    {"current_term_id": "x"},
    {"model": {"status": "active"}},
])
def test_invalid_settings_are_rejected_and_nothing_is_saved(ctx, a, body):
    r = patch(ctx, a, body)
    assert r.status_code == 422, body
    assert get_settings(ctx, a)["is_default"] is True


def test_weights_error_message_explains_the_sum(ctx, a):
    body = {"risk_policy": {**DEFAULT_RISK, "weights": {"model": 50, "attendance": 20, "trend": 15, "assignments": 10}}}
    assert "add up to 100" in patch(ctx, a, body).text


def test_settings_changes_are_audited_with_before_and_after_values(ctx, a):
    patch(ctx, a, {"category_thresholds": {"at_risk_below": 45, "good_from": 75}})
    patch(ctx, a, {"category_thresholds": {"at_risk_below": 45, "good_from": 75}})  # same again: no new entry
    entries = [e for e in ctx.repos.audit.entries if e["action"] == "settings.update"]
    assert len(entries) == 1
    assert entries[0]["meta"]["category_thresholds"] == {"from": {"at_risk_below": 50.0, "good_from": 70.0},
                                                        "to": {"at_risk_below": 45.0, "good_from": 75.0}}


# ============================================================================ audit log
def test_audit_log_is_admin_only(ctx, a):
    for who in ("teacher", "student"):
        assert ctx.client.get(f"{API}/audit-logs", headers=a.headers[who]).status_code == 403
    assert ctx.client.get(f"{API}/audit-logs").status_code == 401


def test_audit_log_lists_newest_first_with_actor_names(ctx, a):
    department(ctx, a)
    ctx.clock.advance(seconds=5)
    term(ctx, a)
    page = ok(ctx.client.get(f"{API}/audit-logs", headers=a.headers["admin"], params={"entity": "academic_term"}))
    assert page["total"] == 1 and page["items"][0]["action"] == "term.create"
    items = ok(ctx.client.get(f"{API}/audit-logs", headers=a.headers["admin"]))["items"]
    times = [i["created_at"] for i in items]
    assert times == sorted(times, reverse=True)
    created = next(i for i in items if i["action"] == "department.create")
    assert created["actor"]["full_name"] == "Ada Admin" and created["entity"] == "department" and created["meta"]["code"] == "CS"


def test_audit_log_filters(ctx, a):
    dep = department(ctx, a)
    ctx.client.patch(f"{API}/departments/{dep['id']}", headers=a.headers["admin"], json={"name": "Computing"})
    ctx.login("teacher@example.test", "Wr0ngPassword")
    q = lambda **p: ok(ctx.client.get(f"{API}/audit-logs", headers=a.headers["admin"], params=p))  # noqa: E731
    assert q(action="department.")["total"] == 2
    assert q(action="department.update")["total"] == 1
    assert q(action="login.")["total"] >= 1
    assert q(entity="department", entity_id=dep["id"])["total"] == 2
    assert q(actor_id=str(a.admin["_id"]), action="department.")["total"] == 2
    today = ctx.clock().date().isoformat()
    assert q(date_from=today, date_to=today, action="department.")["total"] == 2
    assert q(date_from="2000-01-01", date_to="2000-01-02")["total"] == 0


@pytest.mark.parametrize("params", [{"actor_id": "nope"}, {"date_from": "2026-02-01", "date_to": "2026-01-01"},
                                    {"action": "DROP TABLE"}, {"entity": "a.b"}, {"page_size": 500}])
def test_audit_log_rejects_bad_filters(ctx, a, params):
    assert ctx.client.get(f"{API}/audit-logs", headers=a.headers["admin"], params=params).status_code == 422


def test_audit_log_never_exposes_secrets(ctx, a):
    created = ok(ctx.client.post(f"{API}/users", headers=a.headers["admin"],
                                 json={"full_name": "Temp Person", "email": "temp@example.test", "role": "teacher"}), 201)
    ctx.login("admin@example.test", "Wr0ngPassword9")
    text = ctx.client.get(f"{API}/audit-logs", headers=a.headers["admin"], params={"page_size": 100}).text
    for secret in (created["setup"]["temporary_password"], "Wr0ngPassword9", "$2b$", "password_hash", "token_hash"):
        assert secret not in text


def test_the_audit_helper_drops_secret_looking_meta_keys(ctx, a):
    import asyncio

    asyncio.run(ctx.app.state.audit.record("test.event", actor=a.admin, meta={"password": "x", "token": "y", "ok": 1}))
    stored = ctx.repos.audit.entries[-1]
    assert stored["meta"] == {"ok": 1}
