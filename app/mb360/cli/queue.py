"""S-061 / S-061D "Cases to handle": CLI FR-002, FR-020, FR-027, BR-007; doctor badge (ALR FR-009, DM-32 — derived, not stored).

One list for both roles (D-103, D-107); the role views differ only in the order and the columns:
the nurse's "Priority" order and "Waiting" column (S-061 SR-006, D-104), the doctor's "Responsible
doctor" column with the "Covering" tag (S-061D #14, BR-010). Nothing here is stored.
"""
import sqlite3
from ..bot.chat import danger_of
from datetime import date, datetime

from ..alr import thresholds
from ..alr.reports import gestational_week
from ..clock import now
from . import actions, assign, duty

SYMPTOM_LABELS = {
    "Waters breaking or fluid leakage": "Waters breaking / fluid leakage",
    "Severe headache, dizziness or blurred vision": "Severe headache / dizziness / blurred vision",
}


# The symptoms of a report in one column, so a list of cases needs no query for each case
_SYMPTOMS = "(SELECT group_concat(y.symptom, '|') FROM REPORT_SYMPTOM y WHERE y.report_id = r.report_id) AS symptoms"


def _signs(conn: sqlite3.Connection, row) -> dict:
    """What decides a case's level (BR-016): its label, severe range, chatbot danger flag and symptoms."""
    from .dashboard import ALARM_SYMPTOMS     # local import: dashboard imports this module
    measured = row["case_source"] != "Chatbot" and row["value"] is not None
    label = thresholds.evaluate(conn, row["metric"], row["value"], row["glucose_context"]) if measured else thresholds.NOT_ASSESSED
    severe = measured and thresholds.severe(conn, row["metric"], row["value"], row["glucose_context"])   # D-123: counts as an alarm
    danger = row["case_source"] == "Chatbot" and danger_of(row)       # D-101: the bot's danger flag
    symptoms = set(row["symptoms"].split("|")) if row["symptoms"] else set()
    return {"label": label, "severe": severe, "danger": danger, "symptoms": symptoms,
            "alarm": bool(ALARM_SYMPTOMS & symptoms) or danger or severe}     # same test as the dashboard flag "Alarm symptoms" (PRD M3, D-73)


def level(conn: sqlite3.Connection, case_id: str) -> str | None:
    """The level of one case, without the rest of its list row (`find`): asked for several times per case and page."""
    row = conn.execute(f"""SELECT c.case_source, r.metric, h.value, h.glucose_context, m.text, m.is_risk, m.parsed_intent, {_SYMPTOMS}
                          FROM CARE_CASE c JOIN USER_ACCOUNT u ON u.user_id = c.user_id
                          LEFT JOIN METRIC_REPORT r ON r.report_id = c.metric_report_id
                          LEFT JOIN HEALTH_METRIC_RECORD h ON h.record_id = r.health_metric_record_id
                          LEFT JOIN CHAT_MESSAGE m ON m.message_id = c.chat_message_id WHERE c.case_id = ?""", (case_id,)).fetchone()
    return level_of(_signs(conn, row)) if row else None


def symptom_text(conn: sqlite3.Connection, report_id: str) -> str:
    rows = conn.execute("SELECT symptom FROM REPORT_SYMPTOM WHERE report_id = ? ORDER BY symptom", (report_id,))
    return ", ".join(SYMPTOM_LABELS.get(r[0], r[0]) for r in rows)


PRIORITY, NEWEST = "Priority", "Newest"
DUE = "Due soonest"          # D-171 (proposed, research R4): the case closest to its limit first
DB_TIME = "%Y-%m-%d %H:%M"


def waiting_minutes(submitted_at: str, status: str, at: datetime) -> int | None:
    """S-061 #13A: time from submission to now for a case not "Resolved"; None ("—") once it is resolved. No limit, no colour (D-85)."""
    if status == "Resolved":
        return None
    return max(0, int((at - datetime.strptime(submitted_at[:16], DB_TIME)).total_seconds() // 60))


def priority_rank(row: dict) -> int:
    """S-061 SR-006 (D-104; D-122 proposed, QA BUG-30): 0 = an alarm symptom (PRD M3, D-73) or the chatbot's danger
    flag (D-101) or a severe-range value (D-123) on a case not yet resolved; 1 = "Above threshold" or "Below threshold"
    (THRESHOLD_RULE, D-123) and still "Not viewed"; 2 = the rest."""
    if row["alarm"] and row["status"] != "Resolved":
        return 0
    if row["label"] in thresholds.FLAGGED and row["status"] == "Not viewed":
        return 1
    return 2


URGENT, HIGH, ROUTINE = "Urgent", "High", "Routine"


def level_of(row: dict) -> str:
    """BR-016 (D-125, proposed): three levels the whole clinical web shows the same way — "Urgent" (an alarm symptom,
    the chatbot's danger flag or a severe-range value), "High" (above / below threshold, not yet handled), "Routine"."""
    if row["alarm"]:
        return URGENT
    return HIGH if row["label"] in thresholds.FLAGGED else ROUTINE


def sort_cases(rows: list[dict], order: str) -> list[dict]:
    """"Newest": by submission time, newest first. "Priority": alarm symptoms and chatbot danger flags first, then
    above-threshold cases not yet viewed, then every other case; within each group the longest wait first;
    resolved cases (no waiting time) last. "Due soonest" (D-171, proposed): by the end of the limit running on the case
    (`with_limits`), late first, cases with no limit last, then as "Priority"."""
    rows = sorted(rows, key=lambda r: r["submitted_at"], reverse=True)
    if order in (PRIORITY, DUE):
        rows.sort(key=lambda r: (priority_rank(r), r["waiting"] is None, -(r["waiting"] or 0)))
    if order == DUE:
        rows.sort(key=lambda r: (r.get("due") is None, r.get("due") or datetime.min))
    return rows


def parse_time(text: str) -> datetime:
    return datetime.strptime(text[:16], DB_TIME)


def with_limits(conn: sqlite3.Connection, rows: list[dict], at: datetime) -> list[dict]:
    """D-171 (proposed, research R4, R5; BR-029): for each row, the limit running on it now — `due`, minutes `left`
    (negative once late), the `bar` ("ok"; "soon" once no more than `take_within_min` is left; "late") and its width,
    and how many reminders were shown; for an escalated case, the doctor who has it or that it waits for the head
    nurse (BR-028). Every number from RESPONSE_RULE."""
    for r in rows:
        found = assign.limit(conn, r["case_id"], at)
        r["due"] = r["left"] = r["reminded"] = None
        r["limit_kind"] = found["kind"] if found is not None else None      # D-182: "take", "act" or "doctor"
        r["bar"], r["pct"] = None, 0
        if found is not None:
            left = int((found["due"] - at).total_seconds() // 60)
            total = max(1, int((found["due"] - found["start"]).total_seconds() // 60))
            r["due"], r["left"] = found["due"], left
            r["bar"] = "late" if left <= 0 else "soon" if left <= found["every"] else "ok"
            r["pct"] = 100 if left <= 0 else max(4, min(100, round(left * 100 / total)))
            if found["kind"] in ("act", "doctor"):
                r["reminded"] = assign._reminder(found, at)["shown"]
        r["waits_head"], r["doctor_name"] = False, None
        if r["status"] == "Escalated to doctor":
            case = conn.execute("SELECT * FROM CARE_CASE WHERE case_id = ?", (r["case_id"],)).fetchone()
            r["waits_head"] = assign.waiting_for_head(conn, case)
            doc = conn.execute("SELECT full_name FROM STAFF WHERE staff_id = ?", (case["assigned_doctor_id"],)).fetchone() \
                if case["assigned_doctor_id"] else None
            r["doctor_name"] = doc["full_name"] if doc else None
    return rows


def responsible(conn: sqlite3.Connection, user_id: str, today: date) -> dict | None:
    """FR-027: the mother's responsible doctor (active Patient Assignment, D-68) and his availability."""
    doctor_id = actions.responsible_doctor(conn, user_id, today)
    if doctor_id is None:
        return None
    row = conn.execute("SELECT staff_id, full_name, availability FROM STAFF WHERE staff_id = ?", (doctor_id,)).fetchone()
    return {"staff_id": row["staff_id"], "name": row["full_name"], "availability": row["availability"]}


MINE, EVERYONE = "mine", "all"     # BR-014 (D-125, proposed): a nurse's list hides the cases another nurse has taken
OWN, FREE = "own", "free"          # D-134 (proposed): the list's tabs "Only mine" and "Nobody has taken"


def list_cases(conn: sqlite3.Connection, status: str | None = None, viewer: str | None = None,
               order: str = NEWEST, scope: str = EVERYONE, only: str | None = None) -> list[dict]:
    """`viewer` applies BR-010 (D-96, proposed); left out, nothing is filtered. `order`: "Newest" or "Priority" (D-104).
    `scope` "mine" (BR-014, D-125): leave out the cases another nurse holds — the nurse sees hers and the free ones.
    `only`: one case. D-167 (proposed): the holder is the nurse the case is assigned to (CARE_CASE.claimed_by, kept in
    step with CASE_ASSIGNMENT by `assign`); `acknowledged` says whether she accepted it (BR-024)."""
    rows = conn.execute(
        f"""SELECT c.case_id, c.status, c.case_source, c.created_at, c.user_id, c.assigned_doctor_id, u.full_name, u.record_code, p.edd,
                  r.report_id, r.metric, r.submitted_at, h.value, h.unit, h.glucose_context, m.text AS question,
                  m.text, m.is_risk, m.parsed_intent, c.claimed_by, c.claimed_at, o.full_name AS owner, {_SYMPTOMS},
                  (SELECT MAX(sr.sent_at) FROM STAFF_RESPONSE sr WHERE sr.case_id = c.case_id) AS answered_at,
                  (SELECT a.acknowledged_at FROM CASE_ASSIGNMENT a WHERE a.case_id = c.case_id
                   ORDER BY a.assigned_at DESC, a.rowid DESC LIMIT 1) AS ack,
                  (SELECT a.reason FROM CASE_ASSIGNMENT a WHERE a.case_id = c.case_id
                   ORDER BY a.assigned_at DESC, a.rowid DESC LIMIT 1) AS last_reason,
                  (SELECT s.full_name FROM CASE_ASSIGNMENT a JOIN STAFF s ON s.staff_id = a.staff_id WHERE a.case_id = c.case_id
                   ORDER BY a.assigned_at DESC, a.rowid DESC LIMIT 1) AS last_nurse
           FROM CARE_CASE c
           LEFT JOIN STAFF o ON o.staff_id = c.claimed_by
           JOIN USER_ACCOUNT u ON u.user_id = c.user_id
           LEFT JOIN PREGNANCY_PROFILE p ON p.user_id = c.user_id
           LEFT JOIN METRIC_REPORT r ON r.report_id = c.metric_report_id
           LEFT JOIN HEALTH_METRIC_RECORD h ON h.record_id = r.health_metric_record_id
           LEFT JOIN CHAT_MESSAGE m ON m.message_id = c.chat_message_id
           WHERE (? IS NULL OR c.status = ?) AND (? IS NULL OR c.case_id = ?)""",
        (status, status, only, only),
    ).fetchall()
    at = now()
    today = at.date()
    mine = actions.visible_users(conn, viewer, today) if viewer else None
    me = conn.execute("SELECT staff_id, role, on_duty, availability FROM STAFF WHERE staff_id = ?", (viewer,)).fetchone() if viewer else None
    covers = me is not None and me["role"] == "Doctor" and me["on_duty"] == 1
    offers = set(assign.offered_to(conn, viewer, at)) if me is not None and me["role"] == "Nurse" else set()      # D-203
    result = []
    for row in rows:
        held = row["claimed_by"]                                          # D-167: the nurse it is assigned to (BR-023)
        if scope == MINE and held not in (None, viewer) and row["case_id"] not in offers:                                                       # BR-014
            continue
        if (scope == OWN and held != viewer) or (scope == FREE and (held is not None or row["status"] not in ("Not viewed", "Viewed"))):   # D-134
            continue
        signs = _signs(conn, row)
        if row["case_source"] == "Chatbot":
            content, value = row["question"], None
        elif row["value"] is None:     # symptom report
            content, value = ", ".join(SYMPTOM_LABELS.get(s, s) for s in sorted(signs["symptoms"])), None
        else:
            content = row["metric"]
            value = f"{row['value']} {row['unit']}" if row["unit"] else row["value"]
        result.append({
            "case_id": row["case_id"], "mother": row["full_name"], "status": row["status"],
            "week": gestational_week(date.fromisoformat(row["edd"]), today) if row["edd"] else None,
            "case_source": row["case_source"], "content": content, "value": value, "label": signs["label"],
            "submitted_at": row["submitted_at"] or row["created_at"],
            "danger": signs["danger"], "severe": signs["severe"], "alarm": signs["alarm"],
            "waiting": waiting_minutes(row["submitted_at"] or row["created_at"], row["status"], at),
            "overdue": row["status"] != "Resolved" and actions.unanswered(row["answered_at"], row["created_at"], at),   # D-122
            "claimed_by": held, "owner": row["owner"] if held else None,                                        # BR-014
            "claimed_at": row["claimed_at"] if held else None, "assigned_doctor_id": row["assigned_doctor_id"], "user_id": row["user_id"], "created_at": row["created_at"],
            # BR-024 (D-167): the current assignment is accepted; a case from before D-167 (no row) once viewed
            "acknowledged": row["ack"] is not None if row["last_reason"] else row["status"] != "Not viewed",
            # BR-025: her shift ended while nobody was present to take her case over
            "left_by": row["last_nurse"] if not held and row["last_reason"] == "Shift end" and row["status"] in ("Not viewed", "Viewed") else None,
            "offered": row["case_id"] in offers,       # D-203: an Urgent case another nurse was given and nobody accepted yet
            "last_reason": row["last_reason"],                                # D-169: a doctor step names the doctor
            # D-182 (proposed): the nurse's list shows the record code, and the symptoms sent with a measured value
            "record_code": row["record_code"],
            "with_symptoms": "" if value is None else ", ".join(SYMPTOM_LABELS.get(s, s) for s in sorted(signs["symptoms"] - {"No symptoms"})),
        })
        result[-1]["level"] = level_of(result[-1])
        if mine is not None and row["user_id"] not in mine and not waits_for(conn, row["case_id"], viewer, at) and not (
                can_take_over(conn, result[-1], me, at)):                                                    # BR-010, BR-020
            result.pop()
            continue
        if me is not None and me["role"] == "Doctor":      # S-061D #14: whose mother, and is he here
            doc = responsible(conn, row["user_id"], today)
            result[-1]["responsible"] = doc
            result[-1]["covering"] = covers and doc is not None and doc["availability"] == "Away" and doc["staff_id"] != viewer
    return sort_cases(result, order)


def waits_for(conn: sqlite3.Connection, case_id: str, staff_id: str, at: datetime) -> bool:
    """An escalated case waiting for this doctor (D-122 proposed, QA BUG-34): see `actions.receivers`."""
    who = actions.receivers(conn, case_id, at)
    return who is None or staff_id in who


def doctor_badge(conn: sqlite3.Connection, staff_id: str) -> int:
    """Escalated cases waiting for this doctor: his own, those of an absent colleague or of nobody when he is on
    duty, and those left without a doctor's answer for RESPONSE_TARGET_MIN (D-122 proposed, QA BUG-34)."""
    at = now()
    ids = [r[0] for r in conn.execute("SELECT case_id FROM CARE_CASE WHERE status = 'Escalated to doctor'")]
    return sum(1 for case_id in ids if waits_for(conn, case_id, staff_id, at))


def find(conn: sqlite3.Connection, case_id: str) -> dict | None:
    """One case as the list shows it, without any visibility filter."""
    return next(iter(list_cases(conn, only=case_id)), None)


def can_take_over(conn: sqlite3.Connection, row: dict, me, at: datetime) -> bool:
    """BR-020 as amended by D-169 (proposed, research R5): this doctor may take the case over — it is given to him (by
    name, or to every doctor while he is Available), or he is the doctor on duty and `takeover_due` holds."""
    if me is None or me["role"] != "Doctor" or row["status"] not in OPEN:
        return False
    if actions.given_to(conn, actions._case(conn, row["case_id"]), me["staff_id"]):
        return True
    return bool(me["on_duty"]) and takeover_due(conn, row, at)


def takeover_due(conn: sqlite3.Connection, row: dict, at: datetime) -> bool:
    """BR-020 (D-131; amended by D-167, proposed — "free" reads "not acknowledged"): a case not escalated yet whose
    current assignment is not acknowledged, and either Urgent and `doctor_after_min` (RESPONSE_RULE) after it was
    created, or Urgent while no nurse is present. The doctor on duty may take it over. D-169 (proposed): the doctor on
    duty no longer answers for a case at step (b) without a row — the system gives it to him (R17)."""
    if row["status"] not in ("Not viewed", "Viewed") or row["acknowledged"]:
        return False
    if row["level"] == URGENT:
        limit = duty.rules(conn).get(URGENT, {}).get("doctor_after_min")
        if limit is not None and _minutes_since(row["created_at"], at) >= limit:
            return True
        if not assign.nurses_present(conn, at):
            return True
    return False


def _minutes_since(text: str, at: datetime) -> int:
    return max(0, int((at - datetime.strptime(text[:16], DB_TIME)).total_seconds() // 60))


def late(conn: sqlite3.Connection, row: dict, at: datetime, rules: dict) -> str | None:
    """BR-017 (D-130; D-167, proposed): "not_taken" — a case nobody holds past the take limit of its level; "stalled" —
    a case assigned and not acknowledged within the take limit, or acknowledged and given no guidance, escalation or
    closing within the act limit ("no action in time"). None otherwise. Escalated and resolved cases are the doctor's
    (D-122)."""
    rule = rules.get(row["level"])
    if rule is None or row["status"] in ("Escalated to doctor", "Resolved"):
        return None
    if row["claimed_by"] is None:
        return "not_taken" if (row["waiting"] or 0) >= rule["take_within_min"] else None
    since = row["claimed_at"]
    if not row["acknowledged"]:
        return "stalled" if _minutes_since(since, at) >= rule["take_within_min"] else None
    moved = conn.execute("SELECT 1 FROM STAFF_RESPONSE WHERE case_id = ? AND sent_at >= ?", (row["case_id"], since[:16])).fetchone()
    return "stalled" if moved is None and _minutes_since(since, at) >= rule["act_within_min"] else None


OPEN = ("Not viewed", "Viewed")     # R8 (D-167, confirmed 19/12/2026): a nurse's open cases; escalated ones are the doctor's


def workload(conn: sqlite3.Connection, case_row: dict | None, cases: list[dict] | None = None) -> list[dict]:
    """FR-036 (D-130, D-132; D-167 proposed): for the head nurse's assign form — every nurse present (BR-025), her open
    cases (R8) by level, her load in points against her cap (BR-026 as amended by D-169, R9) and whether she already
    holds another open case of this mother (BR-022). Her nurse first, then the least loaded. `cases`: every case, when the
    caller has already read them."""
    rows = [r for r in (list_cases(conn) if cases is None else cases) if r["status"] in OPEN and r["claimed_by"]]
    weights = {level: rule["load_weight"] for level, rule in duty.rules(conn).items()}
    out = []
    for n in assign.nurses_present(conn, now()):
        held = [r for r in rows if r["claimed_by"] == n["staff_id"]]
        points = sum(weights.get(r["level"], 0) for r in held)
        out.append({"staff_id": n["staff_id"], "full_name": n["full_name"], "is_head_nurse": n["is_head_nurse"],
                    "urgent": sum(r["level"] == URGENT for r in held), "high": sum(r["level"] == HIGH for r in held),
                    "routine": sum(r["level"] == ROUTINE for r in held), "total": len(held), "load": points,
                    "cap": n["max_load"], "over_cap": points > n["max_load"],
                    "her_nurse": case_row is not None and any(r["user_id"] == case_row["user_id"] and r["case_id"] != case_row["case_id"] for r in held)})
    return sorted(out, key=lambda n: (not n["her_nurse"], n["load"], n["full_name"]))


def her_nurse(conn: sqlite3.Connection, case_row: dict | None) -> str | None:
    """BR-022 (D-132, proposed): the nurse who holds another open case (R8) of the same mother, by name."""
    if case_row is None:
        return None
    other = next((r for r in list_cases(conn) if r["user_id"] == case_row["user_id"] and r["case_id"] != case_row["case_id"]
                  and r["status"] in OPEN and r["claimed_by"]), None)
    return other["owner"] if other else None


LEVEL_ORDER = {URGENT: 0, HIGH: 1, ROUTINE: 2}


def needs_head(conn: sqlite3.Connection, viewer: str, at: datetime, nurses: bool = True) -> list[dict]:
    """FR-030, FR-046 (D-134, D-170; D-171 proposed): the cases that wait for the head nurse to give them on — free ones,
    those not moving in time (BR-017), those the system moved to her (reason "Late", BR-024 (b); not acknowledged)
    and escalated cases a doctor did not answer in time (BR-028); urgent first. `why` says why each is here; `previous`
    is the nurse or doctor it came from; with `nurses`, the nurses present (FR-036) and the one-tap suggestion."""
    rules = duty.rules(conn)
    out = []
    everyone = list_cases(conn) if nurses else []
    for r in list_cases(conn, None, viewer=viewer, order=PRIORITY):
        case = None
        if r["status"] == "Escalated to doctor":
            case = conn.execute("SELECT * FROM CARE_CASE WHERE case_id = ?", (r["case_id"],)).fetchone()
            if not assign.waiting_for_head(conn, case):
                continue
            doc = conn.execute("SELECT full_name FROM STAFF WHERE staff_id = ?", (case["assigned_doctor_id"],)).fetchone() \
                if case["assigned_doctor_id"] else None
            out.append(dict(r, mark="late", why="doctor_late", previous=doc["full_name"] if doc else None, nurses=[], pick=None))
            continue
        if r["status"] not in OPEN:
            continue
        mark = late(conn, r, at, rules)
        found = assign.rows(conn, r["case_id"])
        last = found[-1] if found else None
        back = (last is not None and last["reason"] == assign.LATE and last["is_head_nurse"]      # D-183: was "Head nurse", which always has assigned_by
                and last["assigned_by"] is None and last["acknowledged_at"] is None)
        if not (r["claimed_by"] is None or mark == "stalled" or back):
            continue
        before = next((x for x in reversed(found[:-1]) if x["staff_id"] and x["staff_id"] != r["claimed_by"]), None) if back else None
        if back:
            why, previous = "back", before["name"] if before else None
        elif r["claimed_by"] is None:
            why, previous = "free", None
        else:
            why, previous = ("stalled_ack" if r["acknowledged"] else "not_acknowledged"), r["owner"]
        item = dict(r, mark=mark, why=why, previous=previous, nurses=[], pick=None)
        if nurses:
            item["nurses"] = workload(conn, r, everyone)
            skip = {r["claimed_by"], viewer, before["staff_id"] if before else None}
            item["pick"] = next((n for n in item["nurses"] if n["staff_id"] not in skip), None)
        out.append(item)
    out.sort(key=lambda r: (LEVEL_ORDER.get(r["level"], 3), r["mark"] is None, -(r["waiting"] or 0)))
    return out


def urgent_summary(conn: sqlite3.Connection, me, skip: str | None = None) -> dict | None:
    """BR-016 – BR-021 (D-125, D-130, D-131 proposed): what the banner on every clinical-web page pushes to this staff
    member, so an urgent case is seen as soon as she opens the system. Nurse: free cases by level. Head nurse, also:
    free cases past the take limit of their level and cases taken but not moving (BR-017). Doctor: urgent cases escalated
    to him; the doctor on duty, also: urgent cases he may take over (BR-020), and the late cases when no head nurse is on
    shift (BR-018). `interrupt` counts the cases of an interrupting level (BR-021). None when there is nothing to push."""
    at = now()
    rules = duty.rules(conn)
    rows = [r for r in list_cases(conn, None, viewer=me["staff_id"], order=PRIORITY) if r["status"] != "Resolved"]
    loud = {level for level, rule in rules.items() if rule["interrupts"]}
    out = {"role": me["role"], "urgent": [], "high": [], "unowned_late": [], "stalled": [], "takeover": [], "popup": [], "over_cap": [],
           "absent": [], "given": [], "doctor_late": []}
    lead = (me["role"] == "Nurse" and me["is_head_nurse"] and assign.present(conn, me["staff_id"], at)) or (
        me["role"] == "Doctor" and me["on_duty"] and assign.head_nurse_present(conn, at) is None)
    if lead:
        marks = {r["case_id"]: late(conn, r, at, rules) for r in rows}
        out["unowned_late"] = [r for r in rows if marks[r["case_id"]] == "not_taken"]
        out["stalled"] = [r for r in rows if marks[r["case_id"]] == "stalled"]
    if me["role"] == "Doctor":
        out["urgent"] = [r for r in rows if r["status"] == "Escalated to doctor" and r["level"] == URGENT]
        # BR-020 as amended by D-169 (proposed): the cases given to him, and the doctor on duty's take-over cases
        out["takeover"] = [r for r in rows if can_take_over(conn, r, me, at)]
        # D-169 (R5): an Urgent case given to him by name while no nurse is present
        out["given"] = [r for r in out["takeover"] if r["level"] == URGENT and r["claimed_by"] == me["staff_id"]
                        and not assign.nurses_present(conn, at)]
    else:
        # D-167 (proposed): the cases assigned to her and not acknowledged yet, then the ones nobody holds (BR-023)
        new = [r for r in rows if r["status"] in OPEN and (r["claimed_by"] is None or r["offered"] or (
            r["claimed_by"] == me["staff_id"] and not r["acknowledged"]))]
        out["urgent"] = [r for r in new if r["level"] == URGENT]
        out["high"] = [r for r in new if r["level"] == HIGH]
        # FR-039: an Urgent case assigned to her and not acknowledged opens the pop-up that only "Acknowledge" closes
        out["popup"] = [r for r in out["urgent"] if r["claimed_by"] == me["staff_id"] or r["offered"]]      # D-203: every nurse present
        for r in out["urgent"] + out["high"]:          # BR-024 (a): how long before it moves to a backup
            if r["claimed_by"] == me["staff_id"]:
                r["moves_in"] = assign.left_to_backup(conn, actions._case(conn, r["case_id"]), at)
                r["reassign_in"] = assign.left_to_system(conn, actions._case(conn, r["case_id"]), at)
    # BR-026: "over the cap" goes to the head nurse present, otherwise to the doctor on duty
    if lead:
        out["over_cap"] = assign.over_cap(conn, at)
    # BR-027 (D-168, proposed; R9 confirmed by the user on 20/12/2026): who has not started her shift past the grace —
    # to the head nurse present only
    if me["role"] == "Nurse" and me["is_head_nurse"] and assign.present(conn, me["staff_id"], at):
        out["absent"] = assign.absent_nurses(conn, at)
        # BR-028, FR-046 (D-170, proposed): escalated cases a doctor did not answer in time, waiting for her
        out["doctor_late"] = [r for r in rows if r["status"] == assign.ESCALATED
                              and assign.waiting_for_head(conn, actions._case(conn, r["case_id"]))]
    out["interrupt"] = len({r["case_id"] for r in out["urgent"] + out["high"] + out["takeover"] if r["level"] in loud})
    out["rules"] = rules
    if not any(out.get(k) for k in ("urgent", "high", "unowned_late", "stalled", "takeover", "over_cap", "absent", "doctor_late")):
        return None
    # 19/12/2026 (UI): the page of a case does not push that same case again; the title count stays whole, so the
    # sound does not play again when she goes back to the list
    if skip:
        for k in ("urgent", "high", "unowned_late", "stalled", "takeover", "popup", "given"):
            out[k] = [r for r in out[k] if r["case_id"] != skip]
    out["listed"] = listed(out, rules)
    return out


def only_free(summary: dict) -> dict:
    """D-182 (proposed): the banner of a nurse who is not the head nurse keeps only the cases nobody holds (BR-016, D-179);
    her own urgent cases stand in the red frame of `nurse_view.take_groups`. The title count (`interrupt`) stays whole."""
    out = dict(summary)
    for k in ("urgent", "high"):
        out[k] = [r for r in summary[k] if r["claimed_by"] is None]
    out["listed"] = listed(out, summary["rules"])
    return out


def listed(summary: dict, rules: dict) -> list[dict]:
    """The banner's lines: one line per mother (her most pressing case first, how many she has), and for each how it
    stands against its time limit (BR-017): minutes left to take it, late, or taken and not moving."""
    stalled = {r["case_id"] for r in summary["stalled"]}
    lines: dict[str, dict] = {}
    for r in summary["urgent"] + summary["high"] + summary["takeover"] + summary["unowned_late"] + summary["stalled"]:
        line = lines.get(r["user_id"])
        if line is None:
            rule = rules.get(r["level"])
            left = None
            if r["case_id"] not in stalled and r["claimed_by"] is None and rule and r["waiting"] is not None:
                left = rule["take_within_min"] - r["waiting"]
            # D-159 (proposed, look only): the take limit itself, so the banner draws the time left as a bar
            lines[r["user_id"]] = line = {"case_id": r["case_id"], "mother": r["mother"], "level": r["level"],
                                          "waiting": r["waiting"], "left": left, "stalled": r["case_id"] in stalled,
                                          "limit": rule["take_within_min"] if rule else None,
                                          "held_by": r["claimed_by"], "moves_in": r.get("moves_in"),
                                          "reassign_in": r.get("reassign_in"), "cases": set()}
        line["cases"].add(r["case_id"])
        if r["waiting"] is not None and (line["waiting"] is None or r["waiting"] > line["waiting"]):
            line["waiting"] = r["waiting"]
    out = list(lines.values())
    for line in out:
        line["n"] = len(line.pop("cases"))
    return out
