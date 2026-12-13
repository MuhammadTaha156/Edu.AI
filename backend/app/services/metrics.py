"""Pure calculation rules shared by the Phase 5 services (no database access, unit tested directly).

- Attendance % = Present / (Present + Absent + Leave) x 100 (PRD FR-05). Leave counts as a held class that was not
  attended (D-05, proposed default). With no held classes the percentage is undefined (None), never 0 or 100.
- Average marks = mean of marks_obtained / total_marks x 100 (implementation_plan.md 4.2.3).
- Performance category (D-04): below `at_risk_below` -> "At Risk"; from `good_from` -> "Good"; otherwise "Average".
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

STATUSES = ("present", "absent", "leave")


def attendance_pct(present: int, absent: int, leave: int) -> float | None:
    held = present + absent + leave
    if held == 0:
        return None
    return round(present / held * 100, 1)


def attendance_summary(counts: dict[str, int]) -> dict:
    present, absent, leave = (int(counts.get(s, 0)) for s in STATUSES)
    held = present + absent + leave
    return {"held": held, "attended": present, "present": present, "absent": absent, "leave": leave,
            "pct": attendance_pct(present, absent, leave)}


def round1(value: float | None) -> float | None:
    return None if value is None else round(float(value), 1)


def category(avg_pct: float | None, thresholds: dict) -> str | None:
    if avg_pct is None:
        return None
    if avg_pct < thresholds["at_risk_below"]:
        return "At Risk"
    if avg_pct >= thresholds["good_from"]:
        return "Good"
    return "Average"


# ----------------------------------------------------------------------------- dates
def latest_today(now: datetime) -> date:
    """The latest calendar date that is 'today' anywhere (UTC+14). The server has no institution time zone, so a
    date is 'in the future' only if it is after today in every time zone. This never rejects a user's real today."""
    return (now.astimezone(timezone.utc) + timedelta(hours=14)).date()


def earliest_today(now: datetime) -> date:
    """The earliest calendar date that is 'today' anywhere (UTC-12). Used for entry windows."""
    return (now.astimezone(timezone.utc) - timedelta(hours=12)).date()


def today_range(now: datetime, timezone_name: str | None) -> tuple[date, date]:
    """(earliest, latest) calendar date that counts as 'today'.

    With an institution time zone configured (Settings, IANA name such as "Asia/Kolkata") both are that zone's date, so
    "today", "future" and entry windows are exact. Without one, any date that is today somewhere is accepted
    (UTC-12 to UTC+14), and Settings warns the administrator to configure it.
    """
    if timezone_name:
        from zoneinfo import ZoneInfo

        local = now.astimezone(ZoneInfo(timezone_name)).date()
        return local, local
    return earliest_today(now), latest_today(now)


def week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())


def month_start(d: date) -> date:
    return d.replace(day=1)


def previous_month_start(d: date) -> date:
    return month_start(month_start(d) - timedelta(days=1))


def month_end(d: date) -> date:
    nxt = (month_start(d) + timedelta(days=32)).replace(day=1)
    return nxt - timedelta(days=1)
