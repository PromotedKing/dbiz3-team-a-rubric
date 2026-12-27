"""Who opened or changed a mother's case on the clinical web (D-174, proposed; audit of 22/12/2026).

CASE_STATUS_HISTORY records what was done to a case, not who looked at it. ACCESS_LOG adds one row for each clinical-web
page that shows mothers' names and for each action on a case: when, which staff member, what, and the ids of the case and
the mother — never a name, a value or a text. Like the simulated TCI tables it is a technical table outside the data
model; whether an audit log becomes a shared entity is still open (spec-CLI §10 DM-06). Rows can only be added.
Limit: with one shared team password (D-82) the staff member is the one picked at sign-in, not a proven identity."""
import sqlite3
from datetime import datetime, timedelta

TABLE = "ACCESS_LOG"
LIST, CASE, MOTHER = "list", "case", "mother"
REPEAT_MIN = 10          # the pages refresh themselves every minute: the same view again within this time is not repeated
STAMP = "%Y-%m-%d %H:%M"
PAGES = {"staff_board.html", "staff_calls.html", "staff_call.html", "staff_assign.html", "staff_end_shift.html", "staff_mothers.html",
         "nurse_work.html", "nurse_cases.html", "head_overview.html", "head_cases.html", "head_notices.html",
         "doctor_work.html", "doctor_cases.html", "doctor_notices.html"}
DDL = f"""
CREATE TABLE IF NOT EXISTS {TABLE} (
    at TEXT NOT NULL, staff_id TEXT NOT NULL, action TEXT NOT NULL, case_id TEXT, user_id TEXT);
CREATE INDEX IF NOT EXISTS ix_access_log ON {TABLE} (staff_id, action, at);
CREATE TRIGGER IF NOT EXISTS access_log_no_update BEFORE UPDATE ON {TABLE}
    BEGIN SELECT RAISE(ABORT, 'the access log is append-only'); END;
CREATE TRIGGER IF NOT EXISTS access_log_no_delete BEFORE DELETE ON {TABLE}
    BEGIN SELECT RAISE(ABORT, 'the access log is append-only'); END;
"""


def install(conn: sqlite3.Connection) -> None:
    conn.executescript(DDL)


def _add(conn, staff_id: str, action: str, case, now: datetime) -> None:
    conn.execute(f"INSERT INTO {TABLE} (at, staff_id, action, case_id, user_id) VALUES (?, ?, ?, ?, ?)",
                 (now.strftime(STAMP), staff_id, action, case["case_id"] if case else None, case["user_id"] if case else None))
    conn.commit()


def rows(conn: sqlite3.Connection) -> int:
    """How many rows the log holds (rows are only added, so the last rowid)."""
    return conn.execute(f"SELECT MAX(rowid) FROM {TABLE}").fetchone()[0] or 0


def viewed(conn: sqlite3.Connection, staff_id: str, now: datetime, case=None) -> None:
    """A page that shows mothers' names (LIST), the page of one case (CASE), or of one mother without a case (MOTHER, D-175:
    `case` is then {"case_id": None, "user_id": ...})."""
    action = LIST if case is None else CASE if case["case_id"] else MOTHER
    since = (now - timedelta(minutes=REPEAT_MIN)).strftime(STAMP)
    if conn.execute(f"SELECT 1 FROM {TABLE} WHERE staff_id = ? AND action = ? AND at > ? AND case_id IS ? AND user_id IS ?",
                    (staff_id, action, since, case["case_id"] if case else None, case["user_id"] if case else None)).fetchone() is None:
        _add(conn, staff_id, action, case, now)


def acted(conn: sqlite3.Connection, staff_id: str, action: str, case_id: str, now: datetime) -> None:
    """An action on a case that was carried out."""
    _add(conn, staff_id, action, conn.execute("SELECT case_id, user_id FROM CARE_CASE WHERE case_id = ?", (case_id,)).fetchone(), now)


def reviewed(conn: sqlite3.Connection, staff_id: str, user_id: str, now: datetime, action: str = "instruction") -> None:
    """D-175: a doctor reviewed a mother's instructions, or invited her (D-201), with or without a case.
    D-219: a nurse saved the note of a call."""
    _add(conn, staff_id, action, {"case_id": None, "user_id": user_id}, now)
