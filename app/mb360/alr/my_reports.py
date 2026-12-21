"""S-029 "My reports": ALR FR-002, FR-003, BR-005, BR-009 (research R2, R6)."""
import sqlite3

from . import thresholds
from .notifications import SYMPTOM_LABELS

TYPES = ("Blood pressure", "Blood glucose", "Urine protein", "Symptom", "Chatbot")


def list_rows(conn: sqlite3.Connection, user_id: str, status: str | None = None, type_: str | None = None) -> list[dict]:
    rows = []
    for r in conn.execute(
        """SELECT r.report_id, r.metric, r.submitted_at, h.value, h.unit, h.glucose_context, c.case_id, c.status
           FROM METRIC_REPORT r
           LEFT JOIN HEALTH_METRIC_RECORD h ON h.record_id = r.health_metric_record_id
           LEFT JOIN CARE_CASE c ON c.metric_report_id = r.report_id
           WHERE r.user_id = ?""", (user_id,)):
        syms = [x[0] for x in conn.execute("SELECT symptom FROM REPORT_SYMPTOM WHERE report_id = ? ORDER BY symptom", (r["report_id"],))]
        if r["value"] is None:
            label, value = thresholds.NOT_ASSESSED, None
        else:
            label = thresholds.evaluate(conn, r["metric"], r["value"], r["glucose_context"])
            value = f"{r['value']} {r['unit']}" if r["unit"] else r["value"]
        rows.append({"kind": "report", "report_id": r["report_id"], "case_id": r["case_id"], "title": r["metric"],
                     "label": label, "value": value, "symptoms": ", ".join(SYMPTOM_LABELS.get(s, s) for s in syms),
                     "question": None, "sent_at": r["submitted_at"], "status": r["status"]})
    for c in conn.execute(
        """SELECT c.case_id, c.status, c.created_at, m.text FROM CARE_CASE c JOIN CHAT_MESSAGE m ON m.message_id = c.chat_message_id
           WHERE c.user_id = ? AND c.case_source = 'Chatbot'""", (user_id,)):
        rows.append({"kind": "chatbot", "report_id": None, "case_id": c["case_id"], "title": "Chatbot", "label": None,
                     "value": None, "symptoms": "", "question": c["text"], "sent_at": c["created_at"], "status": c["status"]})
    if status:
        rows = [r for r in rows if r["status"] == status]
    if type_:
        rows = [r for r in rows if r["title"] == type_]
    rows.sort(key=lambda r: r["sent_at"], reverse=True)   # newest first (S-029 §4; §10 Q17)
    return rows


def open_alert(conn: sqlite3.Connection, user_id: str) -> dict | None:
    """D-137 (proposed, lecturer review 09/12): her open case to pin on Home until it is resolved: a report outside the
    threshold (level 2), or a severe value / an alarm symptom / a chatbot question with the danger flag (level 3, D-139).
    The most urgent wins, then the newest. Labels come from THRESHOLD_RULE."""
    from ..cli.dashboard import ALARM_SYMPTOMS          # PRD M3 alarm list (D-73, D-123)
    from ..bot.chat import danger_of
    found = []
    for r in conn.execute(
        """SELECT r.report_id, r.metric, r.submitted_at, h.value, h.unit, h.glucose_context, c.status FROM METRIC_REPORT r
           JOIN CARE_CASE c ON c.metric_report_id = r.report_id
           LEFT JOIN HEALTH_METRIC_RECORD h ON h.record_id = r.health_metric_record_id
           WHERE r.user_id = ? AND c.status <> 'Resolved'""", (user_id,)):
        syms = {x[0] for x in conn.execute("SELECT symptom FROM REPORT_SYMPTOM WHERE report_id = ?", (r["report_id"],))}
        measured = r["value"] is not None
        label = thresholds.evaluate(conn, r["metric"], r["value"], r["glucose_context"]) if measured else None
        flagged = label in thresholds.FLAGGED
        urgent = bool(ALARM_SYMPTOMS & syms) or (measured and thresholds.severe(conn, r["metric"], r["value"], r["glucose_context"]))
        if flagged or urgent:
            found.append({"label": label, "report_id": r["report_id"], "metric": r["metric"], "status": r["status"], "level": 3 if urgent else 2,
                          "value": (f"{r['value']} {r['unit']}" if r["unit"] else r["value"]) if measured else None,
                          "symptoms": sorted(SYMPTOM_LABELS.get(x, x) for x in syms), "chat": False,
                          "href": f"/m/{user_id}/reports/{r['report_id']}", "at": r["submitted_at"]})
    for m in conn.execute(
        """SELECT m.conversation_id, m.text, m.is_risk, m.parsed_intent, c.status, c.created_at FROM CARE_CASE c
           JOIN CHAT_MESSAGE m ON m.message_id = c.chat_message_id
           WHERE c.user_id = ? AND c.case_source = 'Chatbot' AND c.status <> 'Resolved'""", (user_id,)):
        if danger_of(m):                                 # D-139: the bot's danger flag, as the nurse queue reads it
            found.append({"report_id": None, "metric": None, "status": m["status"], "level": 3, "value": None, "symptoms": [],
                          "chat": True, "href": f"/m/{user_id}/chat/{m['conversation_id']}", "at": m["created_at"]})
    return max(found, key=lambda a: (a["level"], a["at"])) if found else None
