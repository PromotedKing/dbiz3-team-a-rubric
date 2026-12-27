"""S-064 data: CLI FR-003, FR-007, FR-008, FR-010, FR-014, FR-015, BR-009 (D-78), CLI-01."""
import json
import sqlite3
from ..bot.chat import danger_of
from datetime import date

from .. import moods
from ..alr import thresholds
from ..alr.reports import gestational_week
from ..clock import now
from .dashboard import ALARM_SYMPTOMS
from .queue import symptom_text


def sees_mood(conn: sqlite3.Connection, case, me, today: date) -> bool:
    """BOT FR-015 (D-154, BOT owner 21/12/2026, §10 Q21): who follows her mood — the nurse who took this case, the head
    nurse, and her doctor (the active responsible doctor, or the doctor the case was escalated to). Only while she shares it (D-153)."""
    from .actions import responsible_doctor
    if me["role"] == "Nurse":
        return bool(me["is_head_nurse"]) or case["claimed_by"] == me["staff_id"]
    return me["staff_id"] in (responsible_doctor(conn, case["user_id"], today), case["assigned_doctor_id"])


def load(conn: sqlite3.Connection, case_id: str) -> dict | None:
    case = conn.execute("SELECT * FROM CARE_CASE WHERE case_id = ?", (case_id,)).fetchone()
    if case is None:
        return None
    uid = case["user_id"]
    mother = conn.execute("SELECT * FROM USER_ACCOUNT WHERE user_id = ?", (uid,)).fetchone()
    profile = conn.execute("SELECT * FROM PREGNANCY_PROFILE WHERE user_id = ?", (uid,)).fetchone()
    clinical = conn.execute("SELECT * FROM PATIENT_CLINICAL_PROFILE WHERE user_id = ?", (uid,)).fetchone()
    visits = conn.execute("SELECT * FROM VISIT WHERE user_id = ? ORDER BY visit_date DESC", (uid,)).fetchall()
    flags = conn.execute("""SELECT w.*, s.full_name AS doctor_name, v.visit_date FROM WATCH_FLAG w JOIN STAFF s ON s.staff_id = w.flagged_by
                            LEFT JOIN VISIT v ON v.visit_id = w.visit_id
                            WHERE w.user_id = ? AND w.active = 1 ORDER BY w.metric""", (uid,)).fetchall()
    week = gestational_week(date.fromisoformat(profile["edd"]), now().date()) if profile else None

    report = record = None
    symptoms = ""
    raw_symptoms: list[str] = []
    label = thresholds.NOT_ASSESSED
    transcript = []
    question_id = case["chat_message_id"]
    if case["metric_report_id"]:
        report = conn.execute("SELECT * FROM METRIC_REPORT WHERE report_id = ?", (case["metric_report_id"],)).fetchone()
        symptoms = symptom_text(conn, report["report_id"])
        raw_symptoms = [r[0] for r in conn.execute("SELECT symptom FROM REPORT_SYMPTOM WHERE report_id = ?", (report["report_id"],))]
        if report["health_metric_record_id"]:
            record = conn.execute("SELECT * FROM HEALTH_METRIC_RECORD WHERE record_id = ?",
                                  (report["health_metric_record_id"],)).fetchone()
            label = thresholds.evaluate(conn, record["metric"], record["value"], record["glucose_context"])
    else:   # chatbot case: the whole conversation of the escalated question (D-78)
        conv = conn.execute("SELECT conversation_id FROM CHAT_MESSAGE WHERE message_id = ?", (question_id,)).fetchone()[0]
        transcript = conn.execute("SELECT * FROM CHAT_MESSAGE WHERE conversation_id = ? ORDER BY sent_at", (conv,)).fetchall()
        asked = next((m for m in transcript if m["message_id"] == question_id), None)
        if asked and asked["parsed_intent"] and json.loads(asked["parsed_intent"]).get("share") == "question":
            at = transcript.index(asked)       # BOT D-117 (proposed): the mother sent only this message and the reply to it
            transcript = transcript[at:at + 2]

    metric = record["metric"] if record else (flags[0]["metric"] if flags else "Blood pressure")
    history = conn.execute(   # CLI-01: no Self-entered Group 1 value; every Group 2 value, assigned or not (FR-008, D-175)
        """SELECT * FROM HEALTH_METRIC_RECORD WHERE user_id = ? AND metric = ? AND (source <> 'Self-entered' OR metric_group = 'Group 2')
           ORDER BY measured_at""", (uid, metric)).fetchall()
    threshold = thresholds.card_text(conn, metric, record["glucose_context"] if record else None) if metric != "Fetal heart rate" else None

    responses = conn.execute(
        """SELECT s.*, st.full_name, CASE WHEN s.custom_text IS NULL THEN t.content END AS template_text, t.title AS template_title FROM STAFF_RESPONSE s
           JOIN STAFF st ON st.staff_id = s.responder_id LEFT JOIN GUIDANCE_TEMPLATE t ON t.template_id = s.template_id
           WHERE s.case_id = ? ORDER BY s.sent_at""", (case_id,)).fetchall()
    latest_visit = visits[0] if visits else None
    latest_values = conn.execute("SELECT * FROM HEALTH_METRIC_RECORD WHERE visit_id = ? ORDER BY metric",
                                 (latest_visit["visit_id"],)).fetchall() if latest_visit else []
    danger = bool(question_id) and danger_of(conn.execute("SELECT * FROM CHAT_MESSAGE WHERE message_id = ?", (question_id,)).fetchone())
    # Look only, no new rule: the same tests as the dashboard flags (above threshold from THRESHOLD_RULE, PRD M3 alarm list, D-101 danger flag)
    severe = record is not None and thresholds.severe(conn, record["metric"], record["value"], record["glucose_context"])   # D-123
    alarm = bool(ALARM_SYMPTOMS.intersection(raw_symptoms)) or danger or severe
    other_cases = conn.execute(
        """SELECT case_id FROM CARE_CASE WHERE user_id = ? AND case_id != ? AND status != 'Resolved'
           ORDER BY created_at""", (uid, case_id)).fetchall()
    # D-151 (proposed): her own mood tags of the last 14 days — only when she shares them (BOT FR-018, D-153)
    mood = moods.history(conn, uid, now().date()) if moods.shared(conn, uid) else None
    return {"case": case, "mother": mother, "profile": profile, "clinical": clinical, "week": week, "flags": flags, "mood": mood,
            "report": report, "record": record, "symptoms": symptoms, "label": label, "transcript": transcript,
            "question_id": question_id, "danger": danger, "alarm": alarm, "severe": severe,
            "alarm_symptoms": bool(ALARM_SYMPTOMS.intersection(raw_symptoms)), "other_cases": [r["case_id"] for r in other_cases],
            "history_metric": metric, "history": history, "threshold": threshold,
            "chart": trend(conn, metric, history, record),
            "responses": responses, "visits": visits, "latest_visit": latest_visit, "latest_values": latest_values}


def trend(conn: sqlite3.Connection, metric: str, history, record) -> dict | None:
    """D-159 (proposed, look only): the readings of the history table drawn as lines for the Readings tab. Blood pressure has
    two lines (systolic, diastolic); the dashed lines are the THRESHOLD_RULE "Report check" rows (never a number written
    here). Metrics on a scale (urine protein) and blood glucose (several timings, several thresholds) get no chart."""
    if metric in ("Urine protein", "Blood glucose", "Symptom"):
        return None
    rows = list(history)[-10:]
    series: dict[str, list] = {"systolic": [], "diastolic": []} if metric == "Blood pressure" else {"value": []}
    for h in rows:
        text = str(h["value"] or "")
        try:
            nums = [float(x) for x in text.split("/")] if metric == "Blood pressure" else [float(text.replace(",", "."))]
        except ValueError:
            nums = []
        for key, n in zip(series, nums if len(nums) == len(series) else [None] * len(series)):
            series[key].append(n)
    if sum(n is not None for n in next(iter(series.values()))) < 2:
        return None
    limits = {}
    for r in thresholds.rules(conn, metric):
        try:
            limits[r["component"] or "value"] = float(r["threshold_values"])
        except (TypeError, ValueError):
            pass
    values = [n for line in series.values() for n in line if n is not None] + list(limits.values())
    lo, hi = min(values), max(values)
    pad = max(4.0, (hi - lo) * 0.12)
    lo, hi = lo - pad, hi + pad
    w, h, left, right, top, bottom = 320, 168, 36, 8, 8, 24
    def x(i):
        return round(left + (w - left - right) * (i / (len(rows) - 1)), 1)
    def y(v):
        return round(top + (h - top - bottom) * (1 - (v - lo) / (hi - lo)), 1)
    lines = []
    for key, line in series.items():
        pts = [(x(i), y(v), v) for i, v in enumerate(line) if v is not None]
        over = limits.get(key)
        lines.append({"key": key, "path": " ".join(f"{'M' if k == 0 else 'L'}{px},{py}" for k, (px, py, _) in enumerate(pts)),
                      "dots": [{"x": px, "y": py, "over": over is not None and v >= over,
                                "now": record is not None and rows[i]["measured_at"] == record["measured_at"]}
                               for i, (px, py, v) in zip([i for i, v in enumerate(line) if v is not None], pts)]})
    step = 10 if hi - lo > 40 else 5
    ticks = [{"v": int(t), "y": y(t)} for t in range(int(lo // step + 1) * step, int(hi) + 1, step)]
    if len(ticks) > 5:
        ticks = ticks[::2]
    shown = range(0, len(rows), -(-len(rows) // 5))                    # D-184: at most five dates under the chart
    return {"days": [{"x": x(i), "at": rows[i]["measured_at"]} for i in shown], "w": w, "h": h, "left": left, "right": w - right, "base": h - bottom, "lines": lines, "ticks": ticks,
            "limits": [{"key": k, "v": int(v) if v == int(v) else v, "y": y(v)} for k, v in limits.items()],
            "first": rows[0]["measured_at"], "last": rows[-1]["measured_at"], "unit": rows[-1]["unit"]}


def timeline(conn: sqlite3.Connection, case_id: str) -> list[dict]:
    """D-134 (proposed): what happened to the case, oldest first — opened, viewed, taken, guidance sent, escalated, closed —
    with who did it. Read from CARE_CASE, CASE_STATUS_HISTORY, STAFF_RESPONSE and (D-167, proposed) CASE_ASSIGNMENT:
    "taken" is when a nurse acknowledged it; who it was assigned to, and why, is the "Assignment history" (FR-042)."""
    case = conn.execute("SELECT created_at, claimed_by, claimed_at FROM CARE_CASE WHERE case_id = ?", (case_id,)).fetchone()
    if case is None:
        return []
    events = [{"at": case["created_at"], "what": "Case opened", "who": None, "role": None}]
    names = {r["staff_id"]: r["full_name"] for r in conn.execute("SELECT staff_id, full_name FROM STAFF")}
    words = {"Viewed": "Viewed", "Escalated to doctor": "Escalated to doctor", "Resolved": "Case closed"}
    for h in conn.execute("SELECT status, changed_at, changed_by, role FROM CASE_STATUS_HISTORY WHERE case_id = ?", (case_id,)):
        if h["status"] in words:
            events.append({"at": h["changed_at"], "what": words[h["status"]], "who": names.get(h["changed_by"]), "role": h["role"]})
    taken = conn.execute("SELECT staff_id, acknowledged_at FROM CASE_ASSIGNMENT WHERE case_id = ? AND acknowledged_at IS NOT NULL",
                         (case_id,)).fetchall()
    if taken:            # D-167 (proposed): each nurse who acknowledged it (claimed_at is the assignment time, FR-042)
        for a in taken:
            events.append({"at": a["acknowledged_at"], "what": "Taken by a nurse", "who": names.get(a["staff_id"]), "role": "Nurse"})
    elif case["claimed_by"] and case["claimed_at"] and not conn.execute(
            "SELECT 1 FROM CASE_ASSIGNMENT WHERE case_id = ?", (case_id,)).fetchone():     # a case from before D-167
        events.append({"at": case["claimed_at"], "what": "Taken by a nurse", "who": names.get(case["claimed_by"]), "role": "Nurse"})
    for r in conn.execute("SELECT sent_at, responder_id, responder_role FROM STAFF_RESPONSE WHERE case_id = ?", (case_id,)):
        events.append({"at": r["sent_at"], "what": "Guidance sent", "who": names.get(r["responder_id"]), "role": r["responder_role"]})
    order = {"Case opened": 0, "Viewed": 1, "Taken by a nurse": 2, "Assigned to a nurse": 2, "Guidance sent": 3, "Escalated to doctor": 4, "Case closed": 5}
    return sorted(events, key=lambda e: (e["at"][:16], order[e["what"]]))
