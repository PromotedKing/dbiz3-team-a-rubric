"""The roster page — spec-CLI v1.14.0 FR-043, US-6 (D-168, proposed); feature specs/014-cli-roster-checkin, research
R11, R12.

Who works which shift this week (STAFF_SHIFT, the seed's stand-in for the hospital roster, §10 Q30) and who is working
now (BR-025: started, Away, not started, ended). Every state comes from `duty` and `assign`, so the page says what the
assignment rules see. Nothing here writes; D-169 (proposed, research R1): the route, like every clinical-web page, first
writes the due moves and the viewer's start of shift. No mother's data."""
import sqlite3
from datetime import datetime, timedelta

from .. import ui
from . import assign, duty

PRESENT, AWAY, NOT_STARTED, ENDED = "Present", "Away", "Not started", "Ended"


def week(conn: sqlite3.Connection, now: datetime, offset: int = 0) -> dict:
    """The grid of the week (Monday – Sunday) that holds `now`, or `offset` weeks later (D-182, proposed: "Previous week",
    "Next week"; STAFF_SHIFT repeats every week): one row per shift (start and end time) of the nurses'
    STAFF_SHIFT rows, ordered by start time; in each cell the nurses who work that shift that weekday (the head nurse
    marked). A night shift sits under the weekday it starts on (BR-019)."""
    monday = now.date() - timedelta(days=now.isoweekday() - 1) + timedelta(weeks=offset)
    days = [{"date": monday + timedelta(days=i), "weekday": i + 1, "today": monday + timedelta(days=i) == now.date()}
            for i in range(7)]
    shifts = conn.execute("""SELECT f.weekdays, f.start_time, f.end_time, s.staff_id, s.full_name, s.is_head_nurse
                             FROM STAFF_SHIFT f JOIN STAFF s ON s.staff_id = f.staff_id WHERE s.role = 'Nurse'
                             ORDER BY s.is_head_nurse DESC, s.full_name""").fetchall()
    short = short_names({r["staff_id"]: (r["full_name"], r["is_head_nurse"]) for r in shifts})
    rows = []
    for start, end in sorted({(r["start_time"], r["end_time"]) for r in shifts}):
        cells = []
        for d in days:
            cell, seen = [], set()
            for r in shifts:
                if (r["start_time"], r["end_time"]) == (start, end) and str(d["weekday"]) in r["weekdays"] and r["staff_id"] not in seen:
                    seen.add(r["staff_id"])
                    cell.append({"staff_id": r["staff_id"], "full_name": r["full_name"], "is_head_nurse": r["is_head_nurse"],
                                 "short": short.get(r["staff_id"])})
            cells.append(cell)
        rows.append({"start": start, "end": end, "night": end < start, "cells": cells})
    return {"from": days[0]["date"], "to": days[-1]["date"], "days": days, "rows": rows, "offset": offset}


def short_names(people: dict[str, tuple[str, int]]) -> dict[str, str]:
    """D-182 (proposed, look only): the names on the small chips of the grid — the head nurse's given name ("Yến"), the
    others with the initial of the middle name ("T. Lan"), a one-letter name with the family name ("Trần B"). Two nurses
    who would read the same keep their full names; the chip's title always holds the full name."""
    out = {}
    for sid, (name, head) in people.items():
        parts = ui.display_name(name).split()
        if len(parts) < 2:
            out[sid] = " ".join(parts)
        elif len(parts[-1]) == 1:
            out[sid] = f"{parts[0]} {parts[-1]}"
        else:
            out[sid] = parts[-1] if head else f"{parts[-2][0]}. {parts[-1]}"
    return {sid: ui.display_name(people[sid][0]) if list(out.values()).count(text) > 1 else text for sid, text in out.items()}


def mine(conn: sqlite3.Connection, staff_id: str, at: datetime) -> dict | None:
    """D-182 (proposed): the viewer's own shift for the strip above the grid — the STAFF_SHIFT row that covers `at` (its
    start and end, day or night), and the start of her next one. None when she has no shift at all."""
    rows = duty.shifts(conn, staff_id)
    if not rows:
        return None
    current = next((s for s in rows if duty.covers(s, at)), None)
    end = None
    if current is not None:
        h, m = (int(x) for x in current["end_time"].split(":"))
        end = at.replace(hour=h, minute=m, second=0, microsecond=0)
        end += timedelta(days=1) if end <= at else timedelta()
    after, starts = end or at, []
    for i in range(9):
        day = after.date() + timedelta(days=i)
        for s in rows:
            start = datetime.strptime(f"{day} {s['start_time']}", assign.DB_TIME)
            if str(day.isoweekday()) in s["weekdays"] and start >= after:
                starts.append(start)
    return {"current": dict(current) if current else None, "night": current is not None and current["end_time"] < current["start_time"],
            "end": end, "left": int((end - at).total_seconds() // 60) if end else None, "next": min(starts) if starts else None}


def now(conn: sqlite3.Connection, at: datetime) -> dict:
    """"Working now": each nurse on shift at `at` with her state since when — Ended (an Off row: she ended her shift),
    Away, Present (she started; with the minutes she was late when she started past the grace — D-169, R10), or Not
    started with the minutes she is late once past the grace (BR-027) — and her load in points against her cap (Not
    viewed + Viewed, BR-026 as amended by D-169, R9); and the doctor on duty, or None."""
    nurses = []
    for n in duty.nurses_on_shift(conn, at):
        sid = n["staff_id"]
        row, on = assign.presence(conn, sid, at), assign.started(conn, sid, at)
        if row is not None:
            what, since = (ENDED if row["status"] == "Off" else AWAY), row["since"]
        elif on is not None:
            what, since = PRESENT, on["since"]
        else:
            what, since = NOT_STARTED, None
        cap = conn.execute("SELECT max_load FROM STAFF WHERE staff_id = ?", (sid,)).fetchone()[0]
        late = assign.minutes_late(conn, sid, at) if what == NOT_STARTED else None
        if what == PRESENT:                                   # R10: how late she started, from her On row
            when = datetime.strptime(on["since"], assign.DB_TIME)
            began = duty.shift_start(conn, sid, when)
            if began is not None and when >= began[0] + timedelta(minutes=began[1]):
                late = int((when - began[0]).total_seconds() // 60)
        nurses.append({"staff_id": sid, "full_name": n["full_name"], "is_head_nurse": n["is_head_nurse"], "state": what,
                       "since": datetime.strptime(since, assign.DB_TIME) if since else None, "late_min": late,
                       "open": assign.open_cases(conn, sid), "load": assign.load(conn, sid), "cap": cap})
    doctor = duty.doctor_on_duty(conn)
    backup = conn.execute("SELECT staff_id, full_name FROM STAFF WHERE role = 'Doctor' AND backup_on_duty = 1 "
                          "AND availability = 'Available' ORDER BY full_name").fetchone()   # BR-028 (D-170, proposed)
    return {"nurses": nurses, "doctor": dict(doctor) if doctor else None, "backup": dict(backup) if backup else None}
