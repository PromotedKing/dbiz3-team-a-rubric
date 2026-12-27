"""ALR BR-004 / BR-005: threshold check, read from THRESHOLD_RULE (never hard-coded — AGENTS.md hard rule 7).

D-123 (proposed, 17/12/2026, research-based, every new row Pending SME): low "Report check" rows (operator <),
"Severe check" rows, "Advice" rows for self-entered values and "Valid range" rows for typing mistakes."""
import sqlite3

NORMAL, ABOVE, NOT_ASSESSED = "Normal", "Above threshold", "Not assessed"
BELOW = "Below threshold"        # D-123 (proposed, QA BUG-09): a reading under a low row of THRESHOLD_RULE
GLUCOSE_LABELS = {"fasting": "Fasting", "post_1h": "1 h after meal", "post_2h": "2 h after meal"}
FLAGGED = (ABOVE, BELOW)         # a label that opens a case whatever the symptoms (BR-008 branch 1)

# Order of the dipstick scale (ALR FR-013); the threshold level itself comes from THRESHOLD_RULE.
URINE_SCALE = ["Negative", "Trace", "1+", "2+", "3+"]


def rules(conn: sqlite3.Connection, metric: str, glucose_context: str | None = None) -> list[sqlite3.Row]:
    """THRESHOLD_RULE rows used for the report check of one metric (and blood-glucose timing)."""
    return conn.execute(
        """SELECT * FROM THRESHOLD_RULE
           WHERE metric = ? AND purpose = 'Report check' AND operator = '≥' AND COALESCE(glucose_context, '') = ?""",
        (metric, glucose_context or ""),
    ).fetchall()


def _rows(conn: sqlite3.Connection, metric: str, purpose: str, glucose_context: str | None = None,
          operators: tuple[str, ...] = ("≥", ">", "<")) -> list[sqlite3.Row]:
    """D-123 rows of one purpose; a blood-glucose row with no timing applies to every timing."""
    marks = ", ".join("?" for _ in operators)
    return conn.execute(
        f"""SELECT * FROM THRESHOLD_RULE
            WHERE metric = ? AND purpose = ? AND operator IN ({marks}) AND COALESCE(glucose_context, '') IN (?, '')
            ORDER BY rule_id""",
        (metric, purpose, *operators, glucose_context or ""),
    ).fetchall()


def evaluate(conn: sqlite3.Connection, metric: str, value: str | None, glucose_context: str | None = None) -> str:
    if metric == "Symptom":
        return NOT_ASSESSED
    rows = rules(conn, metric, glucose_context)
    if not rows:
        raise LookupError(f"no THRESHOLD_RULE for {metric} {glucose_context or ''}".strip())
    hits = [_meets(row, metric, str(value)) for row in rows]
    combine = rows[0]["combine"] or "any"
    over = any(hits) if combine == "any" else all(hits)
    if over:
        return ABOVE
    if any(_meets(row, metric, str(value)) for row in _rows(conn, metric, "Report check", glucose_context, ("<",))):
        return BELOW
    return NORMAL


def severe(conn: sqlite3.Connection, metric: str, value: str | None, glucose_context: str | None = None) -> bool:
    """D-123 (proposed, QA BUG-08): the value is in the severe range of a "Severe check" row (any row is enough)."""
    if value is None or metric not in ("Blood pressure", "Blood glucose"):
        return False
    return any(_meets(row, metric, str(value)) for row in _rows(conn, metric, "Severe check", glucose_context))


def advice(conn: sqlite3.Connection, metric: str, value: str | None) -> list[sqlite3.Row]:
    """D-123 (proposed, QA BUG-09): "Advice" rows a self-entered value meets. Shown as a hint only: a group 1 value is
    never threshold-checked into a label and never creates a report (HLT BR-003)."""
    if value is None:
        return []
    return [row for row in _rows(conn, metric, "Advice") if _meets(row, metric, str(value))]


def valid_range(conn: sqlite3.Connection, metric: str, component: str | None = None) -> tuple[float, float] | None:
    """D-123 (proposed, QA BUG-14): the "Valid range" row of a metric (or a blood-pressure component), or None."""
    row = conn.execute(
        """SELECT threshold_values FROM THRESHOLD_RULE
           WHERE metric = ? AND purpose = 'Valid range' AND COALESCE(component, '') = ?""",
        (metric, component or ""),
    ).fetchone()
    if row is None:
        return None
    low, high = row[0].split("–")
    return float(low), float(high)


def valid_ranges(conn: sqlite3.Connection) -> dict:
    """Every valid range by field name of the forms (S-025A, S-024, S-007)."""
    out = {"systolic": valid_range(conn, "Blood pressure", "systolic"),
           "diastolic": valid_range(conn, "Blood pressure", "diastolic"),
           "glucose": valid_range(conn, "Blood glucose"),
           "weight": valid_range(conn, "Weight"),
           "temperature": valid_range(conn, "Temperature"),
           "heart_rate": valid_range(conn, "Heart rate")}
    return {k: v for k, v in out.items() if v is not None}


def _meets(row: sqlite3.Row, metric: str, value: str) -> bool:
    op, limit = row["operator"], row["threshold_values"]
    if op not in ("≥", ">", "<"):
        raise ValueError(f"operator {op} is not a check")
    if metric == "Blood pressure":
        systolic, diastolic = (int(x) for x in value.split("/"))
        measured, bound = (systolic if row["component"] == "systolic" else diastolic), int(limit)
    elif metric == "Urine protein":
        measured, bound = URINE_SCALE.index(value), URINE_SCALE.index(limit)
    else:
        measured, bound = float(value), float(limit)
    return measured >= bound if op == "≥" else measured > bound if op == ">" else measured < bound


def live_rules(conn: sqlite3.Connection, metric: str) -> dict:
    """The same THRESHOLD_RULE rows for the live hint while the mother types on S-025A; the server still decides on submit."""
    if metric == "Blood pressure":
        return {r["component"]: float(r["threshold_values"]) for r in rules(conn, metric)}
    if metric == "Blood glucose":
        return {c: float(r[0]["threshold_values"]) for c in ("fasting", "post_1h", "post_2h") if (r := rules(conn, metric, c))}
    if metric == "Urine protein":
        limit = rules(conn, metric)[0]["threshold_values"]
        return {"above": URINE_SCALE[URINE_SCALE.index(limit):]}
    return {}


def card_text(conn: sqlite3.Connection, metric: str, glucose_context: str | None = None) -> str | None:
    """Text of the threshold card on S-025A, built from the same rows (US-1 scenario 3)."""
    rows = rules(conn, metric, glucose_context)
    if not rows:
        return None
    unit = rows[0]["unit"]
    if metric == "Blood pressure":
        by = {r["component"]: r["threshold_values"] for r in rows}
        return f"Above threshold when ≥ {by['systolic']}/{by['diastolic']} {unit}"
    suffix = "" if unit in (None, "", "—") else f" {unit}"
    return f"Above threshold when ≥ {rows[0]['threshold_values']}{suffix}"
