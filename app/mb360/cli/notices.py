"""S-059 "Notifications" inside the clinical web (CLI FR-005, FR-019, FR-020; ALR FR-009; D-109).

Nothing is stored (DM-32): NOTIFICATION holds the mother's notifications only and has no `staff_id`, so
there is no read / unread state, and no push or SMS (ALR-03). Every line is read from CARE_CASE and
CASE_STATUS_HISTORY as they stand, exactly like the doctor's badge.

Nurse: the cases waiting for a first look ("Not viewed" — the badge of S-061 #4, D-109), the ones that are
above threshold (THRESHOLD_RULE, never a number written here) or carry an alarm symptom (PRD M3 list,
D-73) on top. Doctor: the cases a nurse escalated to him (ALR FR-009; responsible doctor = active
PATIENT_ASSIGNMENT, D-68), the one escalated longest ago and still without his answer on top. The doctor on
duty also gets the cases he may take over (BR-020 as amended by D-167, proposed: "shows in his banner and his
Notifications list") — the same cases as his take-over tab, first, since nobody acts on them.
"""
import sqlite3
from datetime import datetime

from ..alr import thresholds
from .. import clock, ui
from . import assign, dashboard, queue

NOT_VIEWED, ESCALATED = "Not viewed", "Escalated to doctor"


def count(conn: sqlite3.Connection, staff_id: str, role: str) -> int:
    """The number on the bell (S-061 #4): cases waiting for a first look, or escalated to this doctor; for the doctor
    on duty, also the cases he may take over (BR-020, D-167 proposed) — the same lines as `lines()`. D-171 (proposed):
    for a nurse who is not the head nurse, the open cases assigned to her (her Case list holds only hers)."""
    if role == "Nurse":
        head = conn.execute("SELECT is_head_nurse FROM STAFF WHERE staff_id = ?", (staff_id,)).fetchone()
        if head is not None and not head[0]:
            return conn.execute("SELECT COUNT(*) FROM CARE_CASE WHERE claimed_by = ? AND status IN (?, 'Viewed')",
                                (staff_id, NOT_VIEWED)).fetchone()[0] + len(assign.offered_to(conn, staff_id, clock.now()))
        return conn.execute("SELECT COUNT(*) FROM CARE_CASE WHERE status = ?", (NOT_VIEWED,)).fetchone()[0]
    return queue.doctor_badge(conn, staff_id) + len(takeover(conn, staff_id, clock.now()))


def takeover(conn: sqlite3.Connection, staff_id: str, now: datetime) -> list[str]:
    """BR-020 (D-131; D-167, D-169 proposed): the cases this doctor may take over, as his take-over tab lists them (same
    visibility, same rule) — those given to him (D-169, R5) and, for the doctor on duty, the late Urgent ones."""
    me = conn.execute("SELECT staff_id, role, on_duty, availability FROM STAFF WHERE staff_id = ?", (staff_id,)).fetchone()
    if not me or me["role"] != "Doctor":
        return []
    return [r["case_id"] for r in queue.list_cases(conn, None, viewer=staff_id) if queue.can_take_over(conn, r, me, now)]


def escalation(conn: sqlite3.Connection, case_id: str) -> dict | None:
    """Who moved the case to the doctor and when (CASE_STATUS_HISTORY, one row per status)."""
    row = conn.execute(
        """SELECT h.changed_at, h.role, s.full_name FROM CASE_STATUS_HISTORY h
           LEFT JOIN STAFF s ON s.staff_id = h.changed_by
           WHERE h.case_id = ? AND h.status = ?""",
        (case_id, ESCALATED),
    ).fetchone()
    return {"at": row["changed_at"], "role": row["role"], "by": ui.display_name(row["full_name"])} if row else None


def lines(conn: sqlite3.Connection, staff_id: str, role: str, now: datetime) -> list[dict]:
    """The notification list of this staff member, the case to act on first at the top."""
    if role == "Nurse":
        rows = [c for c in dashboard.cases(conn, now) if c["status"] == NOT_VIEWED]
        for c in rows:
            c["urgent"] = c["label"] == thresholds.ABOVE or c["alarm"]
            c["escalation"], c["takeover"] = None, False
        rows.sort(key=lambda c: (not c["urgent"], c["created_at"]))
        return rows
    # his own escalated cases, plus the fail-safe ones with no single assignee (BR-011 step 4, BR-010)
    rows = [c for c in dashboard.cases(conn, now, viewer=staff_id)
            if c["status"] == ESCALATED and c["assigned_doctor_id"] in (staff_id, None)]
    due = set(takeover(conn, staff_id, now))
    if due:          # seen as on his take-over tab (BR-020), not only his own mothers
        rows += [c for c in dashboard.cases(conn, now) if c["case_id"] in due]
    for c in rows:
        c["urgent"] = c["label"] == thresholds.ABOVE or c["alarm"]
        c["takeover"] = c["case_id"] in due
        c["escalation"] = None if c["takeover"] else escalation(conn, c["case_id"])
    rows.sort(key=lambda c: (not c["takeover"], c["doctor_answered"], (c["escalation"] or {}).get("at") or c["created_at"]))
    return rows


def new_given(conn: sqlite3.Connection, staff_id: str) -> int:
    """The number beside a nurse's Notifications: the open cases given to her that she has not acknowledged yet (the
    lines marked new in `nurse_view.events`, D-182), and the Urgent ones offered to every nurse present (D-203)."""
    return conn.execute(
        """SELECT COUNT(*) FROM CARE_CASE c JOIN CASE_ASSIGNMENT a ON a.assignment_id = (
               SELECT x.assignment_id FROM CASE_ASSIGNMENT x WHERE x.case_id = c.case_id ORDER BY x.assigned_at DESC, x.rowid DESC LIMIT 1)
           WHERE c.claimed_by = ? AND a.staff_id = ? AND a.acknowledged_at IS NULL AND c.status IN (?, 'Viewed')""",
        (staff_id, staff_id, NOT_VIEWED)).fetchone()[0] + len(assign.offered_to(conn, staff_id, clock.now()))
