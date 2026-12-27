"""A doctor asks the mother to come in earlier (D-201, proposed).

From a case, the request is one line of the answer ("Hẹn khám: …", D-122), so it is kept in STAFF_RESPONSE. From the
mother's page there is no case to answer, so the request is one row of VISIT_INVITE: a technical table outside the data
model, like ACCESS_LOG and the simulated TCI tables, until the data-model owner takes it in. The app never books for her."""
import sqlite3
import uuid
from datetime import date, datetime, timedelta

from . import tci_booking, tci_feed, ui

STAMP = "%Y-%m-%d %H:%M"
AT_ONCE = "Đến viện ngay"                  # the request without a day: she comes now, nothing to book
TITLE = "Your doctor asks for an earlier visit"
AT_ONCE_HOURS = 24                         # how long that request stays on Home (proposed, the hospital to confirm)
NEAR_DAYS = 2                              # D-190: a booked visit this close is early enough, except for an Urgent case
DAYS = (0, 1, 2, 3, 7)
DDL = """CREATE TABLE IF NOT EXISTS VISIT_INVITE (
    invite_id TEXT PRIMARY KEY, user_id TEXT NOT NULL, doctor_id TEXT NOT NULL,
    visit_line TEXT NOT NULL, message TEXT CHECK (length(message) <= 1000), sent_at TEXT NOT NULL)"""


def install(conn: sqlite3.Connection) -> None:
    conn.execute(DDL)


def picker(now: datetime) -> dict:
    """The days and time frames a doctor can pick; the frames are those of the booking screen (D-189)."""
    return {"last": (now.date() + timedelta(days=30)).isoformat(), "days": [{"n": n, "iso": (now.date() + timedelta(days=n)).isoformat(), "closed": n == 0 and now.time() >= tci_booking.END,
                      "hour": now.hour if n == 0 else 0} for n in DAYS],
            "frames": [{"start": a, "end": b, "label": f"{a}h - {b}h"} for a, b in tci_booking.FRAMES]}


def visit_line(day: str, frame: str, now: datetime) -> str:
    """The words kept for a request, e.g. "27/12/2026 · 9h - 11h". ValueError: not a day and frame she could still book."""
    if day == "now":
        return AT_ONCE
    ends = {str(a): b for a, b in tci_booking.FRAMES}
    try:
        on = date.fromisoformat(day)
        end = datetime(on.year, on.month, on.day, ends[frame])
    except (KeyError, ValueError):
        raise ValueError("Choose a day and a time frame that are still ahead") from None
    if end <= now or (on - now.date()).days > 30:
        raise ValueError("Choose a day and a time frame that are still ahead")
    return f"{on:%d/%m/%Y} · {frame}h - {ends[frame]}h"


def send(conn: sqlite3.Connection, user_id: str, doctor_id: str, line: str, message: str, now: datetime) -> None:
    """The newest request replaces the one before. Her notice opens the visits page, where the card stands."""
    invite_id, at = str(uuid.uuid4()), now.strftime(STAMP)
    with conn:
        conn.execute("INSERT INTO VISIT_INVITE VALUES (?, ?, ?, ?, ?, ?)", (invite_id, user_id, doctor_id, line, message or None, at))
        conn.execute("""INSERT INTO NOTIFICATION (notification_id, user_id, type, title, subtitle, created_at, appointment_ref)
                        VALUES (?, ?, 'Appointment', ?, ?, ?, ?)""",
                     (str(uuid.uuid4()), user_id, TITLE, line, at, invite_id))


def latest(conn: sqlite3.Connection, user_id: str) -> sqlite3.Row | None:
    if conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'VISIT_INVITE'").fetchone() is None:
        return None                                                          # a database read without the app, as tci_feed.appointments
    return conn.execute("""SELECT i.*, s.full_name FROM VISIT_INVITE i JOIN STAFF s ON s.staff_id = i.doctor_id
                           WHERE i.user_id = ? ORDER BY i.sent_at DESC, i.rowid DESC LIMIT 1""", (user_id,)).fetchone()


def next_visit(conn: sqlite3.Connection, user_id: str, now: datetime) -> dict | None:
    """The visit she has booked, for the doctor: when, how many days are left, and whether it is close (D-190)."""
    row = next(iter(tci_feed.appointments(conn, user_id, now)[0]), None)
    if row is None:
        return None
    at = datetime.fromisoformat(row["appointment_at"])
    days = (at.date() - now.date()).days
    return {"when": f"{at:%d/%m/%Y · %H:%M}", "days": days, "near": days <= NEAR_DAYS, "reason": row["reason"],
            "doctor": ui.display_name(row["doctor"]) if row["doctor"] else None}
