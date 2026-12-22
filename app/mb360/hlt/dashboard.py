"""S-023 "Health metrics": HLT FR-001, FR-004, FR-005, FR-008, BR-001, BR-004, BR-005 (research R1 – R3)."""
import sqlite3
from datetime import datetime, timedelta

from ..alr import thresholds
from ..alr.validation import FEVER

VISIT_ORDER = ("Blood pressure", "Fetal heart rate", "Weight", "Blood glucose", "Urine protein")   # S-023 #7 – #11
GROUP1 = ("Weight", "Temperature", "Heart rate", "Sleep")
GROUP2 = ("Blood pressure", "Blood glucose", "Urine protein")


def _with_unit(value: str, unit: str | None) -> str:
    return f"{value} {unit}" if unit else value


def sleep_duration(value: str) -> str:
    """'22:30-06:00' -> '7 h 30 min' (overnight allowed)."""
    start, end = (datetime.strptime(x, "%H:%M") for x in value.split("-"))
    minutes = int((end - start).total_seconds() // 60) % (24 * 60)
    return f"{minutes // 60} h {minutes % 60:02d} min" if minutes % 60 else f"{minutes // 60} h"


def reference_range(conn: sqlite3.Connection) -> str | None:
    """BR-005, D-12: display-only range for fetal heart rate, read from THRESHOLD_RULE."""
    row = conn.execute("SELECT threshold_values, unit FROM THRESHOLD_RULE WHERE metric = 'Fetal heart rate' AND purpose = 'Display only'").fetchone()
    return f"{row['threshold_values']} {row['unit']}" if row else None


def load(conn: sqlite3.Connection, user_id: str, now: datetime) -> dict:
    visit = conn.execute("SELECT * FROM VISIT WHERE user_id = ? ORDER BY visit_date DESC LIMIT 1", (user_id,)).fetchone()
    visit_rows = []
    if visit:
        recs = {r["metric"]: r for r in conn.execute(
            "SELECT * FROM HEALTH_METRIC_RECORD WHERE visit_id = ? AND source = 'From visit'", (visit["visit_id"],))}
        ref = reference_range(conn)
        for metric in VISIT_ORDER:
            r = recs.get(metric)
            row = {"metric": metric, "value": None, "label": None, "reference": None, "source": "From visit"}
            if r:
                row["value"] = _with_unit(r["value"], r["unit"])
                if metric in GROUP2:                       # FR-001: label computed from THRESHOLD_RULE (ALR BR-004)
                    row["label"] = thresholds.evaluate(conn, metric, r["value"], r["glucose_context"])
                if metric == "Fetal heart rate":           # BR-005: reference only, never a label
                    row["reference"] = ref
            visit_rows.append(row)

    assigned = dict(conn.execute("SELECT metric, flagged_at FROM WATCH_FLAG WHERE user_id = ? AND active = 1 ORDER BY metric", (user_id,)).fetchall())
    open_cases = conn.execute("SELECT status FROM CARE_CASE WHERE user_id = ? AND status <> 'Resolved' ORDER BY created_at DESC", (user_id,)).fetchall()

    self_tracked = []
    for metric in GROUP1:
        r = conn.execute("""SELECT * FROM HEALTH_METRIC_RECORD WHERE user_id = ? AND metric = ? AND source = 'Self-entered'
                            ORDER BY measured_at DESC, created_at DESC LIMIT 1""", (user_id, metric)).fetchone()
        if r:
            value = sleep_duration(r["value"]) if metric == "Sleep" else _with_unit(r["value"], r["unit"])
            self_tracked.append({"metric": metric, "value": value, "at": r["measured_at"], "label": None, "source": "Self-entered"})
            # D-123 (proposed, QA BUG-09): an "Advice" row of THRESHOLD_RULE met by a value of the last 24 hours gives a
            # hint to report a symptom or call; still no label and no report (BR-003)
            recent = datetime.strptime(r["measured_at"], "%Y-%m-%d %H:%M") >= now - timedelta(hours=24)
            hit = thresholds.advice(conn, metric, r["value"]) if recent and metric != "Sleep" else []
            if hit:
                self_tracked[-1]["advice"] = {"fever": metric == "Temperature" and hit[0]["operator"] == "≥",
                                              "limit": hit[0]["threshold_values"].replace(".", ","), "unit": hit[0]["unit"]}
                if self_tracked[-1]["advice"]["fever"]:      # D-179: this reading already reached a nurse, so it is not sent twice
                    sent = conn.execute("""SELECT m.report_id FROM METRIC_REPORT m JOIN REPORT_SYMPTOM y ON y.report_id = m.report_id
                                           WHERE m.user_id = ? AND y.symptom = ? AND m.submitted_at >= ?
                                           ORDER BY m.submitted_at DESC, m.rowid DESC LIMIT 1""", (user_id, FEVER, r["created_at"])).fetchone()
                    self_tracked[-1]["advice"] |= {"sent": sent[0] if sent else None, "from_38": float(r["value"]) >= 38}
            if metric == "Weight":
                self_tracked[-1]["changes"] = weight_changes(conn, user_id, r)


    # QA BUG-04 (D-122 proposed): a value the mother reported after the visit (assigned or not, D-175) is newer than the
    # visit's; Home shows it first, with its own THRESHOLD_RULE label, time and source, and the visit's value under it.
    # A metric that visit did not measure has no newer value, so her last report counts whatever its date (D-145).
    for row in visit_rows:
        if row["metric"] not in GROUP2:
            continue
        since = visit["visit_date"] if visit and row["value"] else None
        r = conn.execute("""SELECT * FROM HEALTH_METRIC_RECORD WHERE user_id = ? AND metric = ? AND source <> 'From visit'
                            AND (? IS NULL OR measured_at > ?) ORDER BY measured_at DESC, created_at DESC LIMIT 1""",
                         (user_id, row["metric"], since, since)).fetchone()
        if r:
            row["reported"] = {"value": _with_unit(r["value"], r["unit"]), "at": r["measured_at"], "source": r["source"],
                               "label": thresholds.evaluate(conn, r["metric"], r["value"], r["glucose_context"])}

    return {"visit_date": visit["visit_date"] if visit else None, "visit_rows": visit_rows, "instructions": list(assigned), "assigned": assigned,
            "handling": len(open_cases), "latest_status": open_cases[0]["status"] if open_cases else None,
            "self_tracked": self_tracked}


def weight_changes(conn: sqlite3.Connection, user_id: str, latest: sqlite3.Row) -> list[dict]:
    """Lecturer review 09/12 (D-127, proposed): after she enters her weight the mother sees how it moved — since her
    previous entry and since the weight measured at her latest visit. Facts only: no label and no report (HLT BR-003);
    a weight-gain rule needs a THRESHOLD_RULE row confirmed by the SME (spec-HLT §10)."""
    out = []
    for kind, row in (
        ("previous", conn.execute("""SELECT value, measured_at FROM HEALTH_METRIC_RECORD WHERE user_id = ? AND metric = 'Weight'
                                     AND source = 'Self-entered' AND measured_at < ? ORDER BY measured_at DESC LIMIT 1""",
                                  (user_id, latest["measured_at"])).fetchone()),
        ("visit", conn.execute("""SELECT value, measured_at FROM HEALTH_METRIC_RECORD WHERE user_id = ? AND metric = 'Weight'
                                  AND source = 'From visit' ORDER BY measured_at DESC LIMIT 1""", (user_id,)).fetchone()),
    ):
        try:
            delta = float(latest["value"]) - float(row["value"]) if row else None
        except ValueError:
            delta = None
        if delta is not None:
            out.append({"kind": kind, "delta": f"{delta:+.1f}", "at": row["measured_at"]})
    return out
