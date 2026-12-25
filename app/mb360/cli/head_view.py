"""The screens of the head nurse, after the team's design canvas "Ref UI Điều dưỡng trưởng (bản ghép)" of 22/12/2026
(D-183, proposed): "Assign cases", "Ward overview", "Case list", Notifications and Measures.

Read only, as `nurse_view`: every case, limit and move comes from `queue`, `assign`, `roster` and `kpi` as they stand, and
every number of minutes from RESPONSE_RULE (BR-017). This module only groups them and puts them into words; no rule,
limit, right or stored value is decided here."""
import sqlite3
from datetime import datetime, timedelta

from .. import kpi
from . import actions, assign, dashboard, duty, nurse_view, queue
from . import roster as rostering

DB_TIME = "%Y-%m-%d %H:%M"
ESCALATED, RESOLVED = "Escalated to doctor", "Resolved"
DOCTOR_LATE, FREE = "doctor_late", "free"
LEVELS = (queue.URGENT, queue.HIGH, queue.ROUTINE)
PAGE_ROWS = 20           # look only: the case list shows so many rows, "Show more" adds as many
EVENT_ROWS = 60          # look only: the notifications of the ward, newest first
SOON_ROWS = 8            # look only: the overview lists so many cases close to their limit


def _between(start: datetime, end: datetime) -> int:
    return max(0, int((end - start).total_seconds() // 60))


# ---------------------------------------------------------------- the cases that wait for her

def _story(conn: sqlite3.Connection, r: dict, at: datetime, rules: dict) -> dict:
    """Who let the case run late, for how long that person had it, how many reminders fell due meanwhile (BR-029) and how
    long ago the limit passed. The words are the template's; the facts are CASE_ASSIGNMENT rows and RESPONSE_RULE."""
    rule = rules.get(r["level"]) or {"take_within_min": 1, "act_within_min": 1}
    take, act = rule["take_within_min"], rule["act_within_min"]
    if r["claimed_by"] is None and r["why"] != DOCTOR_LATE:
        return {"who": None, "doctor": False, "held": None, "accepted": False, "reminded": 0,
                "over": max(0, (r["waiting"] or 0) - take) if r["mark"] else None}
    found = assign.rows(conn, r["case_id"])

    def shown(minutes: int) -> int:
        return max(0, min(minutes // take, -(-act // take) - 1))

    if r["why"] == DOCTOR_LATE:
        i = max(k for k, x in enumerate(found) if x["reason"] == assign.DOCTOR_OVERDUE)
        moved, esc = assign._time(found[i]["assigned_at"]), assign._escalated_at(conn, r["case_id"])
        given = [assign._time(x["assigned_at"]) for x in found[:i] if x["reason"] in assign.GIVE_TO]
        start = max([t for t in given if esc is None or t >= esc] or [esc or moved])
        held = _between(start, moved)
        return {"who": r["previous"], "doctor": True, "held": held, "accepted": True, "reminded": shown(held), "over": _between(moved, at)}
    if r["why"] == "back":
        i = len(found) - 1
        moved = assign._time(found[i]["assigned_at"])
        k = next((k for k in range(i - 1, -1, -1) if found[k]["staff_id"] and found[k]["staff_id"] != r["claimed_by"]), None)
        if k is None:
            return {"who": None, "doctor": False, "held": None, "accepted": False, "reminded": 0, "over": _between(moved, at)}
        before = found[k]
        mark = assign._anchor(found[:i], r["level"] == queue.URGENT)
        anchor = nurse_view.minutes(r["created_at"], moved) if mark is None else _between(assign._time(found[mark]["assigned_at"]), moved)
        took = before["acknowledged_at"] is not None
        return {"who": before["name"], "doctor": bool(before["reason"] in assign.DOCTOR_STEPS), "held": _between(assign._time(before["assigned_at"]), moved),
                "accepted": took, "reminded": shown(anchor) if took else 0, "over": _between(moved, at)}
    held = nurse_view.minutes(r["claimed_at"], at)
    return {"who": r["owner"], "doctor": False, "held": held, "accepted": r["acknowledged"],
            "reminded": shown(held) if r["acknowledged"] else 0, "over": max(0, held - (act if r["acknowledged"] else take))}


def needs(conn: sqlite3.Connection, staff_id: str, at: datetime) -> list[dict]:
    """The cases of `queue.needs_head` (FR-030, FR-046), urgent first, with their story and the time left before the system
    gives them on. `late`: past a limit — a free case still inside its take limit waits for a nurse but is not late."""
    rules = duty.rules(conn)
    rows = queue.with_limits(conn, queue.needs_head(conn, staff_id, at, nurses=False), at)
    for r in rows:
        r.update(story=_story(conn, r, at, rules), late=r["why"] != FREE or r["mark"] is not None)
        r["system_in"] = r["left"] if r["why"] in ("back", DOCTOR_LATE) else None
    return rows


def groups(rows: list[dict]) -> dict[str, list[dict]]:
    """"Assign cases" in three groups: a nurse let it run late, a doctor did not answer in time, nobody has it."""
    return {"nurse": [r for r in rows if r["why"] not in (DOCTOR_LATE, FREE)],
            "doctor": [r for r in rows if r["why"] == DOCTOR_LATE], "free": [r for r in rows if r["why"] == FREE]}


def waiting_to_accept(conn: sqlite3.Connection, staff_id: str, at: datetime) -> list[dict]:
    """The open cases she gave to a nurse who has not accepted them yet, and the time the nurse has left (BR-024)."""
    out = []
    for r in queue.with_limits(conn, queue.list_cases(conn), at):
        if r["status"] not in queue.OPEN or r["acknowledged"] or not r["claimed_by"] or r["claimed_by"] == staff_id:
            continue
        last = assign.latest(conn, r["case_id"])
        if last is not None and last["reason"] == assign.HEAD_NURSE and last["assigned_by"] == staff_id:
            out.append(dict(r, given_at=last["assigned_at"]))
    return sorted(out, key=lambda r: r["given_at"], reverse=True)


def picker(conn: sqlite3.Connection, staff_id: str, case_id: str, at: datetime) -> dict | None:
    """The box "Who gets this case?": every nurse present (FR-036), the suggested one first — the mother's nurse, else the
    least loaded; never the head nurse herself or the nurse the case came from — and those who cannot be given a case
    now. None when the case cannot be given to a nurse any more. She still chooses (BR-015)."""
    row = queue.find(conn, case_id)
    if row is None or row["status"] not in queue.OPEN:
        return None
    found = assign.rows(conn, case_id)
    before = next((x for x in reversed(found) if x["staff_id"] and x["staff_id"] != row["claimed_by"]), None) \
        if row["claimed_by"] == staff_id else None
    nurses = queue.workload(conn, row)
    skip = {row["claimed_by"], staff_id, before["staff_id"] if before else None}
    pick = next((n for n in nurses if n["staff_id"] not in skip), None)
    for n in nurses:
        n["is_pick"] = pick is not None and n["staff_id"] == pick["staff_id"]
        n["holds_it"] = n["staff_id"] == row["claimed_by"]
        n["let_late"] = before is not None and n["staff_id"] == before["staff_id"]
    nurses.sort(key=lambda n: (not n["is_pick"], n["staff_id"] == staff_id, n["holds_it"] or n["let_late"]))
    chosen = pick or next((n for n in nurses if not n["holds_it"]), None)
    return {"case": row, "nurses": nurses, "chosen": chosen["staff_id"] if chosen else None, "cannot": cannot(rostering.now(conn, at))}


def cannot(panel: dict) -> list[dict]:
    return [n for n in panel["nurses"] if n["state"] in (rostering.AWAY, rostering.NOT_STARTED)]


# ---------------------------------------------------------------- the ward: every case, who has it, how it stands

def ward(conn: sqlite3.Connection, staff_id: str, at: datetime, need: list[dict] | None = None) -> list[dict]:
    """Every case with its running limit and steps. `over`: minutes past its limit when it is one of `needs` that is late;
    `soon`: no more than `take_within_min` left (the amber of BR-029's bar); `holder_id`, `holder`: who has it now."""
    late = {r["case_id"]: r for r in (needs(conn, staff_id, at) if need is None else need) if r["late"]}
    rows = nurse_view.with_steps(conn, queue.with_limits(conn, queue.list_cases(conn), at), at)
    doctors = dict(conn.execute("SELECT case_id, assigned_doctor_id FROM CARE_CASE WHERE status = ?", (ESCALATED,)).fetchall())
    for r in rows:
        mine = late.get(r["case_id"])
        r["late"], r["over"] = mine is not None, mine["story"]["over"] if mine else None
        if mine is None and r["status"] != RESOLVED and r["left"] is not None and r["left"] <= 0:      # due, not moved yet
            r["late"], r["over"] = True, -r["left"]
        r["soon"] = not r["late"] and r["bar"] == "soon" and r["status"] != RESOLVED
        r["holder_id"] = doctors.get(r["case_id"]) if r["status"] == ESCALATED else r["claimed_by"]
        r["holder"] = r["doctor_name"] if r["status"] == ESCALATED else r["owner"]
    return rows


TABS = (("Open", lambda r: r["status"] != RESOLVED), ("Overdue", lambda r: r["late"]), ("Due soon", lambda r: r["soon"]),
        ("With nurses", lambda r: r["status"] in queue.OPEN), (ESCALATED, lambda r: r["status"] == ESCALATED),
        (RESOLVED, lambda r: r["status"] == RESOLVED))
OLDER = {"All": lambda r: True, "To handle": lambda r: r["status"] in queue.OPEN,      # addresses other pages still use
         "Not viewed": lambda r: r["status"] == "Not viewed", "Viewed": lambda r: r["status"] == "Viewed"}
SCOPES = ((queue.EVERYONE, "Whole ward"), (queue.OWN, "Only mine"), (queue.FREE, "Nobody has taken"))


def in_scope(rows: list[dict], scope: str, staff_id: str) -> list[dict]:
    if scope == queue.OWN:
        return [r for r in rows if r["holder_id"] == staff_id]
    if scope == queue.FREE:
        return [r for r in rows if r["claimed_by"] is None and r["status"] in queue.OPEN]
    if scope == queue.MINE:
        return [r for r in rows if r["claimed_by"] in (None, staff_id)]
    return rows


def handled_in_time(conn: sqlite3.Connection, rows: list[dict]) -> int:
    """Of these cases, how many were first handled — a response to the mother, the escalation or the closing — within
    `act_within_min` of their level after they were created (BR-017)."""
    rules = duty.rules(conn)
    first = dict(conn.execute("SELECT case_id, MIN(sent_at) FROM STAFF_RESPONSE GROUP BY case_id").fetchall())
    moved = dict(conn.execute("SELECT case_id, MIN(changed_at) FROM CASE_STATUS_HISTORY WHERE status IN (?, ?) GROUP BY case_id",
                              (ESCALATED, RESOLVED)).fetchall())
    n = 0
    for r in rows:
        times = [t for t in (first.get(r["case_id"]), moved.get(r["case_id"])) if t]
        rule = rules.get(r["level"])
        n += bool(times and rule and nurse_view.minutes(r["created_at"], assign._time(min(times))) <= rule["act_within_min"])
    return n


def people(conn: sqlite3.Connection, staff_id: str, rows: list[dict], panel: dict) -> list[dict]:
    """"Who holds how many cases": the nurses on shift, the doctor on duty, and anyone else who holds an open case; those
    with late cases first, then by the longest wait."""
    states = {n["staff_id"]: n for n in panel["nurses"]}
    held: dict[str, list] = {sid: [] for sid in states}
    if panel["doctor"]:
        held[panel["doctor"]["staff_id"]] = []
    for r in rows:
        if r["status"] != RESOLVED and r["holder_id"]:
            held.setdefault(r["holder_id"], []).append(r)
    out = []
    for sid, cases in held.items():
        s = conn.execute("SELECT staff_id, full_name, role, is_head_nurse FROM STAFF WHERE staff_id = ?", (sid,)).fetchone()
        waits = [r["waiting"] for r in cases if r["waiting"] is not None]
        out.append({**dict(s), "live": states.get(sid), "me": sid == staff_id, "on_duty": bool(panel["doctor"] and panel["doctor"]["staff_id"] == sid),
                    "backup": bool(panel["backup"] and panel["backup"]["staff_id"] == sid), "total": len(cases),
                    "urgent": sum(r["level"] == queue.URGENT for r in cases), "high": sum(r["level"] == queue.HIGH for r in cases),
                    "routine": sum(r["level"] == queue.ROUTINE for r in cases), "late": sum(r["late"] for r in cases),
                    "longest": max(waits) if waits else None})
    top = max([10] + [p["total"] for p in out])
    for p in out:
        p["top"] = top
    return sorted(out, key=lambda p: (not p["late"], -(p["longest"] or -1), p["full_name"]))


def overview(conn: sqlite3.Connection, staff_id: str, at: datetime, need: list[dict]) -> dict:
    rows, panel = ward(conn, staff_id, at, need), rostering.now(conn, at)
    late = [r for r in rows if r["late"]]
    soon = sorted((r for r in rows if r["soon"]), key=lambda r: r["left"])
    doctor = [r for r in rows if r["status"] == ESCALATED]
    done = nurse_view.closed_today(rows, at)
    return {"open": sum(r["status"] != RESOLVED for r in rows), "late": len(late), "late_urgent": sum(r["level"] == queue.URGENT for r in late),
            "soon": soon, "soon_rows": SOON_ROWS, "doctor": len(doctor), "doctor_late": sum(r["late"] for r in doctor),
            "done": len(done), "done_in_time": handled_in_time(conn, done), "people": people(conn, staff_id, rows, panel),
            "free": sum(r["why"] == FREE for r in need)}


def holders(rows: list[dict]) -> list[tuple[str, str, bool]]:
    """The "Held by" filter: everyone who holds an open case, by name; the last value says the person is a doctor."""
    found = {r["holder_id"]: (r["holder_id"], r["holder"], r["status"] == ESCALATED) for r in rows if r["holder_id"] and r["holder"] and r["status"] != RESOLVED}
    return sorted(found.values(), key=lambda x: (x[2], x[1]))


# ---------------------------------------------------------------- Notifications (FR-047)

NEED, NEW, GAVE, ANSWERED, CLOSED = "need", "new", "gave", "answered", "closed"


def events(conn: sqlite3.Connection, staff_id: str, at: datetime, need: list[dict]) -> list[dict]:
    """What needs her and what was done on the ward, newest first: the cases of `needs`; a case given to her that she has not
    accepted; the cases she gave to a nurse; a doctor's answer; a closed case (yesterday and today). Read from CASE_ASSIGNMENT,
    STAFF_RESPONSE and CASE_STATUS_HISTORY; nothing is stored and there is no read state (DM-32): `todo` lasts as long as
    the case waits for her."""
    cards = {r["case_id"]: r for r in queue.list_cases(conn)}
    out = []
    for r in need:
        when = at - timedelta(minutes=r["story"]["over"] or 0)
        out.append(dict(r, kind=NEED, at=when.strftime(DB_TIME) if r["late"] else r["submitted_at"], todo=True))
    waiting = {r["case_id"] for r in need}
    first = (at - timedelta(days=1)).strftime("%Y-%m-%d")
    for r in cards.values():
        if r["case_id"] not in waiting and r["claimed_by"] == staff_id and r["status"] in queue.OPEN and not r["acknowledged"]:
            out.append(dict(r, kind=NEW, at=r["claimed_at"], todo=True))
    names = dict(conn.execute("SELECT staff_id, full_name FROM STAFF").fetchall())
    for a in conn.execute("SELECT * FROM CASE_ASSIGNMENT WHERE assigned_by = ? AND staff_id IS NOT NULL AND assigned_at >= ?", (staff_id, first)):
        if a["staff_id"] != staff_id:
            out.append(dict(cards[a["case_id"]], kind=GAVE, at=a["assigned_at"], to=names[a["staff_id"]], accepted=a["acknowledged_at"] is not None,
                            to_doctor=a["reason"] != assign.HEAD_NURSE, todo=False))
    for a in conn.execute("SELECT case_id, sent_at, responder_id FROM STAFF_RESPONSE WHERE responder_role = 'Doctor' AND sent_at >= ?", (first,)):
        out.append(dict(cards[a["case_id"]], kind=ANSWERED, at=a["sent_at"], by=names.get(a["responder_id"]), todo=False))
    for h in conn.execute("SELECT case_id, changed_at, changed_by, role FROM CASE_STATUS_HISTORY WHERE status = ? AND changed_at >= ?", (RESOLVED, first)):
        if h["changed_by"] and h["changed_by"] in names:
            out.append(dict(cards[h["case_id"]], kind=CLOSED, at=h["changed_at"], by=names[h["changed_by"]], by_me=h["changed_by"] == staff_id,
                            by_doctor=h["role"] == "Doctor", todo=False))
    out.sort(key=lambda e: e["at"], reverse=True)
    return out[:EVENT_ROWS]


# ---------------------------------------------------------------- Measures

def _window(rows: list[dict], start: str | None, end: str | None) -> list[dict]:
    return [r for r in rows if (start is None or r["created_at"] >= start) and (end is None or r["created_at"] < end)]


def _delta(now, before):
    return None if now is None or before is None else round(now - before)


def _points(values: list[int], top: int) -> list[tuple[float, float]]:
    n = max(1, len(values) - 1)
    return [(round(34 + i * 590 / n, 1), round(236 - v * 222 / top, 1)) for i, v in enumerate(values)]


def _chart(rows: list[dict], before: list[dict], days: list, span: int) -> dict:
    """One line of the chart: cases per step of `span` days, this period and the one before, on a 640 × 262 drawing."""
    def count(found, first):
        out = [0] * len(days)
        for r in found:
            i = (datetime.strptime(r["created_at"][:10], "%Y-%m-%d").date() - first).days // span
            if 0 <= i < len(out):
                out[i] += 1
        return out
    values = count(rows, days[0])
    past = count(before, days[0] - timedelta(days=len(days))) if before is not None else None
    peak = max(values + (past or []) + [1])
    step = next(s for s in (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 10 ** 6) if s * 6 >= peak)
    top = step * max(1, -(-peak // step))
    pts, old = _points(values, top), _points(past, top) if past is not None else []
    wide = 590 / max(1, len(values) - 1)
    return {"total": sum(values), "past_total": sum(past) if past is not None else None,
            "line": " ".join(f"{x},{y}" for x, y in pts), "past_line": " ".join(f"{x},{y}" for x, y in old),
            "grid": [(round(236 - v * 222 / top, 1), v) for v in range(0, top + 1, step)],
            "marks": [{"x": x, "y": y, "n": values[i], "old_y": old[i][1] if old else None, "old": past[i] if past is not None else None, "day": days[i],
                       "left": round(max(0, x - wide / 2), 1), "w": round(wide, 1), "tip": round(min(max(x - 62, 4), 500), 1)} for i, (x, y) in enumerate(pts)]}


def measures(conn: sqlite3.Connection, at: datetime, days: int) -> dict:
    """The page "Measures" (D-113) as the design lays it out: the figures of `kpi.measure`, the same figures for the period
    just before where the data has a date for them, the cases per day, and one row per level."""
    m = kpi.measure(conn, at, days)
    since = (at - timedelta(days=days)).strftime(DB_TIME) if days else None
    start = (at - timedelta(days=2 * days)).strftime(DB_TIME) if days else None
    everything = dashboard.cases(conn, at)
    levels = {r["case_id"]: r["level"] for r in queue.list_cases(conn)}
    rows, before = _window(everything, since, None), _window(everything, start, since) if days else None
    then = at - timedelta(days=days) if days else None
    past = {"care": kpi.care(conn, at, 2 * days, until=since), "chatbot": kpi.chatbot(conn, at, 2 * days, until=since)} if days else None
    rules = duty.rules(conn)
    first = dict(conn.execute("SELECT case_id, MIN(sent_at) FROM STAFF_RESPONSE GROUP BY case_id").fetchall())
    by_level = []
    for level in LEVELS:
        mine, rule = [r for r in rows if levels.get(r["case_id"]) == level], rules.get(level)
        waited = [nurse_view.minutes(r["created_at"], assign._time(first[r["case_id"]])) for r in mine if r["case_id"] in first]
        silent = [r for r in mine if r["case_id"] not in first and r["status"] != RESOLVED and rule and nurse_view.minutes(r["created_at"], at) > rule["act_within_min"]]
        taken = m["care"]["taken_by_level"][level]
        old = past["care"]["taken_by_level"][level] if past else None
        by_level.append({"level": level, "rule": rule, "n": len(mine), "taken": taken, "typical": kpi.percentile(waited, 50),
                         "late": sum(w > rule["act_within_min"] for w in waited) + len(silent) if rule else 0,
                         "delta": _delta(taken["pct"], old["pct"]) if old else None})
    today = at.date()
    oldest = min([datetime.strptime(r["created_at"][:10], "%Y-%m-%d").date() for r in rows] or [today])
    shown = days or max(7, (today - oldest).days + 1)
    span = 1 if shown <= 45 else -(-shown // 40)
    n = -(-shown // span)
    steps = [today - timedelta(days=(n - 1 - i) * span + span - 1) for i in range(n)]
    chart = {key: _chart([r for r in rows if not key or r["case_source"] == key],
                         [r for r in before if not key or r["case_source"] == key] if before is not None and span == 1 else None, steps, span)
             for key in ("", *dashboard.SOURCES)}
    agreed_now = m["mothers"]["agreed"]
    agreed_then = conn.execute("SELECT COUNT(DISTINCT user_id) FROM CONSENT_RECORD WHERE accepted_at < ?", (since,)).fetchone()[0] if since else None
    accounts = m["mothers"]["accounts"]
    b = m["chatbot"]
    own = sum(b["by_intent"].get(k, 0) for k in ("general", "lookup", "small_talk", "hospital_info"))
    return {**m, "chart": chart, "from": steps[0], "to": today, "every": max(1, -(-n // 9)), "levels": by_level, "then": then,
            "agreed_pct": kpi.share(agreed_now, accounts), "agreed_new": agreed_now - agreed_then if agreed_then is not None else None,
            "own": own, "asked_nurse": b["by_intent"].get("needs_nurse", 0), "declined": b["by_intent"].get("out_of_scope", 0),
            "where": {"done": sum(r["status"] == RESOLVED for r in rows), "doctor": sum(r["status"] == ESCALATED for r in rows),
                      "nurse": sum(r["status"] in queue.OPEN for r in rows)},
            "delta_above": _delta(m["care"]["above_within_target_pct"], past["care"]["above_within_target_pct"]) if past else None,
            "delta_answered": _delta(b["answered_pct"], past["chatbot"]["answered_pct"]) if past else None}
