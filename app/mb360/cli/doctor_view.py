"""The doctor's screens, after the team's canvas "Ref UI Bác sĩ" (D-184, proposed; spec-CLI v1.22.0 §7.8): "My work", "Case
list", the case page, Notifications and the reminders.

Read only, as `nurse_view` and `head_view`: every case, limit and move comes from `queue`, `assign`, STAFF_RESPONSE and
CASE_STATUS_HISTORY as they stand; this module groups them and puts them into words. Every number of minutes is read
from RESPONSE_RULE (BR-017)."""
import sqlite3
from datetime import datetime, timedelta

from .. import ui
from ..alr import thresholds
from . import actions, assign, nurse_view, queue

ACCEPT, REPLY, CLOSE, DONE, VIEW = "accept", "reply", "close", "done", "view"      # what the case waits for from this doctor
WAITING = (ACCEPT, REPLY)
STATUS = {ACCEPT: "Waiting to be accepted", REPLY: "Waiting for a reply", CLOSE: "Answered", DONE: "Resolved", VIEW: "Escalated to doctor"}
SEEN, UNSEEN, UNKNOWN = "seen", "unseen", "unknown"
TODO, TO_CLOSE, RESOLVED, ALL = "To handle", "Waiting to be closed", "Resolved", "All"
TABS = ((TODO, WAITING), (TO_CLOSE, (CLOSE,)), (RESOLVED, (DONE,)), (ALL, (ACCEPT, REPLY, CLOSE, DONE)))
PAGE_ROWS = 10            # look only, as the canvas: "Showing 10 of 19 cases"
NOT_ACCEPTED = "No nurse accepted it"
# Why the system gave him a case, when no staff member passed it on (CASE_ASSIGNMENT.reason)
WHY = {assign.DOCTOR_ON_DUTY: "you are the doctor on duty", assign.RESPONSIBLE_DOCTOR: "you are the responsible doctor",
       assign.BACKUP_DOCTOR: "you are the backup doctor on duty", assign.ALL_DOCTORS: "every doctor can take it",
       NOT_ACCEPTED: "no nurse accepted it in time"}


def seen(conn: sqlite3.Connection, case_id: str, response) -> tuple[str, str | None]:
    """Whether the mother opened this latest doctor's response, and when: she tapped "I understand" on it, or opened its
    notice or the page of her report (`notices.read_answer`). She gets no notice while she has them turned off (S-010), so then nobody can tell."""
    if response["understood_at"]:
        return SEEN, response["understood_at"]
    row = conn.execute("""SELECT read_at FROM NOTIFICATION WHERE case_id = ? AND created_at >= ? AND title LIKE 'Doctor % responded to your %'
                          ORDER BY created_at DESC, rowid DESC LIMIT 1""", (case_id, response["sent_at"][:16])).fetchone()
    if row is None:
        return UNKNOWN, None
    return (SEEN, row["read_at"]) if row["read_at"] else (UNSEEN, None)


def _came(conn: sqlite3.Connection, r: dict, me, esc) -> tuple[str, str | None, str | None]:
    """When the case came to this doctor, who passed it on (staff id), and else why the system gave it to him."""
    steps = assign.rows(conn, r["case_id"])
    if r["status"] in queue.OPEN:                                     # given to him, not accepted yet (BR-020, D-169)
        last = steps[-1] if steps else None
        if last is not None and last["reason"] in assign.DOCTOR_STEPS:
            return last["assigned_at"], last["assigned_by"], last["reason"]
        return r["created_at"], None, NOT_ACCEPTED
    since = esc["changed_at"] if esc else r["created_at"]
    given = [a for a in steps if a["reason"] in assign.GIVE_TO and a["assigned_at"][:16] >= since[:16]]
    if given and not (esc and esc["role"] == "Doctor"):               # BR-028: given on after another doctor did not answer
        return given[-1]["assigned_at"], given[-1]["assigned_by"], given[-1]["reason"]
    if esc is None or esc["role"] != "Doctor":
        return since, esc["changed_by"] if esc else None, None
    before = next((a for a in reversed(steps) if a["assigned_at"][:16] <= since[:16]), None)      # a doctor accepted it
    if before is not None and before["reason"] in assign.DOCTOR_STEPS:
        return since, before["assigned_by"], before["reason"]
    return since, None, NOT_ACCEPTED if esc["changed_by"] == me["staff_id"] else assign.DOCTOR_ON_DUTY


def _line(conn: sqlite3.Connection, r: dict, kind: str, me, at: datetime, shared: dict) -> dict:
    """One case as his screens show it: what it waits for, who passed it to him and when, the limit that runs on him, and
    a doctor's answer with whether the mother has seen it. `r` already carries `queue.with_limits`."""
    case_id = r["case_id"]
    closed = shared["closed"].get(case_id)
    moved_at, by, why = _came(conn, r, me, shared["escalated"].get(case_id))
    who = shared["people"].get(by)
    r.update(kind=kind, moved_at=moved_at, moved_min=nurse_view.minutes(moved_at, at), why=None if who else why or NOT_ACCEPTED,
             by_name=who["full_name"] if who else None, by_role=who["role"] if who else None, by_head=bool(who and who["is_head_nurse"]),
             can_pass=kind == ACCEPT and actions.can_pass(conn, r, me["staff_id"]), answer=None, seen=None, seen_at=None, late=False, head_name=None,
             closed_at=closed["changed_at"] if closed else None, closed_by=closed["changed_by"] if closed else None, closed_name=closed["full_name"] if closed else None)
    if kind == ACCEPT and why == NOT_ACCEPTED:                        # the limit that runs there is the nurse's, not his
        r.update(due=None, left=None, bar=None, pct=0)
    r["answer"] = conn.execute("""SELECT r.*, s.full_name FROM STAFF_RESPONSE r JOIN STAFF s ON s.staff_id = r.responder_id
                                  WHERE r.case_id = ? AND r.responder_role = 'Doctor' ORDER BY r.sent_at DESC, r.rowid DESC LIMIT 1""", (case_id,)).fetchone()
    if r["answer"] is not None:
        r["seen"], r["seen_at"] = seen(conn, case_id, r["answer"])
        r["answer_min"] = nurse_view.minutes(r["answer"]["sent_at"], at)
    if r["waits_head"]:                                               # BR-028: past his time; he may still answer (FR-046)
        back = next(a for a in reversed(assign.rows(conn, case_id)) if a["reason"] == assign.DOCTOR_OVERDUE)
        r.update(late=True, head_name=back["name"], due=queue.parse_time(back["assigned_at"]), left=0, bar="late", pct=100)
    doc = queue.responsible(conn, r["user_id"], at.date())            # FR-027: he has it because her doctor is Away
    r["responsible"] = doc
    r["covering"] = doc is not None and doc["staff_id"] != me["staff_id"] and doc["availability"] == "Away" and bool(me["on_duty"])
    return r


def _shared(conn: sqlite3.Connection) -> dict:
    return {"escalated": nurse_view._history(conn, nurse_view.ESCALATED), "closed": nurse_view._history(conn, nurse_view.RESOLVED),
            "people": {s["staff_id"]: s for s in conn.execute("SELECT staff_id, full_name, role, is_head_nurse FROM STAFF")}}


def _kind(conn: sqlite3.Connection, r: dict, me, at: datetime, shared: dict) -> str | None:
    """What the case waits for from this doctor; None when it was not passed or given to him."""
    sid = me["staff_id"]
    if r["status"] in queue.OPEN:
        return ACCEPT if queue.can_take_over(conn, r, me, at) else None                                  # BR-020
    if r["status"] == nurse_view.ESCALATED:
        if r["assigned_doctor_id"] != sid and not queue.waits_for(conn, r["case_id"], sid, at):          # D-122
            return None
        return CLOSE if actions.answered(conn, r["case_id"], "Doctor") else REPLY
    closed = shared["closed"].get(r["case_id"])
    return DONE if sid in (r["assigned_doctor_id"], closed["changed_by"] if closed else None) else None


def hers(conn: sqlite3.Connection, me, at: datetime) -> list[dict]:
    """Every case passed or given to this doctor, newest first."""
    shared = _shared(conn)
    found = [(r, kind) for r in queue.list_cases(conn) if (kind := _kind(conn, r, me, at, shared)) is not None]
    queue.with_limits(conn, [r for r, _ in found], at)
    return sorted((_line(conn, r, kind, me, at, shared) for r, kind in found), key=lambda r: r["moved_at"], reverse=True)


def soonest(rows: list[dict]) -> list[dict]:
    """The urgent cases first, then the least time left; cases without a limit last."""
    return sorted(rows, key=lambda r: (r["level"] != queue.URGENT, r["due"] is None, r["due"] or datetime.max, r["moved_at"]))


def waiting(rows: list[dict]) -> list[dict]:
    return [r for r in rows if r["kind"] in WAITING]


def urgent(rows: list[dict]) -> list[dict]:
    """The red frame: the urgent cases that wait for him, the ones to accept first."""
    return sorted(soonest(r for r in waiting(rows) if r["level"] == queue.URGENT), key=lambda r: r["kind"] != ACCEPT)


def closed_today(rows: list[dict], at: datetime) -> list[dict]:
    today = at.strftime("%Y-%m-%d")
    return sorted((r for r in rows if r["kind"] == DONE and (r["closed_at"] or "")[:10] == today), key=lambda r: r["closed_at"], reverse=True)


def work(rows: list[dict], at: datetime) -> dict:
    """"My work": `now` — urgent cases to accept or to answer; `todo` — the other cases that wait for him, newest first;
    `close` — answered, the ones the mother has seen first; `done` — closed today."""
    now, todo = urgent(rows), [r for r in waiting(rows) if r["level"] != queue.URGENT]
    close = sorted((r for r in rows if r["kind"] == CLOSE), key=lambda r: r["seen"] != SEEN)
    return {"now": now, "to_accept": sum(r["kind"] == ACCEPT for r in now), "to_reply": sum(r["kind"] == REPLY for r in now), "todo": todo,
            "soon": soonest(r for r in todo if r["bar"] == "soon"), "late": sum(r["bar"] == "late" for r in todo), "close": close,
            "close_seen": sum(r["seen"] == SEEN for r in close), "done": closed_today(rows, at), "limit": nurse_view.WORK_ROWS}


def in_order(rows: list[dict], order: str) -> list[dict]:
    """The case list: what waits for him, then the answered cases, then the closed ones, newest closed first."""
    groups = [[r for r in rows if r["kind"] in kinds] for kinds in (WAITING, (CLOSE,), (DONE,))]
    if order == queue.DUE:
        groups[0] = soonest(groups[0])
    groups[2].sort(key=lambda r: r["closed_at"] or "", reverse=True)
    return [r for g in groups for r in g]


def side(rows: list[dict], current: dict) -> list[dict]:
    """The list beside the open case: what waits for him, by level, then the least time left; the open case is never left out."""
    found = [r for r in waiting(rows) if r["case_id"] != current["case_id"]] + [current]
    top = sorted(soonest(found), key=lambda r: queue.LEVEL_ORDER[r["level"]])[:20]
    return top if current in top else top + [current]


def for_case(conn: sqlite3.Connection, rows: list[dict], case_id: str, me, at: datetime) -> dict:
    """The open case, also when it is not his (a mother in his care, BR-010: he sees it). `wait`: the reminder clock of
    BR-029 while his answer is missing."""
    line = next((r for r in rows if r["case_id"] == case_id), None)
    if line is None:
        line = _line(conn, queue.with_limits(conn, [queue.find(conn, case_id)], at)[0], VIEW, me, at, _shared(conn))
    found = assign.limit(conn, case_id, at) if line["kind"] == REPLY else None
    wait = None
    if found is not None and found["kind"] == "doctor" and found["holder"] == me["staff_id"]:
        k = assign._reminder(found, at)
        wait = dict(found, k=k["shown"], left=max(0, k["left"]), gone=int((at - found["start"]).total_seconds() // 60), start_iso=found["start"].strftime("%Y-%m-%dT%H:%M:%S"),
                    next=int((k["next_at"] - at).total_seconds() // 60) if k["next_at"] else None)
    return dict(line, wait=wait)


def nurse_note(conn: sqlite3.Connection, line: dict) -> dict | None:
    """What the nurse left with the case: why it had to go to a doctor (BR-012) and what the mother already got from her.
    The data has no free note field, so nothing else is shown. None when no nurse passed it on or wrote."""
    sent = conn.execute("""SELECT r.*, s.full_name, CASE WHEN r.custom_text IS NULL THEN t.content END AS template_text FROM STAFF_RESPONSE r JOIN STAFF s ON s.staff_id = r.responder_id
                           LEFT JOIN GUIDANCE_TEMPLATE t ON t.template_id = r.template_id
                           WHERE r.case_id = ? AND r.responder_role = 'Nurse' ORDER BY r.sent_at, r.rowid""", (line["case_id"],)).fetchall()
    passed = line["by_role"] == "Nurse"
    return {"passed": passed, "must": actions.must_escalate(conn, line["case_id"]), "sent": sent} if passed or sent else None


def readings(conn: sqlite3.Connection, history, metric: str) -> list[dict]:
    """The Readings table, newest first, each marked when it is outside THRESHOLD_RULE."""
    return [dict(h, out=thresholds.evaluate(conn, metric, h["value"], h["glucose_context"]) in thresholds.FLAGGED) for h in reversed(list(history))]


def weeks(history) -> int:
    """How many weeks the readings cover, for the title of the chart."""
    days = [datetime.strptime(h["measured_at"][:10], "%Y-%m-%d") for h in history]
    return max(1, -(-(max(days) - min(days)).days // 7)) if days else 1


def events(rows: list[dict], me) -> list[dict]:
    """Notifications: one line per case — passed or given to him, or closed; `new` still waits for him. Nothing is stored
    and there is no read state (DM-32)."""
    out = [dict(r, at=r["closed_at"] if r["kind"] == DONE and r["closed_at"] else r["moved_at"], new=r["kind"] in WAITING,
                mine=r["closed_by"] == me["staff_id"]) for r in rows]
    return sorted(out, key=lambda e: e["at"], reverse=True)


def reminder_words(r: dict, row: dict) -> dict:
    """The sentences of one reminder (FR-047, BR-029), from who passed the case on. {time}, {t} and {n} are filled on the page."""
    began, body, after = (("Nurse passed it on", "The nurse passed the case to you at {time}; after {t} no guidance was sent to the mother.", "{n} min after the nurse passed it on")
                          if row["by_role"] == "Nurse" else
                          ("Given to you", "The case was given to you at {time}; after {t} the mother has no answer yet.", "{n} min after it was given to you"))
    return {"mother": row["mother"], "user_id": row["user_id"], "week": row["week"], "source": row["case_source"], "problem": nurse_view.problem(row),
            "start_iso": r["start"].strftime("%Y-%m-%dT%H:%M:%S"), "began": began, "body": body, "after": after}


def moved_up(rows: list[dict]) -> list[dict]:
    """BR-028: his urgent cases that went to the head nurse because he did not answer in time — one pop-up each."""
    return [r for r in rows if r["kind"] == REPLY and r["late"] and r["level"] == queue.URGENT]


def filtered(rows: list[dict], at: datetime, source: str = "", level: str = "", days: int = 1) -> list[dict]:
    """The filters of the case list. "Day" is the day a closed case was closed: a case that is not closed always stays in."""
    first = (at.date() - timedelta(days=days - 1)).isoformat() if days else ""
    return [r for r in rows if (not source or r["case_source"] == source) and (not level or r["level"] == level)
            and (r["kind"] != DONE or (r["closed_at"] or r["moved_at"])[:10] >= first)]


def given_name(name: str | None) -> str:
    """The given name, as staff call each other in a list ("nurse Hạnh"); the case page and the notices show it whole."""
    return (ui.display_name(name).split() or [""])[-1]
