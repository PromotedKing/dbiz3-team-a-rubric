"""CLI case handling: responsible doctor (D-68), status machine (BR-002, D-43) and permissions (BR-004).

Every action checks the role and the current status, then writes CARE_CASE + CASE_STATUS_HISTORY
(or STAFF_RESPONSE) in one transaction; a refused action writes nothing (research R2)."""
import sqlite3
from contextlib import contextmanager
import uuid
from datetime import date, datetime

from .. import clock
from ..alr import notifications, thresholds
from ..bot.chat import danger_of
from . import duty
from . import assign as assign_mod      # the module; `assign` below is the head nurse's action (BR-015)

DB_TIME = "%Y-%m-%d %H:%M"
RESPONSE_TARGET_MIN = 30           # ALR SC-001: a first response within 30 minutes
NOT_VIEWED, VIEWED, ESCALATED, RESOLVED = "Not viewed", "Viewed", "Escalated to doctor", "Resolved"


class ActionError(Exception):
    """status: 403 role not allowed, 404 unknown, 409 status does not allow it, 422 invalid input."""

    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status, self.message = status, message


def responsible_doctor(conn: sqlite3.Connection, user_id: str, today: date) -> str | None:
    """Active PATIENT_ASSIGNMENT: valid_from <= today <= valid_to (inclusive, spec-CLI §10 Q26 — was Q15 until the duplicate was split), or no valid_to."""
    row = conn.execute(
        """SELECT doctor_id FROM PATIENT_ASSIGNMENT
           WHERE user_id = ? AND valid_from <= ? AND (valid_to IS NULL OR valid_to >= ?)""",
        (user_id, today.isoformat(), today.isoformat()),
    ).fetchone()
    return row[0] if row else None


def visible_users(conn: sqlite3.Connection, staff_id: str, today: date) -> set[str] | None:
    """BR-010 (D-96, proposed): whose mothers this staff member may see. None = every mother.

    A nurse sees all. A doctor sees the mothers he is the active responsible doctor for; while he is on
    duty he also sees the mothers of a responsible doctor marked Away. A case with no assigned doctor is
    visible to every doctor (BR-011 step 4) — that is a case rule, applied where the cases are read.
    """
    if staff_role(conn, staff_id) == "Nurse":
        return None
    day = today.isoformat()
    rows = conn.execute(
        """SELECT p.user_id FROM PATIENT_ASSIGNMENT p
           JOIN STAFF d ON d.staff_id = p.doctor_id
           WHERE p.valid_from <= ? AND (p.valid_to IS NULL OR p.valid_to >= ?)
             AND (p.doctor_id = ?
                  OR (d.availability = 'Away'
                      AND (SELECT on_duty FROM STAFF WHERE staff_id = ?) = 1
                      AND (SELECT availability FROM STAFF WHERE staff_id = ?) = 'Available'))""",
        (day, day, staff_id, staff_id, staff_id),
    )
    return {r[0] for r in rows}


def staff_role(conn: sqlite3.Connection, staff_id: str) -> str:
    row = conn.execute("SELECT role FROM STAFF WHERE staff_id = ?", (staff_id,)).fetchone()
    if row is None:
        raise ActionError(404, "Unknown staff member")
    return row[0]


def _case(conn, case_id: str) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM CARE_CASE WHERE case_id = ?", (case_id,)).fetchone()
    if row is None:
        raise ActionError(404, "Unknown case")
    return row


def must_escalate(conn: sqlite3.Connection, case_id: str) -> str | None:
    """BR-012 (D-98, proposed): a case a nurse may not close, and why — None when she may.

    "Above threshold" comes from THRESHOLD_RULE, never from a number written here. The chatbot's danger flag is
    read from the Chat Message through CARE_CASE.`chat_message_id` (§10 Q24), as the queue reads it (`danger_of`):
    `is_risk` alone only says that the question was offered to a nurse (review 22/12/2026, D-179).
    """
    case = _case(conn, case_id)
    if case["case_source"] == "Chatbot":
        return "danger" if danger_of(conn.execute("SELECT * FROM CHAT_MESSAGE WHERE message_id = ?", (case["chat_message_id"],)).fetchone()) else None
    from .dashboard import ALARM_SYMPTOMS     # local import: dashboard imports this module
    symptoms = {r[0] for r in conn.execute("SELECT symptom FROM REPORT_SYMPTOM WHERE report_id = ?", (case["metric_report_id"],))}
    if ALARM_SYMPTOMS & symptoms:             # D-123 (proposed, QA BUG-33): a danger sign needs a doctor (WHO PCPNC, CDC Hear Her)
        return "alarm"
    row = conn.execute(
        """SELECT h.metric, h.value, h.glucose_context FROM METRIC_REPORT r
           JOIN HEALTH_METRIC_RECORD h ON h.record_id = r.health_metric_record_id
           WHERE r.report_id = ?""",
        (case["metric_report_id"],),
    ).fetchone()
    if row is None:                 # symptom report: no measured value, so no threshold label (BR-005)
        return None
    label = thresholds.evaluate(conn, row["metric"], row["value"], row["glucose_context"])
    return "above" if label == thresholds.ABOVE else "below" if label == thresholds.BELOW else None   # "below": D-123


def answered(conn: sqlite3.Connection, case_id: str, role: str = "Nurse") -> bool:
    """D-123 (proposed, QA BUG-33): the mother got at least one response in this case. D-184 (proposed): for a doctor, one
    from a doctor — what the nurse wrote before she passed the case on is not the doctor's answer."""
    return conn.execute("SELECT 1 FROM STAFF_RESPONSE WHERE case_id = ? AND (? <> 'Doctor' OR responder_role = 'Doctor')",
                        (case_id, role)).fetchone() is not None


CLOSE_REFUSED = {   # BR-012 reasons (D-98; "alarm" and "below" from D-123, proposed)
    "above": "This case is above threshold: only a doctor can close it",
    "below": "This case is below threshold: only a doctor can close it",
    "alarm": "The mother reported a danger sign: only a doctor can close it",
    "danger": "The chatbot marked this question as a danger sign: only a doctor can close it",
}
NO_REPLY_YET = "Send guidance to the mother before closing the case"


_REPLAY = []


@contextmanager
def replaying():
    """For the demo build only (demo_clinical): it replays past staff events through these handlers at their own times,
    so the roster of today is not applied to them. The clinical web never uses this."""
    _REPLAY.append(True)
    try:
        yield
    finally:
        _REPLAY.pop()


def _on_shift(conn, staff_id: str) -> bool:
    """On today's shift (STAFF_SHIFT, BR-019) and not after "End shift" (BR-025, D-167: Off until her shift ends)."""
    if _REPLAY:
        return True
    at = clock.now()
    if not duty.on_shift(conn, staff_id, at):
        return False
    row = assign_mod.presence(conn, staff_id, at)
    return row is None or row["status"] != "Off"


def staff_info(conn: sqlite3.Connection, staff_id: str) -> dict:
    """The staff member, with `on_duty` as it is now: a doctor's stored flag (D-97), a nurse's STAFF_SHIFT rows
    (BR-019, D-131 proposed), and `shift`, her shift times."""
    row = conn.execute("SELECT * FROM STAFF WHERE staff_id = ?", (staff_id,)).fetchone()
    if row is None:
        raise ActionError(404, "Unknown staff member")
    me = dict(row)
    me["on_duty"] = 1 if (me["role"] == "Nurse" and _on_shift(conn, staff_id)) or (me["role"] == "Doctor" and me["on_duty"]) else 0
    me["shift"] = duty.shift_text(conn, staff_id) if me["role"] == "Nurse" else ""
    # D-167 (proposed, BR-025): "Away" or "Off" while a STAFF_PRESENCE row covers now; None when she is present
    row = assign_mod.presence(conn, staff_id, clock.now()) if me["role"] == "Nurse" else None
    me["presence"] = row["status"] if row else None
    # D-134 (proposed): until when she is on shift, shown in the header and used for the end-of-shift reminder
    me["shift_end"] = duty.shift_end(conn, staff_id, clock.now()) if me["role"] == "Nurse" and me["on_duty"] else None
    # D-169 (proposed, FR-044 as amended): no "Start shift" any more — her first request starts it (`assign.check_in`)
    return me


def holder(conn: sqlite3.Connection, case) -> str | None:
    """BR-014 / BR-023 (D-167, proposed): the nurse the case is assigned to now — the latest CASE_ASSIGNMENT row, kept in
    CARE_CASE.claimed_by by `assign.record`; None when nobody holds it. Due moves (a nurse who left her shift, a case
    nobody acknowledged) are written by `assign.settle` before a page or an action reads the case."""
    return case["claimed_by"]


def owner_name(conn: sqlite3.Connection, case: sqlite3.Row) -> str | None:
    """BR-014 (D-125, proposed): the nurse who holds the case, by name; None while it is free."""
    who = holder(conn, case)
    return None if who is None else conn.execute("SELECT full_name FROM STAFF WHERE staff_id = ?", (who,)).fetchone()[0]


def accountable(conn: sqlite3.Connection, case) -> dict | None:
    """BR-018 (D-131; D-167, D-169 proposed): who answers for the case now — the staff member it is assigned to, a doctor
    included (D-169, R17: the doctor steps are rows of their own); when nobody holds it, the head nurse present, else the
    doctor on duty. None for a resolved case or when nobody is there at all (the mother still has the hotline)."""
    if case["status"] == RESOLVED:
        return None
    if case["status"] == ESCALATED and case["assigned_doctor_id"]:
        row = conn.execute("SELECT staff_id, full_name FROM STAFF WHERE staff_id = ?", (case["assigned_doctor_id"],)).fetchone()
        return {"staff_id": row["staff_id"], "name": row["full_name"], "why": "doctor"}
    at = clock.now()
    who = holder(conn, case)
    doctor = duty.doctor_on_duty(conn)
    if who is not None:
        return {"staff_id": who, "name": owner_name(conn, case), "why": "holder"}
    head = assign_mod.head_nurse_present(conn, at)
    if head is not None:
        return {"staff_id": head["staff_id"], "name": head["full_name"], "why": "head_nurse"}
    return {"staff_id": doctor["staff_id"], "name": doctor["full_name"], "why": "doctor_on_duty"} if doctor else None


def last_holder_left(conn: sqlite3.Connection, case) -> str | None:
    """BR-025 (D-167): the name of the nurse whose shift ended while no nurse was present to take her case over —
    None otherwise (the case then waits for the first nurse present)."""
    if case["claimed_by"] is not None or case["status"] not in assign_mod.OPEN:
        return None
    last = assign_mod.latest(conn, case["case_id"])
    if last is None or last["reason"] != assign_mod.SHIFT_END:
        return None
    return next((r["name"] for r in reversed(assign_mod.rows(conn, case["case_id"])) if r["staff_id"]), None)


def nurse_blocked(conn: sqlite3.Connection, case: sqlite3.Row, me: sqlite3.Row) -> str | None:
    """BR-014 (D-125, proposed): why this nurse may only look at this case — "off_shift" (not on today's shift), "taken"
    (it is assigned to another nurse, D-167, or to a doctor, D-169) — or None when she may act. One nurse answers for
    one case. D-169 (proposed): a nurse on shift is never refused for not having started it — her request starts it."""
    if not me["on_duty"]:
        return "off_shift"
    if holder(conn, case) not in (None, me["staff_id"]) and not _REPLAY and not assign_mod.offered(
            conn, case, me["staff_id"], clock.now()):                         # D-203: an Urgent case offered to all
        return "taken"
    return None


def _by_status(role: str, status: str) -> set[str]:
    """What the status alone allows — permission table of spec-CLI §5.2 (BR-001, BR-004; CLI-02)."""
    if role == "Nurse":
        return {NOT_VIEWED: {"view", "escalate", "guidance", "close"},
                VIEWED: {"escalate", "guidance", "close"},
                ESCALATED: {"guidance"}}.get(status, set())
    return {"guidance", "close"} if status == ESCALATED else set()


def allowed(conn: sqlite3.Connection, case_id: str, staff_id: str) -> set[str]:
    """What this staff member may do with this case now (spec-CLI §5.2; BR-012 narrows the nurse)."""
    me, case = staff_info(conn, staff_id), _case(conn, case_id)
    role = me["role"]
    give = {"give_doctor"} if role == "Nurse" and me["is_head_nurse"] and assign_mod.waiting_for_head(conn, case) else set()
    if role == "Nurse" and nurse_blocked(conn, case, me):                     # BR-014 (D-125): view only
        return give                                                           # FR-046 (D-170): she may still give it on
    can = _by_status(role, case["status"])
    if role == "Nurse" and case["status"] in assign_mod.OPEN:
        mine = holder(conn, case)
        if mine is None:
            can = can | {"take"}                                                # BR-014 (D-167): only a case nobody holds
        elif mine == staff_id:
            if not assign_mod.acknowledged(conn, case):
                can = can | {"acknowledge"}                                     # BR-024 (D-167)
            if _hand_back_to(conn, case, staff_id, clock.now()) is not None:
                can = can | {"hand_back"}                                       # BR-019 (D-167): another nurse present (R6)
        else:
            can = can | {"acknowledge"}                                         # D-203: offered to her (`nurse_blocked`)
    if role == "Doctor" and _takeover_due(conn, case_id, me):
        can = can | {"take_over"}                                               # BR-020 (D-131, D-167, D-169)
    if role == "Doctor" and can_pass(conn, case, staff_id):
        can = can | {"pass_on"}                                                 # FR-045 (D-169, D-184, proposed)
    if role == "Nurse" and "close" in can and must_escalate(conn, case_id):   # BR-012: escalating is the only way on
        can = can - {"close"}
    if "close" in can and not answered(conn, case_id, role):                     # D-123: never closed without a reply to her
        can = can - {"close"}
    return can | give


def _hand_back_to(conn, case, staff_id: str, now: datetime) -> str | None:
    """BR-019 (D-167, R6): the nurse a handed-back case goes to — by BR-023 among the others present; None: nobody."""
    return assign_mod.choose(conn, case["user_id"], now, exclude={staff_id}, case_id=case["case_id"])[0]


def _check(conn, case_id: str, staff_id: str, action: str, nurse_only: bool = False,
           now: datetime | None = None) -> tuple[str, sqlite3.Row]:
    _case(conn, case_id)
    assign_mod.check_in(conn, staff_id, now or clock.now())                    # FR-044 (D-169): her request starts her shift
    assign_mod.settle(conn, case_id, now or clock.now())                       # BR-024 / BR-025: due moves first (D-167)
    me, case = staff_info(conn, staff_id), _case(conn, case_id)
    role = me["role"]
    if nurse_only and role != "Nurse":
        raise ActionError(403, "Only a nurse can do this")
    if role == "Nurse" and (why := nurse_blocked(conn, case, me)):            # BR-014 (D-125, proposed)
        if why == "off_shift":
            raise ActionError(403, "You are not on shift: you can only view cases")
        raise ActionError(409, "This case is assigned to another nurse")
    if action not in allowed(conn, case_id, staff_id):
        if action == "close" and action in _by_status(role, case["status"]):
            if role == "Nurse" and (why := must_escalate(conn, case_id)):
                raise ActionError(403, CLOSE_REFUSED[why])                                     # BR-012, D-98, D-123
            if not answered(conn, case_id, role):
                raise ActionError(409, NO_REPLY_YET)                                           # D-123 (QA BUG-33)
        if role == "Doctor":
            raise ActionError(403, "A doctor acts only on cases escalated to a doctor")
        raise ActionError(409, f"Not possible while the case is {case['status']}")
    return role, case


def _own(conn, case_id: str, staff_id: str, role: str, at: str) -> None:
    """BR-014 / BR-024 (D-167, proposed): a nurse acting on a case accepts it — the nurse it is assigned to acknowledges
    it; on a case nobody holds, or an Urgent one offered to every nurse present (D-203), she takes it ("Taken",
    acknowledged at once)."""
    if role != "Nurse":
        return
    case = _case(conn, case_id)
    who = holder(conn, case)
    if who == staff_id:
        assign_mod.acknowledge(conn, case_id, staff_id, at)
    elif who is None or _REPLAY or assign_mod.offered(conn, case, staff_id, clock.now()):            # the demo replays who handled it (`replaying`), whoever got it then
        assign_mod.record(conn, case_id, staff_id, at, assign_mod.TAKEN, acknowledged=at)


def take(conn: sqlite3.Connection, case_id: str, staff_id: str, now: datetime) -> None:
    """"Take case" (BR-014, amended by D-167): only a case nobody holds — not viewed yet (it is marked viewed) or
    viewed. On her own case it acknowledges it; on another nurse's case it is refused (409)."""
    _case(conn, case_id)
    assign_mod.check_in(conn, staff_id, now)
    assign_mod.settle(conn, case_id, now)
    case = _case(conn, case_id)
    if holder(conn, case) == staff_id:
        return acknowledge(conn, case_id, staff_id, now)
    if case["status"] == NOT_VIEWED and holder(conn, case) is None:
        return mark_viewed(conn, case_id, staff_id, now)
    role, _ = _check(conn, case_id, staff_id, "take", nurse_only=True, now=now)
    _run(conn, lambda: _own(conn, case_id, staff_id, role, now.strftime(DB_TIME)))


def acknowledge(conn: sqlite3.Connection, case_id: str, staff_id: str, now: datetime) -> None:
    """"Acknowledge" (FR-039, BR-024; D-167 proposed): the nurse the case is assigned to accepts it; a case not viewed
    yet is marked viewed (history row and the mother's notification, as "Take case" did)."""
    _case(conn, case_id)
    assign_mod.check_in(conn, staff_id, now)
    assign_mod.settle(conn, case_id, now)
    me, case = staff_info(conn, staff_id), _case(conn, case_id)
    if me["role"] != "Nurse":
        raise ActionError(403, "Only a nurse can do this")
    if case["status"] not in assign_mod.OPEN:
        raise ActionError(409, f"Not possible while the case is {case['status']}")
    if holder(conn, case) != staff_id and not assign_mod.offered(conn, case, staff_id, now):     # D-203: the first to accept holds it
        # D-203: 409 when another nurse was quicker — the page then shows the case as it is now, not an error
        raise ActionError(409 if assign_mod.acknowledged(conn, case) else 403, "This case is assigned to another nurse")
    if not me["on_duty"]:
        raise ActionError(403, "You are not on shift: you can only view cases")
    if case["status"] == NOT_VIEWED:
        return mark_viewed(conn, case_id, staff_id, now)
    _run(conn, lambda: _own(conn, case_id, staff_id, "Nurse", now.strftime(DB_TIME)))


def hand_back(conn: sqlite3.Connection, case_id: str, staff_id: str, now: datetime) -> None:
    """BR-019 (D-131; D-167 proposed): the nurse who holds the case gives it back; it goes at once to another nurse
    present by BR-023 ("Handed back"). With no other nurse present it is refused and she keeps it (R6). The status
    does not change."""
    _case(conn, case_id)
    assign_mod.check_in(conn, staff_id, now)
    assign_mod.settle(conn, case_id, now)
    me, case = staff_info(conn, staff_id), _case(conn, case_id)
    if me["role"] != "Nurse":
        raise ActionError(403, "Only a nurse can do this")
    if case["status"] in assign_mod.OPEN and holder(conn, case) == staff_id and me["on_duty"] and _hand_back_to(conn, case, staff_id, now) is None:
        raise ActionError(409, "No other nurse is present to take this case")
    _check(conn, case_id, staff_id, "hand_back", nurse_only=True, now=now)
    to = _hand_back_to(conn, case, staff_id, now)
    _run(conn, lambda: assign_mod.record(conn, case_id, to, now, assign_mod.HANDED_BACK))


def _named(conn, case, staff_id: str) -> bool:
    """FR-045 (D-169, proposed, research R6): the open case is given to this doctor by name — the latest row is "Doctor on
    duty" or "Responsible doctor" with him."""
    if case["status"] not in assign_mod.OPEN:
        return False
    last = assign_mod.latest(conn, case["case_id"])
    return last is not None and last["reason"] in (assign_mod.DOCTOR_ON_DUTY, assign_mod.RESPONSIBLE_DOCTOR) and \
        last["staff_id"] == staff_id


def can_pass(conn: sqlite3.Connection, case, staff_id: str) -> bool:
    """FR-045 (D-184, proposed): only an Urgent case given to this doctor by name and not accepted yet."""
    from .queue import URGENT, level           # local import: queue imports this module
    return _named(conn, case, staff_id) and level(conn, case["case_id"]) == URGENT


def given_to(conn: sqlite3.Connection, case, staff_id: str) -> bool:
    """BR-020 as amended by D-169 (proposed, research R5): the open case is given to this doctor — by name, or to every
    doctor ("All doctors") while he is Available."""
    if _named(conn, case, staff_id):
        return True
    last = assign_mod.latest(conn, case["case_id"]) if case["status"] in assign_mod.OPEN else None
    if last is None or last["reason"] != assign_mod.ALL_DOCTORS:
        return False
    row = conn.execute("SELECT role, availability FROM STAFF WHERE staff_id = ?", (staff_id,)).fetchone()
    return row is not None and row["role"] == "Doctor" and row["availability"] == "Available"


def _takeover_due(conn, case_id: str, me, now: datetime | None = None) -> bool:
    """BR-020: the doctor may take over this case — it is given to him (D-169, R5), or he is the doctor on duty and it is
    an Urgent case nobody acknowledged in time or while no nurse is present (D-131, D-167; kept by R5)."""
    if me["role"] != "Doctor":
        return False
    if given_to(conn, _case(conn, case_id), me["staff_id"]):
        return True
    if not me["on_duty"]:
        return False
    from .queue import takeover_due, find      # local import: queue imports this module
    row = find(conn, case_id)
    return row is not None and takeover_due(conn, row, now or clock.now())


def take_over(conn: sqlite3.Connection, case_id: str, staff_id: str, now: datetime) -> None:
    """BR-020 (D-131; D-169 proposed): the doctor a case is given to (by name, or every Available doctor at "All
    doctors"), or the doctor on duty for an Urgent case nobody took in time, takes it over: it is escalated to him, with
    the skipped "Viewed" step recorded under his name (D-43)."""
    _case(conn, case_id)
    assign_mod.settle(conn, case_id, now)
    me, case = staff_info(conn, staff_id), _case(conn, case_id)
    if me["role"] != "Doctor":
        raise ActionError(403, "Only the doctor on duty can take over a case")
    if case["status"] not in (NOT_VIEWED, VIEWED):
        raise ActionError(409, f"Not possible while the case is {case['status']}")
    if not _takeover_due(conn, case_id, me, now):
        raise ActionError(403, "Only the doctor on duty can take over an urgent case nobody has acknowledged in time")
    at = now.strftime(DB_TIME)

    def write():
        if case["status"] == NOT_VIEWED:
            _history(conn, case_id, VIEWED, staff_id, "Doctor", at)
        conn.execute("UPDATE CARE_CASE SET status = ?, assigned_doctor_id = ? WHERE case_id = ?", (ESCALATED, staff_id, case_id))
        _history(conn, case_id, ESCALATED, staff_id, "Doctor", at)
        notifications.notify(conn, case_id, ESCALATED, now)
    _run(conn, write)


def pass_on(conn: sqlite3.Connection, case_id: str, staff_id: str, now: datetime) -> None:
    """FR-045 (D-169, proposed, research R6): "Pass to another doctor" — the doctor a case is given to by name, before he
    takes it over, moves it at once to the next doctor step (the responsible doctor, else every doctor) with his name as
    `assigned_by`. 403 when it is not given to him; 409 when it is no longer Not viewed / Viewed."""
    _case(conn, case_id)
    assign_mod.settle(conn, case_id, now)
    case = _case(conn, case_id)
    if case["status"] not in assign_mod.OPEN:
        raise ActionError(409, f"Not possible while the case is {case['status']}")
    if not _named(conn, case, staff_id):
        raise ActionError(403, "This case is not given to you")
    if not can_pass(conn, case, staff_id):
        raise ActionError(403, "Only an urgent case can be passed to another doctor")
    last = assign_mod.latest(conn, case_id)
    to, why = assign_mod._doctor_next(conn, case, staff_id, last["reason"], now)
    _run(conn, lambda: assign_mod.record(conn, case_id, to, now, why, by=staff_id))


def give_doctor(conn: sqlite3.Connection, case_id: str, staff_id: str, now: datetime) -> str | None:
    """FR-046 (D-170, proposed): the head nurse gives to another doctor an escalated case that went to her because its
    doctor did not answer in time (BR-028) — the doctor on duty, else the backup doctor on duty, else the responsible
    doctor, else every doctor (research R4) — with her name as `assigned_by`. Returns the doctor, or None for every
    doctor. 403 when she is not a head nurse; 409 when the case is no longer escalated or no longer waiting for her."""
    _case(conn, case_id)
    assign_mod.check_in(conn, staff_id, now)
    assign_mod.settle(conn, case_id, now)
    me, case = staff_info(conn, staff_id), _case(conn, case_id)
    if me["role"] != "Nurse" or not me["is_head_nurse"]:
        raise ActionError(403, "Only the head nurse can give a case to another doctor")
    if case["status"] != ESCALATED or not assign_mod.waiting_for_head(conn, case):
        raise ActionError(409, "This case is not waiting for the head nurse")
    to, why = assign_mod.other_doctor(conn, case, case["assigned_doctor_id"], now)
    _run(conn, lambda: assign_mod.record(conn, case_id, to, now, why, by=staff_id))
    return to


def assign(conn: sqlite3.Connection, case_id: str, staff_id: str, now: datetime, nurse_id: str) -> None:
    """BR-015 (D-125; D-167 proposed): the head nurse gives an open case to a nurse present (herself included), or moves
    it from one nurse to another ("Head nurse" row with her name). D-169 (proposed, R3, R15): the move starts the clock
    again — the nurse must acknowledge it and handle it in time, else it comes back to the head nurse. The status does
    not change; the new nurse accepts with "Acknowledge"."""
    _case(conn, case_id)
    assign_mod.check_in(conn, staff_id, now)
    assign_mod.settle(conn, case_id, now)
    me, case = staff_info(conn, staff_id), _case(conn, case_id)
    if me["role"] != "Nurse" or not me["is_head_nurse"]:
        raise ActionError(403, "Only the head nurse can assign a case")
    if case["status"] == RESOLVED:
        raise ActionError(409, "Not possible while the case is Resolved")
    target = conn.execute("SELECT role FROM STAFF WHERE staff_id = ?", (nurse_id,)).fetchone()
    if target is None or target["role"] != "Nurse" or not assign_mod.present(conn, nurse_id, now):
        raise ActionError(422, "Choose a nurse who is present")
    if holder(conn, case) == nurse_id:
        return
    _run(conn, lambda: assign_mod.record(conn, case_id, nurse_id, now, assign_mod.HEAD_NURSE, by=staff_id))


def nurses_on_shift(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return duty.nurses_on_shift(conn, clock.now())


def _history(conn, case_id: str, status: str, staff_id: str, role: str, at: str) -> None:
    conn.execute("INSERT INTO CASE_STATUS_HISTORY (case_id, status, changed_at, changed_by, role) VALUES (?, ?, ?, ?, ?)",
                 (case_id, status, at, staff_id, role))


def _run(conn, write):
    try:
        result = write()
        conn.commit()
        return result
    except Exception:
        conn.rollback()
        raise


def mark_viewed(conn: sqlite3.Connection, case_id: str, staff_id: str, now: datetime) -> None:
    role, _ = _check(conn, case_id, staff_id, "view", nurse_only=True, now=now)
    at = now.strftime(DB_TIME)

    def write():
        conn.execute("UPDATE CARE_CASE SET status = ? WHERE case_id = ?", (VIEWED, case_id))
        _own(conn, case_id, staff_id, role, at)             # "Acknowledge" / "Take case" (BR-014, BR-024)
        _history(conn, case_id, VIEWED, staff_id, role, at)
        notifications.notify(conn, case_id, VIEWED, now)   # ALR FR-018
    _run(conn, write)


def on_duty_doctor(conn: sqlite3.Connection) -> str | None:
    """A doctor who is on duty and present (BR-011 step 2). Seed data in the MVP (§10 Q22)."""
    row = conn.execute(
        "SELECT staff_id FROM STAFF WHERE role = 'Doctor' AND on_duty = 1 AND availability = 'Available' ORDER BY full_name"
    ).fetchone()
    return row[0] if row else None


def route_to(conn: sqlite3.Connection, user_id: str, today: date) -> dict:
    """BR-011 (D-97, proposed): who receives an escalated case, and what the nurse is told.

    `outcome` is one of "responsible", "on_duty", "unknown", "none"; `doctor` is the receiving doctor,
    None in the fail-safe case (step 4), where the case is visible to every doctor instead (BR-010).
    The nurse never chooses — she only sees the result before she confirms (FR-026).
    """
    responsible = responsible_doctor(conn, user_id, today)
    out = {"doctor": None, "outcome": "none", "responsible": responsible,
           "responsible_name": None, "availability": None}
    if responsible is None:                                   # no active Patient Assignment: the doctor on duty
        cover = on_duty_doctor(conn)                          # (D-122 proposed, QA BUG-34), else step 4
        return out | {"doctor": cover, "outcome": "on_duty_unassigned"} if cover else out
    row = conn.execute("SELECT full_name, availability FROM STAFF WHERE staff_id = ?", (responsible,)).fetchone()
    out["responsible_name"], out["availability"] = row["full_name"], row["availability"]
    if row["availability"] == "Available":                    # step 1
        return out | {"doctor": responsible, "outcome": "responsible"}
    if row["availability"] is None:                           # step 3: availability cannot be determined
        return out | {"doctor": responsible, "outcome": "unknown"}
    cover = on_duty_doctor(conn)                              # step 2: he is Away
    if cover is not None:
        return out | {"doctor": cover, "outcome": "on_duty"}
    return out                                                # step 4: Away and nobody on duty


def escalated_at(conn: sqlite3.Connection, case_id: str) -> str | None:
    row = conn.execute("SELECT MAX(changed_at) FROM CASE_STATUS_HISTORY WHERE case_id = ? AND status = ?",
                       (case_id, ESCALATED)).fetchone()
    return row[0]


def unanswered(answered_at: str | None, since: str, now: datetime) -> bool:
    """`overdue` for a list that already read each case's latest answer."""
    late = (now - datetime.strptime(since[:16], DB_TIME)).total_seconds() >= RESPONSE_TARGET_MIN * 60
    return late and (answered_at is None or answered_at < since[:16])


def overdue(conn: sqlite3.Connection, case_id: str, since: str | None, now: datetime, role: str | None = None) -> bool:
    """No response (by a doctor, if `role` says so) within RESPONSE_TARGET_MIN of `since` (ALR SC-001)."""
    if since is None:
        return False
    started = datetime.strptime(since[:16], DB_TIME)
    if (now - started).total_seconds() < RESPONSE_TARGET_MIN * 60:
        return False
    return conn.execute("SELECT 1 FROM STAFF_RESPONSE WHERE case_id = ? AND sent_at >= ? AND (? IS NULL OR responder_role = ?)",
                        (case_id, since[:16], role, role)).fetchone() is None


def receivers(conn: sqlite3.Connection, case_id: str, now: datetime) -> set[str] | None:
    """Which doctors an escalated case is waiting for (D-122 proposed, QA BUG-34). None = every doctor (BR-011 step 4).

    The doctor it was sent to — or the doctor on duty instead, if he has since been marked Away or it was sent to
    nobody. If no doctor has answered within RESPONSE_TARGET_MIN of the escalation, the doctor on duty receives it
    too. The case keeps its assigned doctor (US-4 scenario 5); only who is told and who may act widens."""
    case = _case(conn, case_id)
    if case["status"] != ESCALATED:
        return set()
    cover = on_duty_doctor(conn)
    doctor = case["assigned_doctor_id"]
    last = assign_mod.latest(conn, case_id)
    if doctor is None and last is not None and last["reason"] == assign_mod.ALL_DOCTORS:
        return None                       # BR-028 (D-170, R5): given on to every doctor
    away = doctor is not None and conn.execute("SELECT availability FROM STAFF WHERE staff_id = ?",
                                               (doctor,)).fetchone()[0] == "Away"
    if doctor is None or away:
        return {cover} if cover else None
    late = overdue(conn, case_id, escalated_at(conn, case_id), now, role="Doctor")
    return {doctor, cover} - {None} if late else {doctor}


def escalate(conn: sqlite3.Connection, case_id: str, staff_id: str, now: datetime) -> str | None:
    """Returns the receiving doctor, or None in the fail-safe case of BR-011 (visible to every doctor)."""
    role, case = _check(conn, case_id, staff_id, "escalate", nurse_only=True, now=now)
    doctor = route_to(conn, case["user_id"], now.date())["doctor"]
    at = now.strftime(DB_TIME)

    def write():
        if case["status"] == NOT_VIEWED:      # D-43: record the skipped step, same person and time
            _history(conn, case_id, VIEWED, staff_id, role, at)
        _own(conn, case_id, staff_id, role, at)
        conn.execute("UPDATE CARE_CASE SET status = ?, assigned_doctor_id = ? WHERE case_id = ?", (ESCALATED, doctor, case_id))
        _history(conn, case_id, ESCALATED, staff_id, role, at)
        notifications.notify(conn, case_id, ESCALATED, now)   # one notification per action (§10 Q23)
        return doctor
    return _run(conn, write)


def close_case(conn: sqlite3.Connection, case_id: str, staff_id: str, now: datetime) -> None:
    role, case = _check(conn, case_id, staff_id, "close", now=now)
    at = now.strftime(DB_TIME)

    def write():
        if case["status"] == NOT_VIEWED:
            _history(conn, case_id, VIEWED, staff_id, role, at)
        _own(conn, case_id, staff_id, role, at)
        conn.execute("UPDATE CARE_CASE SET status = ?, closed_at = ?, closed_by = ? WHERE case_id = ?",
                     (RESOLVED, at, staff_id, case_id))
        _history(conn, case_id, RESOLVED, staff_id, role, at)
        notifications.notify(conn, case_id, RESOLVED, now)
    _run(conn, write)


def send_guidance(conn: sqlite3.Connection, case_id: str, staff_id: str, now: datetime,
                  template_id: str | None = None, custom_text: str | None = None) -> str:
    role, _ = _check(conn, case_id, staff_id, "guidance", now=now)
    template_id = template_id or None
    custom_text = (custom_text or "").strip() or None
    if not template_id and not custom_text:
        raise ActionError(422, "Choose a guidance template or write the text")
    if custom_text and len(custom_text) > 1000:
        raise ActionError(422, "At most 1000 characters (D-46)")
    if template_id:
        row = conn.execute("SELECT content FROM GUIDANCE_TEMPLATE WHERE template_id = ?", (template_id,)).fetchone()
        if row is None:
            raise ActionError(422, "Unknown guidance template")
        custom_text = custom_text or row["content"]   # D-197: the box holds the whole message; the sent words are kept
    response_id = str(uuid.uuid4())

    def write():   # BR-008: the status does not change
        _own(conn, case_id, staff_id, role, now.strftime(DB_TIME))
        conn.execute("""INSERT INTO STAFF_RESPONSE (response_id, case_id, responder_id, responder_role, template_id, custom_text, sent_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)""",
                     (response_id, case_id, staff_id, role, template_id, custom_text, now.strftime(DB_TIME)))
        notifications.notify(conn, case_id, "response", now, staff_id=staff_id)
        return response_id
    return _run(conn, write)
