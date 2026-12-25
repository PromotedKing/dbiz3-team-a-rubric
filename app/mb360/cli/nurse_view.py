"""The screens of a nurse who is not the head nurse, after the team's template of 22/12/2026 (D-182, proposed; spec-CLI
v1.21.0 §7.7): "My work", "Case list", her Notifications as sentences and the texts of the reminders.

Read only. Every case, limit and move comes from `queue`, `assign` and CASE_STATUS_HISTORY as they stand: this module
only groups them and puts them into words, so the screens cannot say something else than the rules (BR-014 – BR-029).
Every number of minutes is read from RESPONSE_RULE (BR-017)."""
import sqlite3
from datetime import datetime, timedelta

from .. import ui
from ..alr import thresholds
from . import assign, queue

DB_TIME = "%Y-%m-%d %H:%M"
ESCALATED, RESOLVED = "Escalated to doctor", "Resolved"
QUOTE_MAX = 90            # look only: a chatbot question is cut in a list; the case page shows it whole
WORK_ROWS = 8             # look only: "My work" shows so many cases of each group, the rest stay on the case list
DAYS = (0, 1, 7, 30)      # the "Date" filter of the case list: all, today, last 7 days, last 30 days


def problem(r: dict) -> str:
    """What the mother reported, as one line in the language of the page: the symptoms, the value with how it stands
    against THRESHOLD_RULE, or her question to the chatbot in quotation marks."""
    if r["case_source"] == "Chatbot":
        text = " ".join(ui.t_known(r["content"] or "").split())
        return "“" + (text if len(text) <= QUOTE_MAX else text[:QUOTE_MAX].rsplit(" ", 1)[0] + "…") + "”"
    if r["value"] is None:
        return ui.t_list(r["content"])
    text = f"{ui.t(r['content'])} {ui.t_known(r['value'])}"
    if r["severe"]:
        text += ", " + ui.t("Severe range").lower()
    elif r["label"] in thresholds.FLAGGED:
        text += ", " + ui.t(r["label"]).lower()
    if r.get("with_symptoms"):
        text += " · " + ui.t("With:") + " " + ui.t_list(r["with_symptoms"]).lower()
    return text


def minutes(text: str | None, at: datetime) -> int | None:
    return None if not text else max(0, int((at - datetime.strptime(text[:16], DB_TIME)).total_seconds() // 60))


def _waits_to_be_taken(r: dict) -> bool:
    return r["status"] in queue.OPEN and not r["acknowledged"]


def lines(rows: list[dict], at: datetime) -> list[dict]:
    """The rows of a list, in the order given: one line per case, but the urgent cases of one mother that wait to be
    acknowledged share a line ("Accept 2 cases"). `cases`: the cases of the line; the time left is the shortest one."""
    out, urgent = [], {}
    for r in rows:
        waits = _waits_to_be_taken(r)
        line = urgent.get(r["user_id"]) if waits and r["level"] == queue.URGENT else None
        if line is not None:
            line["cases"].append(r)
            if r["due"] is not None and (line["due"] is None or r["due"] < line["due"]):
                line.update({k: r[k] for k in ("due", "left", "bar", "pct", "claimed_at", "last_reason", "submitted_at")})
            continue
        line = dict(r, cases=[r], waits=waits)
        out.append(line)
        if waits and r["level"] == queue.URGENT:
            urgent[r["user_id"]] = line
    for line in out:
        line["n"] = len(line["cases"])
        line["given_min"] = minutes(line["claimed_at"], at)
        line["sent_min"] = minutes(line["submitted_at"], at)
        line["by_head"] = line["last_reason"] == assign.HEAD_NURSE
    return out


def take_groups(conn: sqlite3.Connection, rows: list[dict], at: datetime) -> list[dict]:
    """FR-039, BR-024: the red frame — the urgent cases assigned to her and not acknowledged (`urgent_summary`'s pop-up
    list), one line per mother, the shortest time left first."""
    found = queue.with_limits(conn, [dict(r) for r in rows], at)
    found.sort(key=lambda r: (r["due"] is None, r["due"] or at, r["submitted_at"]))
    return lines(found, at)


def _history(conn: sqlite3.Connection, status: str) -> dict[str, sqlite3.Row]:
    return {r["case_id"]: r for r in conn.execute(
        """SELECT h.case_id, h.changed_at, h.changed_by, h.role, s.full_name FROM CASE_STATUS_HISTORY h
           LEFT JOIN STAFF s ON s.staff_id = h.changed_by WHERE h.status = ?""", (status,))}


def with_steps(conn: sqlite3.Connection, rows: list[dict], at: datetime) -> list[dict]:
    """For her cases a doctor has: since when, who has it now, whether the doctor answered or is late (BR-028); for her
    closed cases: when and by whom (CASE_STATUS_HISTORY)."""
    sent, closed = _history(conn, ESCALATED), _history(conn, RESOLVED)
    answered = {r[0] for r in conn.execute("SELECT DISTINCT case_id FROM STAFF_RESPONSE WHERE responder_role = 'Doctor'")}
    for r in rows:
        if r["status"] == ESCALATED:
            h = sent.get(r["case_id"])
            r["escalated_min"] = minutes(h["changed_at"], at) if h else None
            r["doctor_answered"] = r["case_id"] in answered and not r["waits_head"]
            r["doctor_late"] = r["waits_head"] or (r["limit_kind"] == "doctor" and r["left"] is not None and r["left"] <= 0)
        elif r["status"] == RESOLVED:
            h = closed.get(r["case_id"])
            r["closed_at"] = h["changed_at"] if h else None
            r["closed_by"], r["closed_role"], r["closed_name"] = (h["changed_by"], h["role"], h["full_name"]) if h else (None, None, None)
    return rows


def hers(conn: sqlite3.Connection, staff_id: str, at: datetime) -> list[dict]:
    """Every case assigned to her (BR-023) or offered to her (D-203), newest first, with its running limit and its steps."""
    rows = [r for r in queue.list_cases(conn, None, viewer=staff_id, order=queue.NEWEST) if r["claimed_by"] == staff_id or r["offered"]]
    rows = queue.with_limits(conn, rows, at)
    return with_steps(conn, rows, at)


def closed_today(rows: list[dict], at: datetime) -> list[dict]:
    today = at.strftime("%Y-%m-%d")
    return sorted((r for r in rows if r["status"] == RESOLVED and (r["closed_at"] or "")[:10] == today),
                  key=lambda r: r["closed_at"], reverse=True)


def work(conn: sqlite3.Connection, staff_id: str, at: datetime) -> dict:
    """"My work": `now` — urgent cases that wait for her to accept them; `todo` — her other open cases (accepted urgent
    ones on top, then the newest); `doctor` — her cases a doctor has, late ones on top; `done` — closed today."""
    rows = hers(conn, staff_id, at)
    open_rows = [r for r in rows if r["status"] in queue.OPEN]
    now = [r for r in open_rows if r["level"] == queue.URGENT and _waits_to_be_taken(r)]
    todo = [r for r in open_rows if r not in now]
    todo.sort(key=lambda r: r["level"] != queue.URGENT)                                  # stable: newest first inside
    doctor = [r for r in rows if r["status"] == ESCALATED]
    doctor.sort(key=lambda r: (not r["doctor_late"], r["doctor_answered"], -(r["escalated_min"] or 0)))
    return {"now": now, "todo": lines(todo, at), "doctor": lines(doctor, at), "done": closed_today(rows, at),
            "urgent_taken": sum(r["level"] == queue.URGENT for r in todo), "doctor_late": sum(r["doctor_late"] for r in doctor),
            "limit": WORK_ROWS}


def filtered(rows: list[dict], at: datetime, source: str = "", level: str = "", days: int = 0) -> list[dict]:
    """The three filters of the case list. "Date" is the day the mother sent it."""
    first = (at.date() - timedelta(days=days - 1)).isoformat() if days else ""
    return [r for r in rows if (not source or r["case_source"] == source) and (not level or r["level"] == level)
            and (r["submitted_at"][:10] >= first)]


# ---------------------------------------------------------------- Notifications (FR-047, D-182 proposed)

GIVEN, OVERDUE, ANSWERED, CLOSED = "given", "overdue", "answered", "closed"


def events(conn: sqlite3.Connection, staff_id: str, at: datetime, open_only: bool = True) -> list[dict]:
    """What happened to the cases given to this nurse, newest first, one event per line, for a readable sentence: a case
    was given to her (CASE_ASSIGNMENT); a case went on because its time ran out — hers, or her escalated case a doctor did
    not answer (the row that follows hers, BR-024, BR-028); a doctor answered (STAFF_RESPONSE); someone else closed it
    (CASE_STATUS_HISTORY). Nothing is stored and there is no read state (DM-32): `new` is a case that still waits for her
    to accept it, the number on the menu. `open_only` leaves out the closed cases."""
    offers = set(assign.offered_to(conn, staff_id, at))      # D-203: Urgent cases every nurse present may accept
    ids = [r[0] for r in conn.execute("SELECT DISTINCT case_id FROM CASE_ASSIGNMENT WHERE staff_id = ?", (staff_id,))] + list(offers)
    if not ids:
        return []
    cards = {c["case_id"]: c for c in queue.list_cases(conn) if c["case_id"] in set(ids)}
    closed = _history(conn, RESOLVED)
    out = []
    for case_id, case in cards.items():
        if open_only and case["status"] == RESOLVED:
            continue
        rows = assign.rows(conn, case_id)
        given = [i for i, a in enumerate(rows) if a["staff_id"] == staff_id and a["reason"] != assign.DOCTOR_OVERDUE]
        if case_id in offers:
            out.append(dict(case, kind=GIVEN, at=rows[-1]["assigned_at"], by=None, reason=assign.NEW_CASE, new=True, moved=False))
        elif given:                                  # one line per case: the latest time it was given to her (as FR-047)
            a = rows[given[-1]]
            mine = case["claimed_by"] == staff_id
            out.append(dict(case, kind=GIVEN, at=a["assigned_at"], by=a["by_name"], reason=a["reason"],
                            new=mine and case["status"] in queue.OPEN and a["acknowledged_at"] is None and given[-1] == len(rows) - 1,
                            moved=not mine))
        for before, a in zip(rows, rows[1:]):
            out_of_time = before["staff_id"] == staff_id and a["reason"] in (assign.LATE, assign.REASSIGNED, *assign.DOCTOR_STEPS)
            if case["claimed_by"] == staff_id and a["reason"] == assign.DOCTOR_OVERDUE:
                out.append(dict(case, kind=OVERDUE, at=a["assigned_at"], to_name=None, to_head=True, to_doctor=False, doctor_late=True, new=False, moved=False))
            elif out_of_time and case["claimed_by"] != staff_id:
                out.append(dict(case, kind=OVERDUE, at=a["assigned_at"], to_name=a["name"], to_head=bool(a["is_head_nurse"]), to_doctor=a["reason"] in assign.DOCTOR_STEPS,
                                doctor_late=False, new=False, moved=True))
        for a in conn.execute("""SELECT r.sent_at, s.full_name FROM STAFF_RESPONSE r JOIN STAFF s ON s.staff_id = r.responder_id
                                 WHERE r.case_id = ? AND r.responder_role = 'Doctor'""", (case_id,)):
            if case["claimed_by"] == staff_id:
                out.append(dict(case, kind=ANSWERED, at=a["sent_at"], by=a["full_name"], new=False, moved=False))
        h = closed.get(case_id)
        if h is not None and case["status"] == RESOLVED and h["changed_by"] != staff_id:
            out.append(dict(case, kind=CLOSED, at=h["changed_at"], by=h["full_name"], by_role=h["role"], new=False, moved=False))
    order = {GIVEN: 0, OVERDUE: 1, ANSWERED: 2, CLOSED: 3}
    out.sort(key=lambda e: (e["at"], order[e["kind"]]), reverse=True)
    return out


def by_day(found: list[dict], at: datetime) -> list[tuple[str, list[dict]]]:
    """The events under "Today", "Yesterday" and "Earlier"; empty groups are left out."""
    today, yesterday = at.strftime("%Y-%m-%d"), (at - timedelta(days=1)).strftime("%Y-%m-%d")
    groups = {"Today": [], "Yesterday": [], "Earlier": []}
    for e in found:
        groups["Today" if e["at"][:10] == today else "Yesterday" if e["at"][:10] == yesterday else "Earlier"].append(e)
    return [(k, v) for k, v in groups.items() if v]


# ---------------------------------------------------------------- the words of a reminder (FR-047, BR-029)

def reminder_words(r: dict, row: dict) -> dict:
    """The sentence of one reminder: from when its limit counts (BR-024: the mother's report, or the latest restart; for
    a doctor, the escalation) and what is still missing. {time} and {t} are filled on the page, in bold."""
    start = r["start"].strftime(DB_TIME)
    if r["kind"] == "doctor":
        began, body, after = "Given to you", "The case was given to you at {time}; after {t} the mother has no answer yet.", "{n} min after it was given to you"
    elif start == (row["claimed_at"] or "")[:16]:
        began, body, after = "Given to you", "The case was given to you at {time}; after {t} no guidance was sent and no doctor has it.", "{n} min after it was given to you"
    else:
        began, body, after = "Mother sent it", "The mother sent it at {time}; after {t} no guidance was sent and no doctor has it.", "{n} min after the mother sent it"
    return {"mother": row["mother"], "user_id": row["user_id"], "week": row["week"], "source": row["case_source"], "problem": problem(row),
            "start_iso": r["start"].strftime("%Y-%m-%dT%H:%M:%S"), "began": began, "body": body, "after": after}
