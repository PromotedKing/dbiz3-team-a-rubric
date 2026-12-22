"""CLI FR-025, FR-048, BR-001, BR-006, BR-030 (D-175): the "Doctor's instructions" of a mother (Watch-Flag).

One active instruction per (mother, metric) — DM-21. After each visit a doctor continues, edits or stops each active one, or
adds one. Continue, Edit and Add write a new row for her latest visit and switch the earlier row off, so an earlier report
keeps the guidance she saw (DM-15); Stop only switches it off. Nothing ends by itself (ALR BR-001)."""
import sqlite3
import uuid
from datetime import date, datetime

from .. import visit_plan
from ..alr import notifications, thresholds
from ..alr.reports import gestational_week
from .actions import ActionError, responsible_doctor, staff_role, visible_users

GROUP2 = ("Blood pressure", "Blood glucose", "Urine protein")
CONTINUE, EDIT, STOP, ADD = "Continue", "Edit", "Stop", "Add"
CHOICES = (CONTINUE, EDIT, STOP)
DOCTOR_ONLY = "Only a doctor can add or edit Doctor's instructions"
CONFIRM = "The newest value is outside the threshold: confirm that you want to stop this metric."
CHANGED = "These instructions were changed on another screen. Nothing was saved: check them and choose again."


def latest_visit(conn: sqlite3.Connection, user_id: str, today: date) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM VISIT WHERE user_id = ? AND visit_date <= ? ORDER BY visit_date DESC, rowid DESC LIMIT 1",
                        (user_id, today.isoformat())).fetchone()


def _newest(conn: sqlite3.Connection, user_id: str, metric: str) -> dict | None:
    r = conn.execute("""SELECT * FROM HEALTH_METRIC_RECORD WHERE user_id = ? AND metric = ?
                        ORDER BY measured_at DESC, created_at DESC LIMIT 1""", (user_id, metric)).fetchone()
    return dict(r, label=thresholds.evaluate(conn, metric, r["value"], r["glucose_context"])) if r else None


def _outside(newest: dict | None) -> bool:
    return newest is not None and newest["label"] in ("Above threshold", "Below threshold")


def _missed_week(flags: list, edd: str | None, today: date) -> int | None:
    """BR-030: the routine check-up (APT BR-005) that passed since an instruction was assigned. Continue starts it again."""
    if not (flags and edd):
        return None
    due = date.fromisoformat(edd)
    since = min(max(f["flagged_at"], f["visit_date"] or "") for f in flags)
    return visit_plan.missed_contact(gestational_week(due, date.fromisoformat(since)), gestational_week(due, today))


def review(conn: sqlite3.Connection, user_id: str, today: date) -> dict:
    """BR-030: her latest visit, each active instruction with her newest value, and whether a doctor has to review them."""
    visit = latest_visit(conn, user_id, today)
    flags = conn.execute("""SELECT w.*, s.full_name AS doctor_name, v.visit_date FROM WATCH_FLAG w JOIN STAFF s ON s.staff_id = w.flagged_by
                            LEFT JOIN VISIT v ON v.visit_id = w.visit_id
                            WHERE w.user_id = ? AND w.active = 1""", (user_id,)).fetchall()
    items = []
    for f in sorted(flags, key=lambda f: GROUP2.index(f["metric"])):
        newest = _newest(conn, user_id, f["metric"])
        items.append(dict(f, newest=newest, outside=_outside(newest)))
    doctor = responsible_doctor(conn, user_id, today)
    row = conn.execute("""SELECT u.full_name, p.edd FROM USER_ACCOUNT u LEFT JOIN PREGNANCY_PROFILE p ON p.user_id = u.user_id
                          WHERE u.user_id = ?""", (user_id,)).fetchone()
    to_review = visit is not None and any(f["visit_id"] != visit["visit_id"] for f in flags)
    return {"user_id": user_id, "mother": row["full_name"], "edd": row["edd"],
            "week": gestational_week(date.fromisoformat(row["edd"]), today) if row["edd"] else None,
            "doctor_name": conn.execute("SELECT full_name FROM STAFF WHERE staff_id = ?", (doctor,)).fetchone()[0] if doctor else None,
            "visit": visit, "items": items, "free": [m for m in GROUP2 if m not in {f["metric"] for f in flags}],
            "to_review": to_review, "missed_week": None if to_review else _missed_week(flags, row["edd"], today)}


def mothers(conn: sqlite3.Connection, doctor_id: str, today: date) -> list[dict]:
    """FR-048: the mothers in this doctor's care (BR-010) with a visit or a missed check-up; no case is needed. A missed
    check-up comes first (by visit date it would be last), then the newest visit."""
    if staff_role(conn, doctor_id) != "Doctor":
        raise ActionError(403, DOCTOR_ONLY)
    rows = [review(conn, u, today) for u in visible_users(conn, doctor_id, today)]
    return sorted((r for r in rows if r["visit"] or r["missed_week"]), reverse=True,
                  key=lambda r: (r["missed_week"] is not None, r["visit"]["visit_date"] if r["visit"] else "", r["to_review"], r["mother"]))


def may_review(conn: sqlite3.Connection, doctor_id: str, user_id: str, today: date) -> bool:
    """BR-010: a mother in his care, or one whose open case was given to him."""
    return staff_role(conn, doctor_id) == "Doctor" and (user_id in visible_users(conn, doctor_id, today) or conn.execute(
        "SELECT 1 FROM CARE_CASE WHERE user_id = ? AND assigned_doctor_id = ? AND status <> 'Resolved'", (user_id, doctor_id)).fetchone() is not None)


def _content(conn: sqlite3.Connection, choice: dict) -> tuple:
    note = (choice.get("note") or "").strip() or None
    template_id = choice.get("template_id") or None
    custom_text = (choice.get("custom_text") or "").strip() or None
    if custom_text and len(custom_text) > 1000:
        raise ActionError(422, "At most 1000 characters (D-46)")
    if template_id and conn.execute("SELECT 1 FROM GUIDANCE_TEMPLATE WHERE template_id = ?", (template_id,)).fetchone() is None:
        raise ActionError(422, "Unknown guidance template")
    return note, template_id, custom_text


def save_review(conn: sqlite3.Connection, user_id: str, doctor_id: str, now: datetime, choices: list[dict]) -> list[str]:
    """BR-030: carry out the doctor's choices — all of them or none. Each is {"action", "flag_id" (Add: "metric"), "note",
    "template_id", "custom_text", "confirmed" (Stop)}. One notice to the mother when something changed (ALR FR-022).
    Returns the ids of the new instructions, in the order of the choices."""
    if staff_role(conn, doctor_id) != "Doctor":
        raise ActionError(403, DOCTOR_ONLY)
    visit = latest_visit(conn, user_id, now.date())
    current = {f["flag_id"]: f for f in conn.execute("SELECT * FROM WATCH_FLAG WHERE user_id = ? AND active = 1", (user_id,))}
    taken = {f["metric"] for f in current.values()}
    off, new, changed = [], [], None                # every choice is checked before the first write
    for choice in choices:
        action, old = choice["action"], current.get(choice.get("flag_id"))
        if action == ADD:
            metric = choice.get("metric")
            if metric not in GROUP2:
                raise ActionError(422, "Choose a group-2 metric")
            if metric in taken:
                raise ActionError(409, CHANGED)
            taken.add(metric)
        elif action not in CHOICES:
            raise ActionError(422, "Choose Continue, Edit or Stop")
        elif old is None or old["flag_id"] in off:
            raise ActionError(409, CHANGED)
        else:
            metric = old["metric"]
            off.append(old["flag_id"])
        if action == STOP:
            if _outside(_newest(conn, user_id, metric)) and not choice.get("confirmed"):
                raise ActionError(422, CONFIRM)
            changed = old["flag_id"]
            continue
        before = (old["note"], old["template_id"], old["custom_text"]) if old else None
        content = before if action == CONTINUE else _content(conn, choice)
        new.append((str(uuid.uuid4()), metric, *content))
        if content != before:
            changed = new[-1][0]
    try:
        conn.executemany("UPDATE WATCH_FLAG SET active = 0 WHERE flag_id = ?", [(f,) for f in off])
        conn.executemany("""INSERT INTO WATCH_FLAG (flag_id, user_id, visit_id, metric, flagged_by, flagged_at, note,
                                template_id, custom_text, active)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)""",
                         [(flag_id, user_id, visit["visit_id"] if visit else None, metric, doctor_id, now.date().isoformat(),
                           note, template_id, custom_text) for flag_id, metric, note, template_id, custom_text in new])
        if changed:
            notifications.notify_instructions(conn, changed, doctor_id, now)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return [n[0] for n in new]


def save_instruction(conn: sqlite3.Connection, user_id: str, doctor_id: str, now: datetime, metric: str,
                     note: str | None = None, template_id: str | None = None, custom_text: str | None = None, keep: bool = False) -> str:
    """The form of the case page: one metric, added or edited. `keep` (D-184): the form has no field for the
    above-threshold guidance, so an edited instruction keeps the one it has."""
    old = conn.execute("SELECT flag_id, template_id, custom_text FROM WATCH_FLAG WHERE user_id = ? AND metric = ? AND active = 1", (user_id, metric)).fetchone()
    if keep and old:
        template_id, custom_text = old["template_id"], old["custom_text"]
    return save_review(conn, user_id, doctor_id, now, [{"action": EDIT if old else ADD, "flag_id": old[0] if old else None, "metric": metric,
                                                        "note": note, "template_id": template_id, "custom_text": custom_text}])[0]
