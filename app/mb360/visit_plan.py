"""Routine antenatal visits by gestational week and the weekly check on Home (D-129, proposed; lecturer review 09/12/2026).

The lecturer asked that booking start from the pregnancy, not only from "a day and a time": the app names the next
routine visit when the mother reaches its week, and asks now and then whether she has weighed herself this week.

CONTACTS follows the WHO 2016 antenatal care model (eight contacts: the first by week 12, then weeks 20, 26, 30, 34,
36, 38 and 40). It is shown as a suggestion with its source. Thu Cuc's own schedule replaces this table once the SME
confirms it (spec-APT §10 Q-APT-01) — it is configuration, not a clinical threshold, and it never opens a case.
"""
import sqlite3
from datetime import date, datetime, timedelta

CONTACTS = (12, 20, 26, 30, 34, 36, 38, 40)
SOURCE = "WHO 2016 antenatal care model"
WEIGH_EVERY_DAYS = 7


def next_routine_visit(week: int, appointment_week: int | None) -> dict | None:
    """The next routine visit from this week on, unless a booked appointment already reaches it (one week of slack)."""
    upcoming = [w for w in CONTACTS if w >= week]
    if not upcoming:
        return None
    target = upcoming[0]
    if appointment_week is not None and appointment_week <= target + 1:
        return None
    return {"week": target, "weeks_left": target - week, "source": SOURCE}


def weighed_recently(conn: sqlite3.Connection, user_id: str, now: datetime) -> bool:
    since = (now - timedelta(days=WEIGH_EVERY_DAYS)).strftime("%Y-%m-%d %H:%M")
    return conn.execute("""SELECT 1 FROM HEALTH_METRIC_RECORD WHERE user_id = ? AND metric = 'Weight'
                           AND measured_at >= ? LIMIT 1""", (user_id, since)).fetchone() is not None


def appointment_week(edd: date, today: date, appointment: dict | None, week_of) -> int | None:
    if appointment is None:
        return None
    return week_of(edd, today + timedelta(days=appointment["days"]))
