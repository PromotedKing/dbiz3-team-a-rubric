"""S-009 notification list: ACC FR-025, FR-026; S-009 SR-001 targets (specs/009-acc-profile, research R3, R6)."""
import re
import sqlite3
from datetime import datetime

from .. import tci_feed, ui
from ..alr import thresholds

TYPES = ("Report", "Visit result", "Appointment", "Instruction reminder")
UNREAD = "Unread"


def list_for(conn: sqlite3.Connection, user_id: str, type_: str | None = None, *, unread_only: bool = False) -> list[sqlite3.Row]:
    sql = "SELECT * FROM NOTIFICATION WHERE user_id = ?"
    args: list = [user_id]
    if type_ in TYPES:
        sql += " AND type = ?"
        args.append(type_)
    if unread_only or type_ == UNREAD:
        sql += " AND read_at IS NULL"
    return conn.execute(sql + " ORDER BY created_at DESC, rowid DESC", args).fetchall()


UNREAD_CARDS = """SELECT COUNT(DISTINCT COALESCE(case_id, notification_id)) FROM NOTIFICATION
                  WHERE user_id = ? AND read_at IS NULL"""


def unread_count(conn: sqlite3.Connection, user_id: str) -> int:
    """Counts every type, whatever the filter (ACC §10 Q16 open). D-115 (proposed): one per card, so the
    several notices of one case count once."""
    return conn.execute(UNREAD_CARDS, (user_id,)).fetchone()[0]


def by_case(rows: list[sqlite3.Row]) -> list[tuple[sqlite3.Row, list[sqlite3.Row]]]:
    """D-115 (proposed): FR-018 still writes one notice per status change or response, but the list shows one card
    per case: its newest notice, with every notice of that case. A notice without a case is its own card."""
    groups: dict[str, list[sqlite3.Row]] = {}
    for n in rows:                                                    # newest first, so the first of a case leads its card
        groups.setdefault(n["case_id"] or n["notification_id"], []).append(n)
    return [(g[0], g) for g in groups.values()]


def _target(conn: sqlite3.Connection, n: sqlite3.Row, now: datetime) -> str:
    base = f"/m/{n['user_id']}"
    if n["type"] == "Visit result":
        return f"{base}/health"          # "New visit results" opens S-023 (Ánh §2, S-008 Q3)
    if n["type"] == "Instruction reminder":
        return f"{base}/instructions"
    if n["type"] == "Appointment":
        path = f"{base}/appointments"
        current, history = tci_feed.appointments(conn, n["user_id"], now)
        for tab, rows in (("current", current), ("history", history)):
            for row in rows:
                if row["appointment_id"] == n["appointment_ref"]:
                    return f"{path}?tab={tab}#appointment-{row['appointment_id']}"
        return path
    case = conn.execute("SELECT metric_report_id FROM CARE_CASE WHERE case_id = ?", (n["case_id"],)).fetchone() if n["case_id"] else None
    if case is None:
        return f"{base}/my-reports"
    return f"{base}/reports/{case[0]}" if case[0] else f"{base}/cases/{n['case_id']}"


def open_notice(conn: sqlite3.Connection, user_id: str, notification_id: str, now: datetime) -> str | None:
    """FR-026: read when opened, the first read time is kept. None when it is not this mother's notification."""
    n = conn.execute("SELECT * FROM NOTIFICATION WHERE notification_id = ? AND user_id = ?", (notification_id, user_id)).fetchone()
    if n is None:
        return None
    at = now.strftime("%Y-%m-%d %H:%M")
    if n["case_id"]:                 # D-115: the card stands for the notices of its case up to this one, so opening it reads them
        conn.execute("""UPDATE NOTIFICATION SET read_at = ? WHERE user_id = ? AND case_id = ? AND created_at <= ? AND read_at IS NULL""",
                     (at, user_id, n["case_id"], n["created_at"]))
    else:
        conn.execute("UPDATE NOTIFICATION SET read_at = ? WHERE notification_id = ? AND read_at IS NULL", (at, notification_id))
    conn.commit()
    return _target(conn, n, now)


def read_answer(conn: sqlite3.Connection, user_id: str, case_id: str, now: datetime) -> None:
    """CLI Q43 (5): S-026 shows the answers of the case, so opening it reads the notices of that case."""
    conn.execute("UPDATE NOTIFICATION SET read_at = ? WHERE user_id = ? AND case_id = ? AND read_at IS NULL",
                 (now.strftime("%Y-%m-%d %H:%M"), user_id, case_id))
    conn.commit()


def mark_all_read(conn: sqlite3.Connection, user_id: str, now: datetime) -> None:
    conn.execute("UPDATE NOTIFICATION SET read_at = ? WHERE user_id = ? AND read_at IS NULL", (now.strftime("%Y-%m-%d %H:%M"), user_id))
    conn.commit()


def parse_response(text: str | None) -> dict:
    """The doctor's free text as Màn 10 shows it: lines starting with "-", "*", "•" or "+" are to-dos, a "Hẹn khám:" line
    (or "Follow-up visit:", as the English page says; any case, spaces around ":" allowed) is the follow-up, the rest is the comment (U9; Tâm's review)."""
    comment, todo, follow_up = [], [], None
    for line in (text or "").splitlines():
        line = line.strip()
        bullet = re.match(r"^[-*•+–]\s*(.+)$", line)
        visit = re.match(r"^(?:hẹn\s+khám|follow-up\s+visit)\s*:\s*(.*)$", line, re.IGNORECASE)   # the English page names it in English
        if visit:
            follow_up = visit.group(1).strip() or None
        elif bullet:
            todo.append(bullet.group(1).strip())
        elif line:
            comment.append(line)
    return {"comment": "\n".join(comment), "todo": todo, "follow_up": follow_up}


VISIT_AT = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})(?:\s*[·,]?\s*(\d{1,2}):(\d{2}))?")


def _came_earlier(rows: list, asked: datetime, sent_at: str) -> bool:
    """D-190 (proposed): after the doctor asked, she booked another visit that is before the asked one, or before the
    visit she already had. One she booked before the doctor asked does not count: the doctor knew of it."""
    return any(a["created_at"][:16] >= sent_at[:16] and
               (datetime.fromisoformat(a["appointment_at"]) <= asked or
                any(b["created_at"] < a["created_at"] and b["appointment_at"] > a["appointment_at"] for b in rows))
               for a in rows)


def requested_visits(conn: sqlite3.Connection, user_id: str, now: datetime) -> list[dict]:
    """QA BUG-11 (D-122 proposed): a visit a doctor asked for in an answer ("Hẹn khám: dd/mm/yyyy · HH:MM", U9) that is
    still ahead and not yet booked on that day in the TCI app. Appointments stay in the TCI app (spec-APT, D-88), so the
    sub-app does not create one: it shows the request on Home and Appointments with a booking link filled in."""
    rows = tci_feed.appointments(conn, user_id, now)[0]
    booked = {row["appointment_at"][:10] for row in rows}
    # D-190 (proposed): her booked visit is at most 2 days away, so the earlier one is no longer offered
    if rows and (datetime.fromisoformat(rows[0]["appointment_at"]).date() - now.date()).days <= 2:
        return []
    out, seen = [], set()
    for case_id, in conn.execute("SELECT case_id FROM CARE_CASE WHERE user_id = ? ORDER BY created_at DESC", (user_id,)):
        resp = latest_response(conn, case_id)
        follow_up = parse_response(_response_text(resp))["follow_up"] if resp else None
        m = VISIT_AT.search(follow_up or "")
        if not m:
            continue
        try:
            at = datetime(int(m[3]), int(m[2]), int(m[1]), int(m[4] or 8), int(m[5] or 0))
        except ValueError:
            continue
        day = at.date().isoformat()
        if at <= now or day in booked or day in seen or _came_earlier(rows, at, resp["sent_at"]):
            continue
        seen.add(day)
        doctor = conn.execute("SELECT r.responder_id FROM STAFF_RESPONSE r WHERE r.case_id = ? ORDER BY r.sent_at DESC, r.rowid DESC LIMIT 1",
                              (case_id,)).fetchone()[0]
        out.append({"id": resp["response_id"], "at": at, "day": day, "time": at.strftime("%H:%M"), "text": follow_up, "by": ui.display_name(resp["full_name"]),
                    "role": resp["responder_role"], "doctor_id": doctor if resp["responder_role"] == "Doctor" else ""})
    return sorted(out, key=lambda r: r["at"])


def latest_response(conn: sqlite3.Connection, case_id: str | None) -> sqlite3.Row | None:
    if not case_id:
        return None
    return conn.execute("""SELECT r.response_id, r.understood_at, r.custom_text, r.responder_role, r.sent_at, s.full_name, CASE WHEN r.custom_text IS NULL THEN t.content END AS template_text
                           FROM STAFF_RESPONSE r JOIN STAFF s ON s.staff_id = r.responder_id
                           LEFT JOIN GUIDANCE_TEMPLATE t ON t.template_id = r.template_id
                           WHERE r.case_id = ? ORDER BY r.sent_at DESC, r.rowid DESC LIMIT 1""", (case_id,)).fetchone()


def _response_text(resp: sqlite3.Row | None) -> str:
    return "\n".join(x for x in (resp["template_text"], resp["custom_text"]) if x) if resp else ""


def _about(conn: sqlite3.Connection, case_id: str | None) -> dict:
    """What the mother reported in this case: "above" when the value is over the threshold (never hard-coded, thresholds module)."""
    empty = {"report": None, "record": None, "symptoms": [], "above": False, "status": None, "question": None}
    case = conn.execute("SELECT * FROM CARE_CASE WHERE case_id = ?", (case_id,)).fetchone() if case_id else None
    if case is None:
        return empty
    out = {**empty, "status": case["status"]}
    if case["chat_message_id"]:
        out["question"] = conn.execute("SELECT text, sent_at FROM CHAT_MESSAGE WHERE message_id = ?", (case["chat_message_id"],)).fetchone()
        return out
    rep = conn.execute("SELECT * FROM METRIC_REPORT WHERE report_id = ?", (case["metric_report_id"],)).fetchone()
    out["report"] = rep
    out["symptoms"] = [r[0] for r in conn.execute("SELECT symptom FROM REPORT_SYMPTOM WHERE report_id = ? ORDER BY symptom", (rep["report_id"],))]
    if rep["health_metric_record_id"]:
        h = conn.execute("SELECT * FROM HEALTH_METRIC_RECORD WHERE record_id = ?", (rep["health_metric_record_id"],)).fetchone()
        out["record"] = h
        out["above"] = thresholds.evaluate(conn, h["metric"], h["value"], h["glucose_context"]) == thresholds.ABOVE
    return out


def card(conn: sqlite3.Connection, n: sqlite3.Row, group: list[sqlite3.Row] | None = None) -> dict:
    """One card of Màn 9: tag, title, preview of the answer, who sent it; `unread` when any notice of its case is (D-115)."""
    about = _about(conn, n["case_id"])
    resp = latest_response(conn, n["case_id"])
    parsed = parse_response(_response_text(resp))
    if n["type"] != "Report":
        tag = (n["type"], "ok" if n["type"] == "Visit result" else "un")
    elif about["status"] == "Resolved":
        tag = ("Resolved", "un")
    elif about["above"]:
        tag = ("Above threshold", "al")
    else:
        tag = (about["status"] or "Report", "inf")
    return {"n": n, "tag": tag, "preview": parsed["comment"] or n["subtitle"], "translate_preview": not parsed["comment"],
            "doctor": ui.display_name(resp["full_name"]) if resp else None, "role": resp["responder_role"] if resp else None,
            "unread": any(x["read_at"] is None for x in (group or [n]))}


def cards_for(conn: sqlite3.Connection, user_id: str, type_: str | None = None, *, unread_only: bool = False) -> list[dict]:
    cards = [card(conn, n, g) for n, g in by_case(list_for(conn, user_id, type_))]
    cards.sort(key=lambda c: not (c["unread"] and c["doctor"]))     # QA BUG-16 (D-122): an unread staff answer stays on top
    return [c for c in cards if c["unread"]] if unread_only else cards


def detail(conn: sqlite3.Connection, user_id: str, notification_id: str) -> dict | None:
    """Màn 10, only for a notification with an answer from clinical staff; the others open their own target."""
    n = conn.execute("SELECT * FROM NOTIFICATION WHERE notification_id = ? AND user_id = ?", (notification_id, user_id)).fetchone()
    resp = latest_response(conn, n["case_id"]) if n else None
    if resp is None:
        return None
    status = conn.execute("SELECT status FROM CARE_CASE WHERE case_id = ?", (n["case_id"],)).fetchone()[0]
    return {"n": n, "resp": resp, "about": _about(conn, n["case_id"]), "card": card(conn, n), "open": status != "Resolved",
            **parse_response(_response_text(resp))}


def understood(conn: sqlite3.Connection, user_id: str, notification_id: str, now: datetime) -> bool:
    """D-181 (proposed): the mother says she understood the latest answer, while the case is still open, so the staff
    member sees it before closing it. Once per answer; a closed case or a notice without an answer changes nothing."""
    d = detail(conn, user_id, notification_id)
    if d is None or not d["open"] or d["resp"]["understood_at"]:
        return False
    conn.execute("UPDATE STAFF_RESPONSE SET understood_at = ? WHERE response_id = ? AND understood_at IS NULL",
                 (max(now.strftime("%Y-%m-%d %H:%M"), d["resp"]["sent_at"]), d["resp"]["response_id"]))
    conn.commit()
    return True


def home_notice(conn: sqlite3.Connection, user_id: str) -> tuple | None:
    """The card on Home (Màn 4): the newest unread answer from clinical staff and how many cases were answered; otherwise the newest unread notice."""
    unread = [n for n, _ in by_case(list_for(conn, user_id, UNREAD))]      # D-115: one per case
    answers = [n for n in unread if latest_response(conn, n["case_id"]) is not None]
    if answers:
        return answers[0], len(answers)
    return (unread[0], 0) if unread else None
