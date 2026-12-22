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


def next_routine_visit(week: int, appointment_week: int | None, visit_weeks=()) -> dict | None:
    """The next routine visit from this week on, unless a booked appointment already reaches it (one week of slack).

    D-160 (proposed): a contact the mother already had (a visit within one week of it; the first contact: any visit by
    week 13) is skipped, and the first contact is marked so Home says "as early as possible, by week 12", not a countdown."""
    first = CONTACTS[0]
    def done(c):
        return any(v <= c + 1 if c == first else c - 1 <= v <= c + 1 for v in visit_weeks)
    upcoming = [w for w in CONTACTS if w >= week and not done(w)]
    if not upcoming:
        return None
    target = upcoming[0]
    if appointment_week is not None and appointment_week <= target + 1:
        return None
    return {"week": target, "weeks_left": target - week, "first": target == first, "source": SOURCE}


def missed_contact(since_week: int, week: int) -> int | None:
    """The latest routine visit that passed after `since_week`, with the same week of slack on both sides (D-175). The first
    contact is left out: any early visit covers it (D-160)."""
    passed = [c for c in CONTACTS[1:] if since_week + 1 < c < week - 1]
    return passed[-1] if passed else None


def visit_weeks(conn: sqlite3.Connection, user_id: str, today: date) -> list[int]:
    return [r[0] for r in conn.execute("SELECT gestational_week FROM VISIT WHERE user_id = ? AND visit_date <= ?",
                                        (user_id, today.isoformat()))]


def weighed_recently(conn: sqlite3.Connection, user_id: str, now: datetime) -> bool:
    since = (now - timedelta(days=WEIGH_EVERY_DAYS)).strftime("%Y-%m-%d %H:%M")
    return conn.execute("""SELECT 1 FROM HEALTH_METRIC_RECORD WHERE user_id = ? AND metric = 'Weight'
                           AND measured_at >= ? LIMIT 1""", (user_id, since)).fetchone() is not None


def appointment_week(edd: date, today: date, appointment: dict | None, week_of) -> int | None:
    if appointment is None:
        return None
    return week_of(edd, today + timedelta(days=appointment["days"]))
