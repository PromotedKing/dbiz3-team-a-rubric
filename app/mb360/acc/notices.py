"""S-009 notification list: ACC FR-025, FR-026; S-009 SR-001 targets (specs/009-acc-profile, research R3, R6)."""
import re
import sqlite3
from datetime import datetime, timedelta

from .. import tci_feed, ui, visit_invite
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


VISIT_AT = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})(?:\s*[·,]?\s*(?:(\d{1,2}):(\d{2})|(\d{1,2})h\s*-\s*(\d{1,2})h))?")


def _came_earlier(rows: list, asked: datetime, sent_at: str) -> bool:
    """D-190 (proposed): after the doctor asked, she booked another visit that is before the asked one, or before the
    visit she already had. One she booked before the doctor asked does not count: the doctor knew of it."""
    return any(a["created_at"][:16] >= sent_at[:16] and
               (datetime.fromisoformat(a["appointment_at"]) <= asked or
                any(b["created_at"] < a["created_at"] and b["appointment_at"] > a["appointment_at"] for b in rows))
               for a in rows)


def _asks(conn: sqlite3.Connection, user_id: str, now: datetime) -> list[dict]:
    """Every request to come in, newest first: the last answer of each case that holds one, and the doctor's last
    invitation from her page (D-201), which takes the place of the older requests."""
    from ..cli import queue                                                   # late: queue loads the chatbot, which loads this
    out, seen = [], set()
    for r in conn.execute("""SELECT r.*, c.status, c.metric_report_id, s.full_name, CASE WHEN r.custom_text IS NULL THEN t.content END AS template_text
                             FROM STAFF_RESPONSE r JOIN CARE_CASE c ON c.case_id = r.case_id JOIN STAFF s ON s.staff_id = r.responder_id
                             LEFT JOIN GUIDANCE_TEMPLATE t ON t.template_id = r.template_id
                             WHERE c.user_id = ? ORDER BY r.sent_at DESC, r.rowid DESC""", (user_id,)):
        parts = parse_response(_response_text(r))
        if r["case_id"] in seen or not parts["follow_up"]:
            continue
        seen.add(r["case_id"])
        fresh = now - datetime.fromisoformat(r["sent_at"]) < timedelta(hours=visit_invite.AT_ONCE_HOURS)
        urgent = (r["status"] != "Resolved" or fresh) and queue.level(conn, r["case_id"]) == queue.URGENT
        out.append({"id": r["response_id"], "user_id": user_id, "case_id": r["case_id"], "text": parts["follow_up"], "sent_at": r["sent_at"], "urgent": urgent,
                    "say": parts["comment"] if urgent else "", "by": ui.display_name(r["full_name"]), "role": r["responder_role"],
                    "doctor_id": r["responder_id"] if r["responder_role"] == "Doctor" else "", "understood_at": r["understood_at"], "fresh": fresh,
                    "href": f"/m/{user_id}/reports/{r['metric_report_id']}" if r["metric_report_id"] else f"/m/{user_id}/cases/{r['case_id']}"})
    if i := visit_invite.latest(conn, user_id):
        out = [a for a in out if a["urgent"] or a["sent_at"] > i["sent_at"]]
        out.append({"id": i["invite_id"], "user_id": user_id, "case_id": None, "text": i["visit_line"], "sent_at": i["sent_at"], "urgent": False, "say": i["message"] or "",
                    "by": ui.display_name(i["full_name"]), "role": "Doctor", "doctor_id": i["doctor_id"], "understood_at": None, "fresh": True, "href": ""})
    return sorted(out, key=lambda a: a["sent_at"], reverse=True)


def visit_requests(conn: sqlite3.Connection, user_id: str, now: datetime) -> list[dict]:
    """The requests that are still ahead, each with its `state`: "open"; "coming": she said she comes now; "booked": she
    booked it or something earlier after the doctor asked (`visit`: when); "covered": the visit she already had is
    early enough. An Urgent case is covered only by a visit before the end of the frame asked for (D-201)."""
    rows = tci_feed.appointments(conn, user_id, now)[0]
    out = []
    for a in _asks(conn, user_id, now):
        if a["text"] == visit_invite.AT_ONCE:
            if a["fresh"]:
                out.append({**a, "now": True, "state": "coming" if a["understood_at"] else "open", "at": now, "day": "", "when": ""})
            continue
        m = VISIT_AT.search(a["text"])
        if not m:
            continue
        try:
            at = datetime(int(m[3]), int(m[2]), int(m[1]), int(m[4] or m[6] or 8), int(m[5] or 0))
            end = at.replace(hour=int(m[7])) if m[7] else at
        except ValueError:
            continue
        if end <= now:
            continue
        times = [(datetime.fromisoformat(r["appointment_at"]), r) for r in rows]
        if a["urgent"]:
            early = [(t, r) for t, r in times if t <= end]
        else:
            early = [(t, r) for t, r in times if t.date() == at.date()] or (times[:1] if _came_earlier(rows, at, a["sent_at"]) else []) \
                or [(t, r) for t, r in times[:1] if (t.date() - now.date()).days <= visit_invite.NEAR_DAYS]
        state = "open" if not early else "booked" if early[0][1]["created_at"][:16] >= a["sent_at"][:16] else "covered"
        out.append({**a, "now": False, "state": state, "visit": f"{early[0][0]:%d/%m/%Y · %H:%M}" if early else "", "at": at, "day": at.date().isoformat(),
                    "time": at.strftime("%H:%M"), "frame": bool(m[7]), "when": f"{at:%d/%m/%Y} · " + (f"{at.hour}h - {end.hour}h" if m[7] else f"{at:%H:%M}")})
    return out


def requested_visits(conn: sqlite3.Connection, user_id: str, now: datetime) -> list[dict]:
    """QA BUG-11 (D-122 proposed): the requests her Home and visits page show. Appointments stay in the TCI app (spec-APT,
    D-88), so the sub-app does not create one: the card carries a booking link filled in. One card per day."""
    # D-214 (proposed): "come in now" takes the place of the visits asked for before it; the booked visit stays
    at_once = max((a["sent_at"] for a in _asks(conn, user_id, now) if a["text"] == visit_invite.AT_ONCE), default="")
    days = {a["day"]: a for a in reversed(visit_requests(conn, user_id, now)) if a["state"] in ("open", "coming") and (a["now"] or a["sent_at"] > at_once)}
    return sorted(days.values(), key=lambda a: (not a["now"], a["at"]))


def coming(conn: sqlite3.Connection, user_id: str, response_id: str, now: datetime) -> bool:
    """D-201: she says she comes in now. Kept as "understood" on that answer, also when the case is closed meanwhile."""
    if not any(a["now"] and a["id"] == response_id for a in visit_requests(conn, user_id, now)):
        return False
    conn.execute("UPDATE STAFF_RESPONSE SET understood_at = ? WHERE response_id = ? AND understood_at IS NULL", (now.strftime("%Y-%m-%d %H:%M"), response_id))
    conn.commit()
    return True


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


def days_for(cards: list[dict]) -> list[tuple[str, list[dict]]]:
    """D-217 (proposed): the list by day, newest first; a staff answer she has not read stands first under "new" (QA BUG-16)."""
    days: dict[str, list[dict]] = {}
    for c in cards:
        days.setdefault("new" if c["unread"] and c["doctor"] else c["n"]["created_at"][:10], []).append(c)
    return list(days.items())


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


def new_answer(conn: sqlite3.Connection, user_id: str) -> dict | None:
    """D-210 (proposed): the newest answer or invitation from clinical staff she has not opened, for the dialog on any
    screen. The unread count cannot tell: it counts a case once, so an answer after an unread status notice adds nothing."""
    n = conn.execute("""SELECT * FROM NOTIFICATION WHERE user_id = ? AND read_at IS NULL AND
                        ((type = 'Report' AND title LIKE '% responded to your %') OR title = ?)
                        ORDER BY created_at DESC, rowid DESC LIMIT 1""", (user_id, visit_invite.TITLE)).fetchone()
    if n is None:
        return None
    if n["title"] == visit_invite.TITLE:
        r = visit_invite.latest(conn, user_id)
        text, visit, role = r["message"] or "", r["visit_line"], "Doctor"
    else:
        r = latest_response(conn, n["case_id"])
        parts = parse_response(_response_text(r))
        text, visit, role = "\n".join([parts["comment"], *(f"- {x}" for x in parts["todo"])]).strip(), parts["follow_up"], r["responder_role"]
    return {"id": n["notification_id"], "by": ui.display_name(r["full_name"]), "role": role, "sent_at": r["sent_at"], "text": text,
            "visit": visit, "at_once": visit == visit_invite.AT_ONCE}


def home_notice(conn: sqlite3.Connection, user_id: str) -> tuple | None:
    """The card on Home (Màn 4): the newest unread answer from clinical staff and how many cases were answered; otherwise the newest unread notice."""
    unread = [n for n, _ in by_case(list_for(conn, user_id, UNREAD))]      # D-115: one per case
    answers = [n for n in unread if latest_response(conn, n["case_id"]) is not None]
    if answers:
        return answers[0], len(answers)
    return (unread[0], 0) if unread else None
