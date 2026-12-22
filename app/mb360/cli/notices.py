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
from . import dashboard, queue

NOT_VIEWED, ESCALATED = "Not viewed", "Escalated to doctor"


def count(conn: sqlite3.Connection, staff_id: str, role: str) -> int:
    """The number on the bell (S-061 #4): cases waiting for a first look, or escalated to this doctor; for the doctor
    on duty, also the cases he may take over (BR-020, D-167 proposed) — the same lines as `lines()`. D-171 (proposed):
    for a nurse who is not the head nurse, the open cases assigned to her (her Case list holds only hers)."""
    if role == "Nurse":
        head = conn.execute("SELECT is_head_nurse FROM STAFF WHERE staff_id = ?", (staff_id,)).fetchone()
        if head is not None and not head[0]:
            return conn.execute("SELECT COUNT(*) FROM CARE_CASE WHERE claimed_by = ? AND status IN (?, 'Viewed')",
                                (staff_id, NOT_VIEWED)).fetchone()[0]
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


def given(conn: sqlite3.Connection, staff_id: str) -> list[dict]:
    """FR-047 (D-171, proposed; changes D-105): a nurse's Notifications — the open cases given to her, newest first, one
    line per case: who gave it (the head nurse, or the system when `by` is empty), why (the CASE_ASSIGNMENT reason), when,
    `new` while it is still hers and not acknowledged, `moved` once it went on to someone else. Read only."""
    rows = conn.execute(
        """SELECT a.case_id, a.reason, a.assigned_at, a.acknowledged_at, b.full_name AS by_name, c.claimed_by,
                  (SELECT x.assignment_id FROM CASE_ASSIGNMENT x WHERE x.case_id = a.case_id
                   ORDER BY x.assigned_at DESC, x.rowid DESC LIMIT 1) AS last_id, a.assignment_id
           FROM CASE_ASSIGNMENT a JOIN CARE_CASE c ON c.case_id = a.case_id LEFT JOIN STAFF b ON b.staff_id = a.assigned_by
           WHERE a.staff_id = ? AND c.status IN (?, 'Viewed') ORDER BY a.assigned_at DESC, a.rowid DESC""",
        (staff_id, NOT_VIEWED)).fetchall()
    out, seen = [], set()
    cards = {c["case_id"]: c for c in dashboard.cases(conn, clock.now())} if rows else {}
    for r in rows:
        if r["case_id"] in seen:
            continue
        seen.add(r["case_id"])
        case = cards.get(r["case_id"])
        if case is None:
            continue
        mine = r["claimed_by"] == staff_id and r["last_id"] == r["assignment_id"]
        out.append(dict(case, reason=r["reason"], at=r["assigned_at"], by=r["by_name"],
                        new=mine and r["acknowledged_at"] is None, moved=r["claimed_by"] != staff_id))
    return out


def new_given(conn: sqlite3.Connection, staff_id: str) -> int:
    """The number beside a nurse's Notifications: the open cases given to her that she has not acknowledged yet (the
    "New" lines of `given`)."""
    return conn.execute(
        """SELECT COUNT(*) FROM CARE_CASE c JOIN CASE_ASSIGNMENT a ON a.assignment_id = (
               SELECT x.assignment_id FROM CASE_ASSIGNMENT x WHERE x.case_id = c.case_id ORDER BY x.assigned_at DESC, x.rowid DESC LIMIT 1)
           WHERE c.claimed_by = ? AND a.staff_id = ? AND a.acknowledged_at IS NULL AND c.status IN (?, 'Viewed')""",
        (staff_id, staff_id, NOT_VIEWED)).fetchone()[0]
