"""Who is on shift (spec-CLI BR-019, D-131 proposed) and the time limits of each case level (BR-017, D-130 proposed).

A nurse is on shift when one of her STAFF_SHIFT rows covers the current ISO weekday and time; a shift whose end is
before its start runs past midnight and belongs to the weekday it starts on. Doctors keep STAFF.on_duty (D-97).
The limits are read from RESPONSE_RULE only — like thresholds, never written here (every row Pending SME, §10 Q29)."""
import sqlite3
from datetime import datetime, timedelta


def covers(shift, when: datetime) -> bool:
    t, day = when.strftime("%H:%M"), str(when.isoweekday())
    before = str((when - timedelta(days=1)).isoweekday())
    start, end, days = shift["start_time"], shift["end_time"], shift["weekdays"]
    if start < end:
        return day in days and start <= t < end
    return (day in days and t >= start) or (before in days and t < end)


def shifts(conn: sqlite3.Connection, staff_id: str) -> list:
    return conn.execute("SELECT weekdays, start_time, end_time, checkin_grace_min FROM STAFF_SHIFT WHERE staff_id = ? "
                        "ORDER BY start_time", (staff_id,)).fetchall()


def on_shift(conn: sqlite3.Connection, staff_id: str, when: datetime) -> bool:
    row = conn.execute("SELECT role, on_duty FROM STAFF WHERE staff_id = ?", (staff_id,)).fetchone()
    if row is None:
        return False
    if row["role"] == "Doctor":
        return row["on_duty"] == 1
    return any(covers(s, when) for s in shifts(conn, staff_id))


def shift_text(conn: sqlite3.Connection, staff_id: str) -> str:
    """"07:00 – 19:00" (several shifts joined by " · "); "" when she has none."""
    return " · ".join(f"{s['start_time']} – {s['end_time']}" for s in shifts(conn, staff_id))


# UI reminder only, not a clinical limit (D-134, proposed): how long before her shift ends a nurse who still holds open
# cases is asked to hand them back or have them reassigned
SHIFT_END_NOTICE_MIN = 15


def shift_end(conn: sqlite3.Connection, staff_id: str, when: datetime) -> datetime | None:
    """When the nurse's time on shift ends: the end of the shift that covers `when`, carried on while another of her
    shifts starts right then (a day shift followed by a night shift is one stretch). None when she is not on shift,
    or when her shifts never end within a week."""
    rows = shifts(conn, staff_id)
    at = when
    for _ in range(14):
        shift = next((s for s in rows if covers(s, at)), None)
        if shift is None:
            return None if at == when else at
        h, m = (int(x) for x in shift["end_time"].split(":"))
        end = at.replace(hour=h, minute=m, second=0, microsecond=0)
        if end <= at:
            end += timedelta(days=1)
        if not any(covers(s, end) for s in rows):
            return end
        at = end
    return None


def _began(shift, when: datetime) -> datetime:
    """The start of this shift's occurrence that covers `when` (a night shift past midnight began the day before)."""
    h, m = (int(x) for x in shift["start_time"].split(":"))
    start = when.replace(hour=h, minute=m, second=0, microsecond=0)
    return start if start <= when else start - timedelta(days=1)


def shift_start(conn: sqlite3.Connection, staff_id: str, when: datetime) -> tuple[datetime, int] | None:
    """D-140 (proposed, BR-027): when the nurse's time on shift began, and the `checkin_grace_min` of the STAFF_SHIFT
    row that began it — the mirror of `shift_end` (a day shift that follows a night shift at once is one stretch).
    None when she is not on shift, or when her shifts never begin within a week (the demo nurse). The grace is read
    from STAFF_SHIFT only, never written here (§10 Q36, Pending SME)."""
    rows = shifts(conn, staff_id)
    shift = next((s for s in rows if covers(s, when)), None)
    if shift is None:
        return None
    for _ in range(14):
        start = _began(shift, when)
        before = start - timedelta(minutes=1)
        earlier = next((s for s in rows if covers(s, before)), None)
        if earlier is None:
            return start, shift["checkin_grace_min"]
        shift, when = earlier, before
    return None


def shift_began(conn: sqlite3.Connection, staff_id: str, when: datetime) -> datetime | None:
    """For the header notice of FR-044 (D-140, proposed): when her time on shift began or, when her shifts never begin
    within a week (the demo nurse), when the shift she is in now began. None when she is not on shift."""
    began = shift_start(conn, staff_id, when)
    if began is not None:
        return began[0]
    shift = next((s for s in shifts(conn, staff_id) if covers(s, when)), None)
    return _began(shift, when) if shift is not None else None


def nurses_on_shift(conn: sqlite3.Connection, when: datetime) -> list:
    rows = conn.execute("SELECT staff_id, full_name, is_head_nurse FROM STAFF WHERE role = 'Nurse' ORDER BY full_name").fetchall()
    return [r for r in rows if on_shift(conn, r["staff_id"], when)]


def head_nurse_on_shift(conn: sqlite3.Connection, when: datetime):
    return next((r for r in nurses_on_shift(conn, when) if r["is_head_nurse"]), None)


def doctor_on_duty(conn: sqlite3.Connection):
    return conn.execute("SELECT staff_id, full_name FROM STAFF WHERE role = 'Doctor' AND on_duty = 1 "
                        "AND availability = 'Available' ORDER BY full_name").fetchone()


def rules(conn: sqlite3.Connection) -> dict[str, dict]:
    """RESPONSE_RULE by level: take_within_min, act_within_min, doctor_after_min (Urgent only), interrupts."""
    return {r["level"]: dict(r) for r in conn.execute("SELECT * FROM RESPONSE_RULE")}
