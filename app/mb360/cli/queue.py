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
from . import actions, duty

SYMPTOM_LABELS = {
    "Waters breaking or fluid leakage": "Waters breaking / fluid leakage",
    "Severe headache, dizziness or blurred vision": "Severe headache / dizziness / blurred vision",
}


def symptom_text(conn: sqlite3.Connection, report_id: str) -> str:
    rows = conn.execute("SELECT symptom FROM REPORT_SYMPTOM WHERE report_id = ? ORDER BY symptom", (report_id,))
    return ", ".join(SYMPTOM_LABELS.get(r[0], r[0]) for r in rows)


PRIORITY, NEWEST = "Priority", "Newest"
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


def is_priority(row: dict) -> bool:
    return priority_rank(row) < 2


def sort_cases(rows: list[dict], order: str) -> list[dict]:
    """"Newest": by submission time, newest first. "Priority": alarm symptoms and chatbot danger flags first, then
    above-threshold cases not yet viewed, then every other case; within each group the longest wait first;
    resolved cases (no waiting time) last."""
    rows = sorted(rows, key=lambda r: r["submitted_at"], reverse=True)
    if order == PRIORITY:
        rows.sort(key=lambda r: (priority_rank(r), r["waiting"] is None, -(r["waiting"] or 0)))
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
               order: str = NEWEST, scope: str = EVERYONE) -> list[dict]:
    """`viewer` applies BR-010 (D-96, proposed); left out, nothing is filtered. `order`: "Newest" or "Priority" (D-104).
    `scope` "mine" (BR-014, D-125): leave out the cases another nurse has taken — the nurse sees hers and the free ones."""
    rows = conn.execute(
        """SELECT c.case_id, c.status, c.case_source, c.created_at, c.user_id, c.assigned_doctor_id, u.full_name, p.edd,
                  r.report_id, r.metric, r.submitted_at, h.value, h.unit, h.glucose_context, m.text AS question,
                  m.text, m.is_risk, m.parsed_intent, c.claimed_by, c.claimed_at, o.full_name AS owner
           FROM CARE_CASE c
           LEFT JOIN STAFF o ON o.staff_id = c.claimed_by
           JOIN USER_ACCOUNT u ON u.user_id = c.user_id
           LEFT JOIN PREGNANCY_PROFILE p ON p.user_id = c.user_id
           LEFT JOIN METRIC_REPORT r ON r.report_id = c.metric_report_id
           LEFT JOIN HEALTH_METRIC_RECORD h ON h.record_id = r.health_metric_record_id
           LEFT JOIN CHAT_MESSAGE m ON m.message_id = c.chat_message_id
           WHERE (? IS NULL OR c.status = ?)""",
        (status, status),
    ).fetchall()
    from .dashboard import ALARM_SYMPTOMS     # local import: dashboard imports this module
    at = now()
    today = at.date()
    mine = actions.visible_users(conn, viewer, today) if viewer else None
    me = conn.execute("SELECT role, on_duty FROM STAFF WHERE staff_id = ?", (viewer,)).fetchone() if viewer else None
    covers = me is not None and me["role"] == "Doctor" and me["on_duty"] == 1
    shift = {}                                                            # BR-019 (D-131): is the nurse who took it still on shift?

    def holder(who):
        if who is None:
            return None
        if who not in shift:
            shift[who] = duty.on_shift(conn, who, at)
        return who if shift[who] else None
    result = []
    for row in rows:
        held = holder(row["claimed_by"])
        if scope == MINE and held not in (None, viewer):                                                       # BR-014
            continue
        if (scope == OWN and held != viewer) or (scope == FREE and (held is not None or row["status"] not in ("Not viewed", "Viewed"))):   # D-134
            continue
        if row["case_source"] == "Chatbot":
            content, value, label = row["question"], None, thresholds.NOT_ASSESSED
        elif row["value"] is None:     # symptom report
            content, value, label = symptom_text(conn, row["report_id"]), None, thresholds.NOT_ASSESSED
        else:
            content = row["metric"]
            value = f"{row['value']} {row['unit']}" if row["unit"] else row["value"]
            label = thresholds.evaluate(conn, row["metric"], row["value"], row["glucose_context"])
        severe = row["value"] is not None and row["case_source"] != "Chatbot" and thresholds.severe(conn, row["metric"], row["value"], row["glucose_context"])
        danger = row["case_source"] == "Chatbot" and danger_of(row)       # D-101: the bot's danger flag
        symptoms = {r[0] for r in conn.execute("SELECT symptom FROM REPORT_SYMPTOM WHERE report_id = ?", (row["report_id"],))} if row["report_id"] else set()
        result.append({
            "case_id": row["case_id"], "mother": row["full_name"], "status": row["status"],
            "week": gestational_week(date.fromisoformat(row["edd"]), today) if row["edd"] else None,
            "case_source": row["case_source"], "content": content, "value": value, "label": label,
            "submitted_at": row["submitted_at"] or row["created_at"],
            "danger": danger, "severe": severe,   # D-123: severe range (THRESHOLD_RULE "Severe check") counts as an alarm
            "alarm": bool(ALARM_SYMPTOMS & symptoms) or danger or severe,     # same test as the dashboard flag "Alarm symptoms" (PRD M3, D-73)
            "waiting": waiting_minutes(row["submitted_at"] or row["created_at"], row["status"], at),
            "overdue": row["status"] != "Resolved" and actions.overdue(conn, row["case_id"], row["created_at"], at),   # D-122
            "claimed_by": held, "owner": row["owner"] if held else None,                                        # BR-014
            "claimed_at": row["claimed_at"] if held else None, "user_id": row["user_id"],
            "left_by": row["owner"] if row["claimed_by"] and not held and row["status"] != "Resolved" else None,   # BR-019
        })
        result[-1]["level"] = level_of(result[-1])
        if mine is not None and row["user_id"] not in mine and not waits_for(conn, row["case_id"], viewer, at) and not (
                covers and takeover_due(conn, result[-1], at)):                                              # BR-010, BR-020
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
    return next((r for r in list_cases(conn) if r["case_id"] == case_id), None)


def takeover_due(conn: sqlite3.Connection, row: dict, at: datetime) -> bool:
    """BR-020 (D-131, proposed): a free Urgent case, not escalated yet, that waited past RESPONSE_RULE.doctor_after_min —
    or any free Urgent case while no nurse is on shift. The doctor on duty may take it over."""
    if row["level"] != URGENT or row["status"] not in ("Not viewed", "Viewed") or row["claimed_by"] is not None:
        return False
    limit = duty.rules(conn).get(URGENT, {}).get("doctor_after_min")
    return (limit is not None and (row["waiting"] or 0) >= limit) or not duty.nurses_on_shift(conn, at)


def _minutes_since(text: str, at: datetime) -> int:
    return max(0, int((at - datetime.strptime(text[:16], DB_TIME)).total_seconds() // 60))


def late(conn: sqlite3.Connection, row: dict, at: datetime, rules: dict) -> str | None:
    """BR-017 (D-130, proposed): "not_taken" — a free case past the take limit of its level; "stalled" — a case assigned
    and not accepted within the take limit, or taken and given no guidance, escalation or closing within the act limit.
    None otherwise. Escalated and resolved cases are the doctor's (D-122)."""
    rule = rules.get(row["level"])
    if rule is None or row["status"] in ("Escalated to doctor", "Resolved"):
        return None
    if row["claimed_by"] is None:
        return "not_taken" if (row["waiting"] or 0) >= rule["take_within_min"] else None
    since = row["claimed_at"]
    if row["status"] == "Not viewed":
        return "stalled" if _minutes_since(since, at) >= rule["take_within_min"] else None
    moved = conn.execute("SELECT 1 FROM STAFF_RESPONSE WHERE case_id = ? AND sent_at >= ?", (row["case_id"], since[:16])).fetchone()
    return "stalled" if moved is None and _minutes_since(since, at) >= rule["act_within_min"] else None


def workload(conn: sqlite3.Connection, case_row: dict | None) -> list[dict]:
    """FR-036 (D-130, D-132 proposed): for the head nurse's assign form — every nurse on shift, her open cases by level, and
    whether she already holds another open case of this mother (BR-022). Her nurse first, then the least loaded."""
    rows = [r for r in list_cases(conn) if r["status"] != "Resolved" and r["claimed_by"]]
    out = []
    for n in duty.nurses_on_shift(conn, now()):
        held = [r for r in rows if r["claimed_by"] == n["staff_id"]]
        out.append({"staff_id": n["staff_id"], "full_name": n["full_name"], "is_head_nurse": n["is_head_nurse"],
                    "urgent": sum(r["level"] == URGENT for r in held), "high": sum(r["level"] == HIGH for r in held),
                    "routine": sum(r["level"] == ROUTINE for r in held), "total": len(held),
                    "her_nurse": case_row is not None and any(r["user_id"] == case_row["user_id"] and r["case_id"] != case_row["case_id"] for r in held)})
    return sorted(out, key=lambda n: (not n["her_nurse"], n["total"], n["full_name"]))


def her_nurse(conn: sqlite3.Connection, case_row: dict | None) -> str | None:
    """BR-022 (D-132, proposed): the nurse on shift who holds another open case of the same mother, by name."""
    if case_row is None:
        return None
    other = next((r for r in list_cases(conn) if r["user_id"] == case_row["user_id"] and r["case_id"] != case_row["case_id"]
                  and r["status"] != "Resolved" and r["claimed_by"]), None)
    return other["owner"] if other else None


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
    out = {"role": me["role"], "urgent": [], "high": [], "unowned_late": [], "stalled": [], "takeover": []}
    lead = (me["role"] == "Nurse" and me["is_head_nurse"] and me["on_duty"]) or (
        me["role"] == "Doctor" and me["on_duty"] and duty.head_nurse_on_shift(conn, at) is None)
    if lead:
        marks = {r["case_id"]: late(conn, r, at, rules) for r in rows}
        out["unowned_late"] = [r for r in rows if marks[r["case_id"]] == "not_taken"]
        out["stalled"] = [r for r in rows if marks[r["case_id"]] == "stalled"]
    if me["role"] == "Doctor":
        out["urgent"] = [r for r in rows if r["status"] == "Escalated to doctor" and r["level"] == URGENT]
        if me["on_duty"]:
            out["takeover"] = [r for r in rows if takeover_due(conn, r, at)]
    else:
        free = [r for r in rows if r["claimed_by"] is None]
        out["urgent"] = [r for r in free if r["level"] == URGENT]
        out["high"] = [r for r in free if r["level"] == HIGH]
    out["interrupt"] = len({r["case_id"] for r in out["urgent"] + out["high"] + out["takeover"] if r["level"] in loud})
    out["rules"] = rules
    if not any(out[k] for k in ("urgent", "high", "unowned_late", "stalled", "takeover")):
        return None
    # 19/12/2026 (UI): the page of a case does not push that same case again; the title count stays whole, so the
    # sound does not play again when she goes back to the list
    if skip:
        for k in ("urgent", "high", "unowned_late", "stalled", "takeover"):
            out[k] = [r for r in out[k] if r["case_id"] != skip]
    out["listed"] = listed(out, rules)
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
                                          "limit": rule["take_within_min"] if rule else None, "cases": set()}
        line["cases"].add(r["case_id"])
        if r["waiting"] is not None and (line["waiting"] is None or r["waiting"] > line["waiting"]):
            line["waiting"] = r["waiting"]
    out = list(lines.values())
    for line in out:
        line["n"] = len(line.pop("cases"))
    return out
