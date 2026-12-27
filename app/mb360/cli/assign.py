"""Automatic case assignment — spec-CLI v1.13.0 BR-023 – BR-026, FR-038 – FR-041 (D-167, proposed); feature
specs/013-cli-auto-assign, research R1 – R8 (R6 – R8 confirmed by the user on 19/12/2026).

Every new case is given to one nurse who is present (BR-023, BR-026). A case nobody acknowledges moves by itself:
once to a backup, then to the head nurse; with no head nurse present the doctor on duty answers for it (BR-024).
"Away" keeps a nurse's cases but gives her no new one; "End shift" hands her open cases over with a note; a shift that
ends without "End shift" hands them over without one (BR-025). A move that fell due is worked out when a page or an
action reads the case — no background job — and is written with the time it fell due, so reading twice writes nothing
more (FR-040). Time limits come from RESPONSE_RULE only (BR-017), the cap from STAFF.max_load (BR-026): no limit
is written here. Every assignment is one CASE_ASSIGNMENT row, and CARE_CASE.claimed_by / claimed_at always name the
nurse and the time of the latest row (data model N8).

D-168 (proposed; spec-CLI v1.14.0 FR-044, BR-025 as amended, BR-027; feature specs/014-cli-roster-checkin, research
R1 – R10): a nurse is present only once she has started her shift ("Start shift", a STAFF_PRESENCE On row); a nurse
on shift who has not started it `checkin_grace_min` minutes after it began (read from STAFF_SHIFT only) is absent, and
each open case she holds moves, worked out lazily like the moves above (reason "Absent").

D-169 (proposed; spec-CLI v1.15.0 FR-044 as amended, FR-045, BR-020, BR-023 – BR-026 notes; feature
specs/015-cli-assign-rules, research R1 – R20): her shift starts at her first request (`check_in`), never by a click;
with no nurse present a non-Urgent case goes to a nurse on the roster within the grace, an Urgent case to the doctor on
duty, then the responsible doctor, then every doctor; load is counted in points (RESPONSE_RULE.load_weight) against
STAFF.max_load; a case moves once to a backup after `take_within_min`, back to the head nurse when it is not handled
`act_within_min` after its anchor (its creation or the latest restart row), and from a head nurse who does nothing
within `take_within_min` the system gives it on ("Reassigned") itself; End shift is refused while nobody can take
over her cases.

D-170 (proposed; spec-CLI v1.16.0 BR-028, FR-046; feature specs/016-cli-doctor-overdue, research R1 – R9): an escalated
case its doctor has not handled (a doctor's response, or closing) `act_within_min` after it reached him goes to the head
nurse present ("Doctor overdue"), who gives it to another doctor — the doctor on duty, the backup doctor on duty, the
responsible doctor, else every doctor; the system does it when she does not within `take_within_min`, or at once with no
head nurse present."""
import sqlite3
import uuid
from datetime import datetime, timedelta

from . import duty

DB_TIME = "%Y-%m-%d %H:%M"
NEW_CASE, LATE, HANDED_BACK, SHIFT_END, HEAD_NURSE, TAKEN = "New case", "Late", "Handed back", "Shift end", "Head nurse", "Taken"
ABSENT = "Absent"                         # BR-027 (D-168, proposed)
REASSIGNED = "Reassigned"                 # D-169 (proposed): the system, when no head nurse gives it on (R17)
DOCTOR_ON_DUTY, RESPONSIBLE_DOCTOR, ALL_DOCTORS = "Doctor on duty", "Responsible doctor", "All doctors"   # D-169, R5
DOCTOR_STEPS = (DOCTOR_ON_DUTY, RESPONSIBLE_DOCTOR, ALL_DOCTORS)
RESTART = (HEAD_NURSE, REASSIGNED, SHIFT_END, ABSENT, TAKEN)   # R3: start the clock again (and a later "New case" row)
URGENT = "Urgent"
ESCALATED = "Escalated to doctor"
DOCTOR_OVERDUE, BACKUP_DOCTOR = "Doctor overdue", "Backup doctor"          # BR-028 (D-170, proposed)
GIVE_TO = (DOCTOR_ON_DUTY, BACKUP_DOCTOR, RESPONSIBLE_DOCTOR, ALL_DOCTORS)  # BR-028: who an escalated case goes on to
NOBODY_TAKES = "Nobody can take over your cases now. Tell the head nurse."   # BR-025 as amended by D-169 (R11)
OPEN = ("Not viewed", "Viewed")           # R8: a nurse's open cases; escalated cases are the doctor's (D-122)
NOTE_MAX = 500                            # spec-CLI §6 Case Assignment: VARCHAR(500) each
NOTE_MISSING = "Write a handover note for each open case before you end your shift"


def _text(when) -> str:
    return when if isinstance(when, str) else when.strftime(DB_TIME)


def _time(text: str) -> datetime:
    return datetime.strptime(text[:16], DB_TIME)


def _error(status: int, message: str):
    from . import actions          # local import: actions imports this module
    return actions.ActionError(status, message)


# ---------------------------------------------------------------- who is present (BR-025, research R2)

def _covering(conn, staff_id: str, when, statuses: tuple) -> sqlite3.Row | None:
    at = _text(when)
    marks = ", ".join("?" for _ in statuses)
    return conn.execute(f"""SELECT * FROM STAFF_PRESENCE WHERE staff_id = ? AND status IN ({marks}) AND since <= ?
                            AND (until IS NULL OR until > ?) ORDER BY since DESC LIMIT 1""",
                        (staff_id, *statuses, at, at)).fetchone()


def presence(conn: sqlite3.Connection, staff_id: str, when) -> sqlite3.Row | None:
    """Her STAFF_PRESENCE row covering `when` (Away or Off), None when there is none (header, Away / I'm back)."""
    return _covering(conn, staff_id, when, ("Away", "Off"))


def started(conn: sqlite3.Connection, staff_id: str, when) -> sqlite3.Row | None:
    """D-168 (proposed, FR-044): her On row covering `when` — she started her shift and has not ended it."""
    return _covering(conn, staff_id, when, ("On",))


def present(conn: sqlite3.Connection, staff_id: str, when) -> bool:
    """BR-025 as amended by D-168 (proposed): a nurse on shift (STAFF_SHIFT, BR-019) who started her shift (an On row
    covers the time) and is neither Away nor Off. A doctor is never present in this sense: cases go to nurses only."""
    row = conn.execute("SELECT role FROM STAFF WHERE staff_id = ?", (staff_id,)).fetchone()
    if row is None or row["role"] != "Nurse" or not duty.on_shift(conn, staff_id, when):
        return False
    return started(conn, staff_id, when) is not None and presence(conn, staff_id, when) is None


def minutes_late(conn: sqlite3.Connection, staff_id: str, when: datetime) -> int | None:
    """BR-027 (D-168, proposed): minutes since the start of her time on shift, for a nurse on shift who has neither
    started nor ended it `checkin_grace_min` minutes after it began (the grace is read from STAFF_SHIFT only); None
    otherwise — also for a nurse whose shifts never begin within a week (the demo nurse)."""
    began = duty.shift_start(conn, staff_id, when)
    if began is None or started(conn, staff_id, when) is not None or presence(conn, staff_id, when) is not None:
        return None
    start, grace = began
    if when < start + timedelta(minutes=grace):
        return None
    return int((when - start).total_seconds() // 60)


def absent_nurses(conn: sqlite3.Connection, when: datetime) -> list[dict]:
    """BR-027 (D-168, proposed; research R10): each nurse on shift who has not started it past the grace, with how many
    minutes since her time on shift began — the head nurse's banner line and the roster page."""
    out = []
    for n in duty.nurses_on_shift(conn, when):
        late = minutes_late(conn, n["staff_id"], when)
        if late is not None:
            out.append({"staff_id": n["staff_id"], "full_name": n["full_name"], "late_min": late})
    return out


def nurses_present(conn: sqlite3.Connection, when) -> list[sqlite3.Row]:
    """Every nurse for whom `present` holds: who started and is not Away or Off in one query, then her shift."""
    at = _text(when)
    rows = conn.execute("""SELECT s.staff_id, s.full_name, s.is_head_nurse, s.max_load FROM STAFF s WHERE s.role = 'Nurse'
                           AND EXISTS (SELECT 1 FROM STAFF_PRESENCE p WHERE p.staff_id = s.staff_id AND p.status = 'On'
                                       AND p.since <= ? AND (p.until IS NULL OR p.until > ?))
                           AND NOT EXISTS (SELECT 1 FROM STAFF_PRESENCE p WHERE p.staff_id = s.staff_id AND p.status IN ('Away', 'Off')
                                           AND p.since <= ? AND (p.until IS NULL OR p.until > ?))
                           ORDER BY s.full_name""", (at, at, at, at)).fetchall()
    return [r for r in rows if duty.on_shift(conn, r["staff_id"], when)]


def on_roster(conn: sqlite3.Connection, staff_id: str, when) -> bool:
    """D-169 (proposed, research R14): a nurse on shift who has not started this time on shift, is not Away or Off, and is
    not yet past `checkin_grace_min` (read from STAFF_SHIFT only). False when her shifts never begin within a week."""
    row = conn.execute("SELECT role FROM STAFF WHERE staff_id = ?", (staff_id,)).fetchone()
    if row is None or row["role"] != "Nurse" or not duty.on_shift(conn, staff_id, when):
        return False
    if started(conn, staff_id, when) is not None or presence(conn, staff_id, when) is not None:
        return False
    began = duty.shift_start(conn, staff_id, when)
    return began is not None and when < began[0] + timedelta(minutes=began[1])


def nurses_expected(conn: sqlite3.Connection, when) -> list[sqlite3.Row]:
    """R14: the nurses on the roster at `when` (on shift, not started yet, within the grace)."""
    rows = conn.execute("SELECT staff_id, full_name, is_head_nurse, max_load FROM STAFF WHERE role = 'Nurse' "
                        "ORDER BY full_name").fetchall()
    return [r for r in rows if on_roster(conn, r["staff_id"], when)]


def head_nurse_present(conn: sqlite3.Connection, when) -> sqlite3.Row | None:
    return next((r for r in nurses_present(conn, when) if r["is_head_nurse"]), None)


def open_cases(conn: sqlite3.Connection, staff_id: str, but: str | None = None) -> int:
    """R8: the Not viewed and Viewed cases she holds (`but`: leave this case out of the count)."""
    return conn.execute("SELECT COUNT(*) FROM CARE_CASE WHERE claimed_by = ? AND status IN (?, ?) AND case_id IS NOT ?",
                        (staff_id, *OPEN, but)).fetchone()[0]


def open_case_ids(conn: sqlite3.Connection, staff_id: str) -> list[str]:
    return [r[0] for r in conn.execute("SELECT case_id FROM CARE_CASE WHERE claimed_by = ? AND status IN (?, ?) "
                                       "ORDER BY created_at, case_id", (staff_id, *OPEN))]


def load(conn: sqlite3.Connection, staff_id: str, but: str | None = None) -> int:
    """BR-026 as amended by D-169 (proposed, research R9): her load in points — the RESPONSE_RULE `load_weight` of the
    level of each open case she holds (Not viewed and Viewed); `but` leaves one case out. No weight is written here."""
    weights = {level: rule["load_weight"] for level, rule in duty.rules(conn).items()}
    held = conn.execute("SELECT case_id FROM CARE_CASE WHERE claimed_by = ? AND status IN (?, ?) AND case_id IS NOT ?",
                        (staff_id, *OPEN, but)).fetchall()
    return sum(weights.get(_level(conn, r[0]), 0) for r in held)


def over_cap(conn: sqlite3.Connection, when) -> list[dict]:
    """BR-026: the nurses present whose load is above their cap (only when every nurse was at it), in points (D-169)."""
    out = []
    for n in nurses_present(conn, when):
        points = load(conn, n["staff_id"])
        if points > n["max_load"]:
            out.append({"staff_id": n["staff_id"], "full_name": n["full_name"], "load": points, "cap": n["max_load"]})
    return out


# ---------------------------------------------------------------- choosing the nurse (BR-023, BR-026, research R3)

def choose(conn: sqlite3.Connection, user_id: str, when, exclude=(), skip_head: bool = False,
           case_id: str | None = None, roster: bool = False) -> tuple[str | None, bool]:
    """(nurse, over_cap): among the nurses present, (1) the nurse who holds an open case of this mother, (2) else the
    lowest load in points (D-169, R9) — on a tie the nurse who most recently held a case of this mother, then by name.
    With `roster` and nobody present, the same order among the nurses on the roster (D-169, R14). The head nurse only
    when she is the only one (never with `skip_head`). A nurse at her cap is skipped unless all are at it; then the
    least loaded is chosen and `over_cap` is True. (None, False) when nobody is found."""
    cands = [n for n in nurses_present(conn, when) if n["staff_id"] not in exclude]
    if not cands and roster:
        cands = [n for n in nurses_expected(conn, when) if n["staff_id"] not in exclude]
    staff = [n for n in cands if not n["is_head_nurse"]]
    if staff or skip_head:
        cands = staff
    if not cands:
        return None, False
    points = {n["staff_id"]: load(conn, n["staff_id"], but=case_id) for n in cands}
    room = [n for n in cands if points[n["staff_id"]] < n["max_load"]]
    pool = room or cands
    hers = {r[0] for r in conn.execute("SELECT claimed_by FROM CARE_CASE WHERE user_id = ? AND status IN (?, ?) "
                                       "AND claimed_by IS NOT NULL AND case_id IS NOT ?", (user_id, *OPEN, case_id))}
    pool = [n for n in pool if n["staff_id"] in hers] or pool
    recent = dict(conn.execute("""SELECT a.staff_id, MAX(a.assigned_at) FROM CASE_ASSIGNMENT a
                                  JOIN CARE_CASE c ON c.case_id = a.case_id
                                  WHERE c.user_id = ? AND a.staff_id IS NOT NULL GROUP BY a.staff_id""", (user_id,)).fetchall())
    pool = sorted(pool, key=lambda n: n["full_name"])
    pool.sort(key=lambda n: recent.get(n["staff_id"]) or "", reverse=True)
    pool.sort(key=lambda n: points[n["staff_id"]])
    return pool[0]["staff_id"], not room


# ---------------------------------------------------------------- recording (data model N8, research R4)

def record(conn: sqlite3.Connection, case_id: str, staff_id: str | None, at, reason: str, by: str | None = None,
           note: tuple | None = None, acknowledged=None) -> None:
    """One CASE_ASSIGNMENT row, and CARE_CASE.claimed_by / claimed_at set to its nurse and time (both empty when
    nobody). D-170 (proposed, R3): for an escalated case the nurse stays; a doctor row sets `assigned_doctor_id`
    instead (empty for every doctor), and "Doctor overdue" changes neither. The caller commits."""
    escalated = conn.execute("SELECT status FROM CARE_CASE WHERE case_id = ?", (case_id,)).fetchone()[0] == ESCALATED
    at = _text(at)
    status, done, nxt = note if note else (None, None, None)
    conn.execute("""INSERT INTO CASE_ASSIGNMENT (assignment_id, case_id, staff_id, assigned_at, reason, assigned_by,
                        acknowledged_at, handover_status, handover_done, handover_next) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                 (str(uuid.uuid4()), case_id, staff_id, at, reason, by, _text(acknowledged) if acknowledged else None,
                  status, done, nxt))
    if escalated and reason in GIVE_TO + (DOCTOR_OVERDUE,):
        if reason in GIVE_TO:
            conn.execute("UPDATE CARE_CASE SET assigned_doctor_id = ? WHERE case_id = ?", (staff_id, case_id))
        return
    conn.execute("UPDATE CARE_CASE SET claimed_by = ?, claimed_at = ? WHERE case_id = ?",
                 (staff_id, at if staff_id else None, case_id))


def rows(conn: sqlite3.Connection, case_id: str) -> list[sqlite3.Row]:
    """The case's assignments, oldest first, with the nurse's and the head nurse's names (FR-042)."""
    return conn.execute("""SELECT a.*, s.full_name AS name, s.is_head_nurse, b.full_name AS by_name
                           FROM CASE_ASSIGNMENT a LEFT JOIN STAFF s ON s.staff_id = a.staff_id
                           LEFT JOIN STAFF b ON b.staff_id = a.assigned_by
                           WHERE a.case_id = ? ORDER BY a.assigned_at, a.rowid""", (case_id,)).fetchall()


def latest(conn: sqlite3.Connection, case_id: str) -> sqlite3.Row | None:
    found = rows(conn, case_id)
    return found[-1] if found else None


def acknowledged(conn: sqlite3.Connection, case) -> bool:
    """The current assignment is acknowledged. A case from before D-167 (no row) counts as acknowledged once viewed."""
    last = latest(conn, case["case_id"])
    return last["acknowledged_at"] is not None if last else case["status"] != "Not viewed"


def acknowledge(conn: sqlite3.Connection, case_id: str, staff_id: str, at) -> bool:
    """Marks the current assignment acknowledged when it is hers and not yet acknowledged (BR-024). The caller commits."""
    last = latest(conn, case_id)
    if last is None or last["staff_id"] != staff_id or last["acknowledged_at"] is not None:
        return False
    conn.execute("UPDATE CASE_ASSIGNMENT SET acknowledged_at = ? WHERE assignment_id = ?",
                 (max(_text(at), last["assigned_at"]), last["assignment_id"]))
    return True


def offered(conn: sqlite3.Connection, case, staff_id: str, when) -> bool:
    """D-203 (proposed, BR-023 / BR-024 as amended): an Urgent case the system gave to another nurse and nobody has
    acknowledged is offered to every nurse present at once; the first to accept holds it. Not a case the head nurse gave to
    someone, one handed back, or one that has gone up to the head nurse or a doctor."""
    if case["status"] not in OPEN or case["claimed_by"] in (None, staff_id):
        return False
    last = latest(conn, case["case_id"])
    if last is None or last["acknowledged_at"] is not None or last["is_head_nurse"] or \
            last["reason"] not in (NEW_CASE, LATE, SHIFT_END, ABSENT) or _level(conn, case["case_id"]) != URGENT:
        return False
    return any(n["staff_id"] == staff_id and not n["is_head_nurse"] for n in nurses_present(conn, when))


def offered_to(conn: sqlite3.Connection, staff_id: str, when) -> list[str]:
    """The cases `offered` to her now, oldest first."""
    return [c["case_id"] for c in conn.execute("SELECT * FROM CARE_CASE WHERE status IN (?, ?) AND claimed_by IS NOT NULL "
                                               "ORDER BY created_at, case_id", OPEN).fetchall() if offered(conn, c, staff_id, when)]


def assign_new(conn: sqlite3.Connection, case_id: str, now: datetime) -> str | None:
    """FR-038: the new case goes to one nurse present (BR-023); inside the caller's transaction. D-169 (proposed): with
    no nurse present, an Urgent case goes to the doctor on duty, else to every doctor (R5); a case that is not Urgent to a
    nurse on the roster (R14), else to nobody."""
    user = conn.execute("SELECT user_id FROM CARE_CASE WHERE case_id = ?", (case_id,)).fetchone()[0]
    nurse, _ = choose(conn, user, now, case_id=case_id)
    if nurse is None:
        if _level(conn, case_id) == URGENT:
            doctor, why = _doctor_first(conn)
            record(conn, case_id, doctor, now, why)
            return None
        nurse, _ = choose(conn, user, now, case_id=case_id, roster=True)
    record(conn, case_id, nurse, now, NEW_CASE)
    return nurse


# ---------------------------------------------------------------- lazy moves (BR-024, BR-025, FR-040; D-169 R2 – R18)

def _level(conn, case_id: str) -> str | None:
    from . import queue            # local import: queue imports actions, which imports this module
    return queue.level(conn, case_id)


def _left_shift(conn, staff_id: str, since: datetime) -> datetime:
    """When the nurse who got the case at `since` stopped being on shift (her stretch may run past midnight)."""
    if not duty.on_shift(conn, staff_id, since):
        return since
    return duty.shift_end(conn, staff_id, since) or datetime.max


def _absent_at(conn, staff_id: str, since: datetime) -> datetime | None:
    """BR-027 (D-168, proposed; research R7): when the nurse who got the case at `since` is absent in that time on
    shift — `checkin_grace_min` after it began, or `since` itself when later — if she has neither started nor ended it
    by then; None when that never happens in this time on shift (her shifts never begin within a week: the demo nurse)."""
    if not duty.on_shift(conn, staff_id, since):
        return None
    began = duty.shift_start(conn, staff_id, since)
    if began is None:
        return None
    start, grace = began
    at = max(since, start + timedelta(minutes=grace))
    end = duty.shift_end(conn, staff_id, since)
    if end is not None and at >= end:
        return None
    if started(conn, staff_id, at) is not None or presence(conn, staff_id, at) is not None:
        return None
    return at


def _first_present(conn, since: datetime, now: datetime, roster: bool = False) -> datetime | None:
    """The first moment from `since` to `now` when a nurse is present — or, with `roster`, on the roster (R14): `since`
    itself, a shift start, the end of an Away / Off row, or a nurse's start of shift."""
    moments = {since}
    for s in conn.execute("SELECT f.weekdays, f.start_time FROM STAFF_SHIFT f JOIN STAFF s ON s.staff_id = f.staff_id "
                          "WHERE s.role = 'Nurse'"):
        h, m = (int(x) for x in s["start_time"].split(":"))
        day = since.date()
        while day <= now.date():
            start = datetime(day.year, day.month, day.day, h, m)
            if str(day.isoweekday()) in s["weekdays"] and since < start <= now:
                moments.add(start)
            day += timedelta(days=1)
    for (until,) in conn.execute("SELECT until FROM STAFF_PRESENCE WHERE until > ? AND until <= ?", (_text(since), _text(now))):
        moments.add(_time(until))
    for (start,) in conn.execute("SELECT since FROM STAFF_PRESENCE WHERE status = 'On' AND since > ? AND since <= ?",
                                 (_text(since), _text(now))):
        moments.add(_time(start))
    return next((t for t in sorted(moments) if nurses_present(conn, t) or (roster and nurses_expected(conn, t))), None)


def _doctor_first(conn) -> tuple[str | None, str]:
    """R5: the first doctor step — the doctor on duty (on duty and Available), else every doctor."""
    doctor = duty.doctor_on_duty(conn)
    return (doctor["staff_id"], DOCTOR_ON_DUTY) if doctor is not None else (None, ALL_DOCTORS)


def _doctor_next(conn, case, doctor: str | None, reason: str, at: datetime) -> tuple[str | None, str]:
    """R5: after "Doctor on duty" the mother's responsible doctor when he is Available and not the same doctor, else
    every doctor; after "Responsible doctor", every doctor."""
    if reason == DOCTOR_ON_DUTY:
        from . import actions      # local import: actions imports this module
        resp = actions.responsible_doctor(conn, case["user_id"], at.date())
        row = conn.execute("SELECT availability FROM STAFF WHERE staff_id = ?", (resp,)).fetchone() if resp else None
        if row is not None and resp != doctor and row["availability"] == "Available":
            return resp, RESPONSIBLE_DOCTOR
    return None, ALL_DOCTORS


def _anchor(found: list, urgent: bool) -> int | None:
    """R2 / R3: the latest row that starts the clock again — None while the case's first assignment holds (the clock
    counts from the creation of the case). D-203 (proposed): "Taken" by the first nurse to accept an Urgent case
    offered to all does not start it again — the mother has waited since she sent it."""
    for i in range(len(found) - 1, -1, -1):
        if urgent and i and found[i]["reason"] == TAKEN and found[i - 1]["staff_id"] and not found[i - 1]["acknowledged_at"]:
            continue
        if found[i]["reason"] in RESTART or (found[i]["reason"] == NEW_CASE and i > 0):
            return i
    return None


def _handled(conn, case_id: str, since: datetime) -> bool:
    """R4: a response to the mother sent at or after `since` (escalating or closing ends the nurse's part anyway)."""
    return conn.execute("SELECT 1 FROM STAFF_RESPONSE WHERE case_id = ? AND sent_at >= ?",
                        (case_id, _text(since))).fetchone() is not None


def _backup_used(found: list) -> bool:
    """R2: step (a) happens once per case — a "Late" move to a nurse who is not the head nurse, or the doctor on duty as a
    lone nurse's backup."""
    return any((r["reason"] == LATE and not r["is_head_nurse"]) or r["reason"] == DOCTOR_ON_DUTY for r in found)


def _doctors_began_alone(conn, found: list) -> bool:
    """R18: the doctor steps now running began while no nurse was present."""
    i = len(found) - 1
    while i > 0 and found[i - 1]["reason"] in DOCTOR_STEPS:
        i -= 1
    if i == 0:                            # `assign_new` starts with a doctor only then; a nurse may arrive in the same minute
        return True
    return not nurses_present(conn, _time(found[i]["assigned_at"]))


def _system(conn, case, found: list, at: datetime, urgent: bool):
    """R17: the system decides — an Urgent case to the doctor on duty, else every doctor; a case that is not Urgent to
    the least loaded nurse present other than the head nurses, its nurse and the nurse who held it before
    ("Reassigned", R7), else the doctor on duty, else every doctor."""
    if not urgent:
        holder = case["claimed_by"]
        before = next((r["staff_id"] for r in reversed(found[:-1]) if r["staff_id"] and r["staff_id"] != holder), None)
        nurse, _ = choose(conn, case["user_id"], at, exclude={holder, before}, skip_head=True, case_id=case["case_id"])
        if nurse is not None:
            return at, nurse, REASSIGNED, None
    doctor, why = _doctor_first(conn)
    return at, doctor, why, None


def _to_head_nurse(conn, case, found: list, at: datetime, urgent: bool):
    """R17: back to the head nurse present ("Late") when she is not the nurse holding it; otherwise the system."""
    head = head_nurse_present(conn, at)
    if head is not None and head["staff_id"] != case["claimed_by"]:
        return at, head["staff_id"], LATE, None
    return _system(conn, case, found, at, urgent)


# ---------------------------------------------------------------- a case a doctor does not answer in time (BR-028, D-170)

def _escalated_at(conn, case_id: str) -> datetime | None:
    row = conn.execute("SELECT MAX(changed_at) FROM CASE_STATUS_HISTORY WHERE case_id = ? AND status = ?",
                       (case_id, ESCALATED)).fetchone()
    return _time(row[0]) if row and row[0] else None


def doctor_window(conn: sqlite3.Connection, case) -> tuple[str, datetime, str | None] | None:
    """R2, R3: ("doctor", anchor, reason) while a doctor has the escalated case — the anchor is the escalation (or his
    take-over), or the latest move to a doctor after it; ("head", since, None) while it waits for the head nurse after
    "Doctor overdue". None for a case that is not escalated."""
    if case["status"] != ESCALATED:
        return None
    esc = _escalated_at(conn, case["case_id"])
    if esc is None:
        return None
    last = None
    for r in rows(conn, case["case_id"]):
        if r["reason"] in GIVE_TO + (DOCTOR_OVERDUE,) and _time(r["assigned_at"]) >= esc:
            last = r
    if last is not None and last["reason"] == DOCTOR_OVERDUE:
        return "head", _time(last["assigned_at"]), None
    return "doctor", (_time(last["assigned_at"]) if last is not None else esc), (last["reason"] if last is not None else None)


def _doctor_handled(conn, case_id: str, since: datetime) -> bool:
    """R1: a doctor's response to the mother sent at or after `since` (closing ends the doctor's part anyway)."""
    return conn.execute("SELECT 1 FROM STAFF_RESPONSE WHERE case_id = ? AND responder_role = 'Doctor' AND sent_at >= ?",
                        (case_id, _text(since))).fetchone() is not None


def other_doctor(conn: sqlite3.Connection, case, late: str | None, at: datetime) -> tuple[str | None, str]:
    """R4: who an escalated case its doctor `late` did not answer in time goes to — the doctor on duty, else the backup
    doctor on duty, else the mother's responsible doctor (each Available and not `late`), else every doctor."""
    doctor = duty.doctor_on_duty(conn)
    if doctor is not None and doctor["staff_id"] != late:
        return doctor["staff_id"], DOCTOR_ON_DUTY
    backup = conn.execute("SELECT staff_id FROM STAFF WHERE role = 'Doctor' AND backup_on_duty = 1 AND availability = 'Available' "
                          "AND staff_id IS NOT ? ORDER BY full_name", (late,)).fetchone()
    if backup is not None:
        return backup["staff_id"], BACKUP_DOCTOR
    from . import actions          # local import: actions imports this module
    resp = actions.responsible_doctor(conn, case["user_id"], at.date())
    row = conn.execute("SELECT availability FROM STAFF WHERE staff_id = ?", (resp,)).fetchone() if resp else None
    if row is not None and resp != late and row["availability"] == "Available":
        return resp, RESPONSIBLE_DOCTOR
    return None, ALL_DOCTORS


def _doctor_due(conn, case, now: datetime):
    """BR-028: the next move of an escalated case, or None. Not handled `act_within_min` after the anchor → the head
    nurse present ("Doctor overdue"), else the system gives it on; the head nurse who does not give it on within
    `take_within_min` → the system gives it on (R6). At "All doctors" it stays (R5)."""
    window = doctor_window(conn, case)
    rule = duty.rules(conn).get(_level(conn, case["case_id"]) or "")
    if window is None or rule is None:
        return None
    kind, since, reason = window
    if _doctor_handled(conn, case["case_id"], since):
        return None
    if kind == "head":
        at = since + timedelta(minutes=rule["take_within_min"])
        return (at, *other_doctor(conn, case, case["assigned_doctor_id"], at), None) if at <= now else None
    if reason == ALL_DOCTORS:
        return None
    at = since + timedelta(minutes=rule["act_within_min"])
    if at > now:
        return None
    head = head_nurse_present(conn, at)
    if head is not None:
        return at, head["staff_id"], DOCTOR_OVERDUE, None
    return (at, *other_doctor(conn, case, case["assigned_doctor_id"], at), None)


def waiting_for_head(conn: sqlite3.Connection, case) -> bool:
    """FR-046: the escalated case waits for the head nurse to give it to another doctor."""
    window = doctor_window(conn, case)
    return window is not None and window[0] == "head" and not _doctor_handled(conn, case["case_id"], window[1])


def left_to_give(conn: sqlite3.Connection, case, now: datetime) -> int | None:
    """R6: minutes left before the system gives on a case waiting for the head nurse; None when it is not waiting."""
    if not waiting_for_head(conn, case):
        return None
    rule = duty.rules(conn).get(_level(conn, case["case_id"]) or "")
    if rule is None:
        return None
    due = doctor_window(conn, case)[1] + timedelta(minutes=rule["take_within_min"])
    return max(0, int((due - now).total_seconds() // 60))


def _due(conn, case, now: datetime):
    """The next move of this case that fell due at or before `now`: (at, staff, reason, note), or None."""
    if case["status"] == ESCALATED:
        return _doctor_due(conn, case, now)
    if case["status"] not in OPEN:
        return None
    found = rows(conn, case["case_id"])
    last = found[-1] if found else None
    holder, user, case_id = case["claimed_by"], case["user_id"], case["case_id"]
    since = _time(last["assigned_at"] if last else case["claimed_at"] or case["created_at"])
    level = _level(conn, case_id)
    urgent = level == URGENT
    rule = duty.rules(conn).get(level) if level else None
    reason = last["reason"] if last else None
    if reason in DOCTOR_STEPS:            # R5, R18: a doctor has it, or every doctor
        events = []
        if _doctors_began_alone(conn, found):
            at = _first_present(conn, since, now)
            if at is not None:
                events.append((at, 0, (at, choose(conn, user, at, case_id=case_id)[0], NEW_CASE, None)))
        if reason != ALL_DOCTORS and rule:
            at = since + timedelta(minutes=rule["take_within_min"])
            if at <= now:
                events.append((at, 1, (at, *_doctor_next(conn, case, holder, reason, at), None)))
        return min(events)[2] if events else None
    if holder is None:                    # nobody: the first nurse present gets it (BR-023), or on the roster (R14)
        at = _first_present(conn, since, now, roster=not urgent)
        if urgent and (at is None or at > since):
            return (since, *_doctor_first(conn), None)        # an Urgent case never waits with nobody (R5, R11)
        if at is None:
            return None
        nurse, _ = choose(conn, user, at, case_id=case_id, roster=not urgent)
        if reason == SHIFT_END:           # the handover reaches a nurse, with the note
            note = (last["handover_status"], last["handover_done"], last["handover_next"]) if last["handover_status"] else None
            return at, nurse, SHIFT_END, note
        if reason == ABSENT:              # BR-027: still "Absent" when it reaches a nurse
            return at, nurse, ABSENT, None
        return at, nurse, NEW_CASE, None
    events = []
    left = _left_shift(conn, holder, since)          # BR-025: her shift ended without "End shift"
    if left <= now:
        events.append((left, 0, "left"))
    gone = _absent_at(conn, holder, since)           # BR-027 (D-168): she has not started her shift past the grace
    if gone is not None and gone <= now:
        events.append((gone, 1, "absent"))
    if rule:
        take, act = timedelta(minutes=rule["take_within_min"]), timedelta(minutes=rule["act_within_min"])
        acked = last["acknowledged_at"] is not None if last else case["status"] != "Not viewed"
        mark = _anchor(found, urgent)
        anchor = _time(case["created_at"]) if mark is None else _time(found[mark]["assigned_at"])
        if reason == LATE and last["is_head_nurse"]:                          # R16: the head nurse's window
            if not _handled(conn, case_id, since) and since + take <= now:
                events.append((since + take, 2, "system"))
        elif not _handled(conn, case_id, anchor):
            if mark is None:                                                  # R15: the clock of the creation
                if not acked and not _backup_used(found) and since + take <= now:
                    events.append((since + take, 2, "backup"))                # (a)
            elif not acked and since + take <= now:                           # after a restart: acknowledge in time
                events.append((since + take, 2, "head"))
            at = max(anchor + act, since)                                     # (b): handle in time
            if at <= now:
                events.append((at, 3, "head"))
    for at, _, kind in sorted(events):
        if kind in ("left", "absent"):
            nurse, _ = choose(conn, user, at, exclude={holder}, case_id=case_id, roster=not urgent)
            return at, nurse, SHIFT_END if kind == "left" else ABSENT, None
        if kind == "backup":
            backup, _ = choose(conn, user, at, exclude={holder}, skip_head=True, case_id=case_id)
            if backup is not None:
                return at, backup, LATE, None
            alone = present(conn, holder, at) and not [n for n in nurses_present(conn, at) if n["staff_id"] != holder]
            doctor = duty.doctor_on_duty(conn) if alone else None             # R8: a lone nurse's backup
            if doctor is not None:
                return at, doctor["staff_id"], DOCTOR_ON_DUTY, None
            continue                     # no backup: step (a) is skipped
        if kind == "head":
            return _to_head_nurse(conn, case, found, at, urgent)
        return _system(conn, case, found, at, urgent)
    return None


def settle(conn: sqlite3.Connection, case_id: str, now: datetime) -> int:
    """Writes every move of the case that fell due by `now`, each at its own time; returns how many. Commits when it
    wrote something; a second call writes nothing. D-171 (proposed, research R8): nothing while the demo build replays past
    staff events — the first request afterwards writes what fell due by then."""
    from . import actions          # local import: actions imports this module
    if actions._REPLAY:
        return 0
    written = 0
    for _ in range(48):
        case = conn.execute("SELECT * FROM CARE_CASE WHERE case_id = ?", (case_id,)).fetchone()
        step = _due(conn, case, now) if case is not None else None
        if step is None:
            break
        at, staff, reason, note = step
        record(conn, case_id, staff, at, reason, note=note)
        written += 1
    if written:
        conn.commit()
    return written


def settle_all(conn: sqlite3.Connection, now: datetime) -> int:
    ids = [r[0] for r in conn.execute("SELECT case_id FROM CARE_CASE WHERE status IN (?, ?, ?) ORDER BY created_at, case_id",
                                       OPEN + (ESCALATED,))]
    return sum(settle(conn, case_id, now) for case_id in ids)


def _window(conn, case, now: datetime) -> tuple[str, int] | None:
    found = rows(conn, case["case_id"]) if case["status"] in OPEN and case["claimed_by"] is not None else []
    if not found or found[-1]["reason"] in DOCTOR_STEPS:
        return None
    last = found[-1]
    rule = duty.rules(conn).get(_level(conn, case["case_id"]) or "")
    if rule is None:
        return None
    due = _time(last["assigned_at"]) + timedelta(minutes=rule["take_within_min"])
    left = max(0, int((due - now).total_seconds() // 60))
    if last["reason"] == LATE and last["is_head_nurse"]:
        return None if _handled(conn, case["case_id"], _time(last["assigned_at"])) else ("system", left)
    mark = _anchor(found, _level(conn, case["case_id"]) == URGENT)
    anchor = _time(case["created_at"]) if mark is None else _time(found[mark]["assigned_at"])
    if mark is None and not last["acknowledged_at"] and not _backup_used(found) and not _handled(conn, case["case_id"], anchor):
        return "backup", left
    return None


def left_to_backup(conn: sqlite3.Connection, case, now: datetime) -> int | None:
    """Minutes left before the case moves to a backup (step (a)), for the nurse it is assigned to; None when it will
    not move that way (acknowledged, handled, step (a) already used, or after a restart — R2, R15)."""
    window = _window(conn, case, now)
    return window[1] if window and window[0] == "backup" else None


def left_to_system(conn: sqlite3.Connection, case, now: datetime) -> int | None:
    """R16: minutes left before the system reassigns a case that went back to the head nurse, while she has not given
    it on or handled it."""
    window = _window(conn, case, now)
    return window[1] if window and window[0] == "system" else None


# ---------------------------------------------------------------- limits and reminders on the page (D-171, proposed)

def limit(conn: sqlite3.Connection, case_id: str, now: datetime) -> dict | None:
    """Research R4 of specs/017-cli-canvas-ui: the limit running on a case now, or None when none runs (handled, resolved,
    or every doctor has it). `kind`: "take" — to be acknowledged (or taken, or given on by the head nurse) by `due`;
    "act" — acknowledged by its nurse, to be handled by `due` (BR-024 (b), clock from `start`); "doctor" — escalated, its
    doctor to answer by `due` (BR-028). `holder`: who the limit is on. Every number from RESPONSE_RULE of its level."""
    case = conn.execute("SELECT * FROM CARE_CASE WHERE case_id = ?", (case_id,)).fetchone()
    if case is None:
        return None
    level = _level(conn, case_id)
    rule = duty.rules(conn).get(level or "")
    if rule is None:
        return None
    take, act = rule["take_within_min"], rule["act_within_min"]
    out = {"level": level, "every": take, "until": act, "interrupts": rule["interrupts"]}
    if case["status"] == ESCALATED:
        window = doctor_window(conn, case)
        if window is None or _doctor_handled(conn, case_id, window[1]):
            return None
        kind, since, reason = window
        if kind == "head":
            head = latest(conn, case_id)
            return dict(out, kind="take", start=since, due=since + timedelta(minutes=take), holder=head["staff_id"] if head else None)
        if reason == ALL_DOCTORS:
            return None
        return dict(out, kind="doctor", start=since, due=since + timedelta(minutes=act), holder=case["assigned_doctor_id"])
    if case["status"] not in OPEN:
        return None
    found = rows(conn, case_id)
    last = found[-1] if found else None
    since = _time(last["assigned_at"] if last else case["claimed_at"] or case["created_at"])
    holder = case["claimed_by"]
    acked = last["acknowledged_at"] is not None if last else case["status"] != "Not viewed"
    take_by = dict(out, kind="take", start=since, due=since + timedelta(minutes=take), holder=holder)
    if holder is None or (last is not None and last["reason"] in DOCTOR_STEPS):
        return None if last is not None and last["reason"] == ALL_DOCTORS else take_by
    if last is not None and last["reason"] == LATE and last["is_head_nurse"]:               # R16: the head nurse's window
        return None if _handled(conn, case_id, since) else take_by
    mark = _anchor(found, level == URGENT)
    anchor = _time(case["created_at"]) if mark is None else _time(found[mark]["assigned_at"])
    if not acked:
        return take_by
    if _handled(conn, case_id, anchor):
        return None
    return dict(out, kind="act", start=anchor, due=max(anchor + timedelta(minutes=act), since), holder=holder)


def _reminder(found: dict, now: datetime) -> dict:
    """BR-029: reminders at start + k × every (k ≥ 1) while before start + until — how many fell due, the next one, and
    the minutes left before the case moves on."""
    every, until = found["every"], found["until"]
    last_k = -(-until // every) - 1
    shown = max(0, min(int((now - found["start"]).total_seconds() // 60) // every, last_k))
    return dict(found, shown=shown,
                next_at=found["start"] + timedelta(minutes=(shown + 1) * every) if shown < last_k else None,
                left=int((found["due"] - now).total_seconds() // 60))


def reminders(conn: sqlite3.Connection, staff_id: str, now: datetime) -> list[dict]:
    """FR-047, BR-029 (D-171, proposed): the cases this staff member holds and has not handled — the nurse after she
    acknowledged it, the doctor of an escalated case — each with its reminder times. Nothing is written."""
    ids = [r[0] for r in conn.execute(
        """SELECT case_id FROM CARE_CASE WHERE (claimed_by = ? AND status IN (?, ?)) OR (assigned_doctor_id = ? AND status = ?)
           ORDER BY created_at, case_id""", (staff_id, *OPEN, staff_id, ESCALATED))]
    out = []
    for case_id in ids:
        found = limit(conn, case_id, now)
        if found is not None and found["kind"] in ("act", "doctor") and found["holder"] == staff_id:
            out.append(dict(_reminder(found, now), case_id=case_id))
    return out


# ---------------------------------------------------------------- the start of shift, Away, I'm back, End shift

def check_in(conn: sqlite3.Connection, staff_id: str, now: datetime) -> bool:
    """FR-044 as amended by D-169 (proposed, research R1): the first request of a nurse on shift who has neither started
    nor ended this time on shift starts it — the moves due before her start are written first, then her On row (until
    the end of her time on shift; empty when her shifts never end within a week), then the moves her arrival makes due
    (a waiting case reaches her). Nothing for a doctor, off shift, after End shift or while the demo build replays past
    events. True when it wrote her start."""
    from . import actions          # local import: actions imports this module
    if actions._REPLAY:
        return False
    row = conn.execute("SELECT role FROM STAFF WHERE staff_id = ?", (staff_id,)).fetchone()
    if row is None or row["role"] != "Nurse" or not duty.on_shift(conn, staff_id, now):
        return False
    if started(conn, staff_id, now) is not None:
        return False
    if (row := presence(conn, staff_id, now)) is not None and row["status"] == "Off":
        return False
    settle_all(conn, now)
    end = duty.shift_end(conn, staff_id, now)
    conn.execute("INSERT INTO STAFF_PRESENCE (presence_id, staff_id, status, since, until) VALUES (?, ?, 'On', ?, ?)",
                 (str(uuid.uuid4()), staff_id, _text(now), _text(end) if end else None))
    conn.commit()
    settle_all(conn, now)
    return True


def _nurse(conn, staff_id: str, now: datetime) -> None:
    row = conn.execute("SELECT role FROM STAFF WHERE staff_id = ?", (staff_id,)).fetchone()
    if row is None:
        raise _error(404, "Unknown staff member")
    if row["role"] != "Nurse":
        raise _error(403, "Only a nurse can do this")
    if not duty.on_shift(conn, staff_id, now):
        raise _error(403, "You are not on shift: you can only view cases")


def away(conn: sqlite3.Connection, staff_id: str, now: datetime) -> None:
    """"Step away": she keeps her cases and their limits, and gets no new case until "I'm back"."""
    _nurse(conn, staff_id, now)
    check_in(conn, staff_id, now)
    if presence(conn, staff_id, now) is not None:
        raise _error(409, "Not possible now")
    conn.execute("INSERT INTO STAFF_PRESENCE (presence_id, staff_id, status, since, until) VALUES (?, ?, 'Away', ?, NULL)",
                 (str(uuid.uuid4()), staff_id, _text(now)))
    conn.commit()


def back(conn: sqlite3.Connection, staff_id: str, now: datetime) -> None:
    """"I'm back": closes her open Away row."""
    _nurse(conn, staff_id, now)
    row = presence(conn, staff_id, now)
    if row is None or row["status"] != "Away":
        raise _error(409, "Not possible now")
    until = max(now, _time(row["since"]) + timedelta(minutes=1))       # the row lasts at least one minute
    conn.execute("UPDATE STAFF_PRESENCE SET until = ? WHERE presence_id = ?", (_text(until), row["presence_id"]))
    conn.commit()


def _someone_takes_over(conn, staff_id: str, now: datetime, end: datetime) -> bool:
    """R11: another nurse is present or on shift now, or on shift at the end of her time on shift."""
    nurses = [r[0] for r in conn.execute("SELECT staff_id FROM STAFF WHERE role = 'Nurse' AND staff_id <> ?", (staff_id,))]
    return any(duty.on_shift(conn, n, now) or duty.on_shift(conn, n, end) for n in nurses)


def end_shift(conn: sqlite3.Connection, staff_id: str, now: datetime, notes: dict) -> list[str]:
    """"End shift": refused (409, nothing written) when she holds an open case and nobody can take it over (D-169, R11);
    refused (422) while an open case she holds has no complete handover note (current status, what was done, what is
    next; at most 500 characters each). Then she is Off until the end of her shift, and each open case goes by BR-023 to
    a nurse present, else (not Urgent) to a nurse on the roster (reason "Shift end") with her note — or to nobody: the
    first nurse present or on the roster gets it, and an Urgent case goes on to the doctor on duty at once. Returns her
    cases."""
    _nurse(conn, staff_id, now)
    check_in(conn, staff_id, now)
    if (row := presence(conn, staff_id, now)) is not None and row["status"] == "Off":
        raise _error(409, "Not possible now")
    end = duty.shift_end(conn, staff_id, now)
    if end is None:                                               # her shifts never end within a week: nothing to end
        raise _error(409, "Not possible now")
    held = open_case_ids(conn, staff_id)
    for case_id in held:
        settle(conn, case_id, now)
    held = open_case_ids(conn, staff_id)
    if held and not _someone_takes_over(conn, staff_id, now, end):
        raise _error(409, NOBODY_TAKES)
    clean = {}
    for case_id in held:
        note = tuple((part or "").strip() for part in (notes.get(case_id) or ("", "", "")))
        if len(note) != 3 or not all(note):
            raise _error(422, NOTE_MISSING)
        if any(len(part) > NOTE_MAX for part in note):
            raise _error(422, "At most 500 characters")
        clean[case_id] = note
    at = _text(now)
    on = started(conn, staff_id, now)
    try:
        if row is not None:                                       # she was Away: that ends now
            conn.execute("UPDATE STAFF_PRESENCE SET until = ? WHERE presence_id = ?",
                         (_text(max(now, _time(row["since"]) + timedelta(minutes=1))), row["presence_id"]))
        if on is not None:
            conn.execute("UPDATE STAFF_PRESENCE SET until = ? WHERE presence_id = ?",
                         (_text(max(now, _time(on["since"]) + timedelta(minutes=1))), on["presence_id"]))
        conn.execute("INSERT INTO STAFF_PRESENCE (presence_id, staff_id, status, since, until) VALUES (?, ?, 'Off', ?, ?)",
                     (str(uuid.uuid4()), staff_id, at, _text(end)))
        for case_id in held:
            user = conn.execute("SELECT user_id FROM CARE_CASE WHERE case_id = ?", (case_id,)).fetchone()[0]
            urgent = _level(conn, case_id) == URGENT
            nurse, _ = choose(conn, user, now, exclude={staff_id}, case_id=case_id, roster=not urgent)
            record(conn, case_id, nurse, now, SHIFT_END, note=clean[case_id])
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    for case_id in held:                                          # an Urgent case nobody got: the doctor on duty now
        settle(conn, case_id, now)
    return held
