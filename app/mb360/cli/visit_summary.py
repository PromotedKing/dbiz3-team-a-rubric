"""CLI FR-050, BR-032 (D-220, proposed): the mother's past visits summed up for her doctor, on one card.

The app puts it together from the record each time the page opens: no AI, nothing sent, nothing stored (BOT BR-001 stays as it
is). Every line names the visit it comes from."""
import sqlite3

from ..alr import thresholds

ORDER = ("Blood pressure", "Blood glucose", "Urine protein", "Fetal heart rate", "Weight")
FETUS = (("Fetal length", "fetal_length", "cm"), ("Estimated weight", "estimated_fetal_weight", "g"))


def _words(visit: sqlite3.Row) -> list[str]:
    """The conclusion and the doctor's note; the conclusion only once when the note repeats it."""
    said = [visit[key].strip() for key in ("conclusion", "doctor_note") if visit[key]]
    return said[1:] if len(said) == 2 and said[0].rstrip(".").lower() in said[1].lower() else said


def build(conn: sqlite3.Connection, user_id: str) -> dict | None:
    """None with fewer than two visits, where there is nothing to sum up."""
    visits = conn.execute("SELECT * FROM VISIT WHERE user_id = ? ORDER BY visit_date, rowid", (user_id,)).fetchall()
    if len(visits) < 2:
        return None
    series: dict[tuple, list[dict]] = {}
    for v in visits:
        at = {"week": v["gestational_week"], "date": v["visit_date"]}
        for m in conn.execute("SELECT * FROM HEALTH_METRIC_RECORD WHERE visit_id = ? ORDER BY metric, measured_at", (v["visit_id"],)):
            rated = thresholds.rules(conn, m["metric"], m["glucose_context"])          # weight, fetal heart rate: no threshold in the app
            label = thresholds.evaluate(conn, m["metric"], m["value"], m["glucose_context"]) if rated else None
            series.setdefault((m["metric"], m["glucose_context"]), []).append(
                at | {"value": m["value"], "unit": m["unit"], "label": label if label in thresholds.FLAGGED else None})
        for metric, key, unit in FETUS:
            if v[key] is not None:
                series.setdefault((metric, None), []).append(at | {"value": f"{v[key]:g}", "unit": unit, "label": None})
    rank = {m: i for i, m in enumerate(ORDER)}
    metrics = [{"metric": metric, "context": context, "count": len(rows),
                "shown": [r for i, r in enumerate(rows) if i in (0, len(rows) - 1) or r["label"]]}      # first, latest, and every one outside
               for (metric, context), rows in sorted(series.items(), key=lambda s: rank.get(s[0][0], len(rank)))]
    return {"n": len(visits), "first": visits[0], "last": visits[-1], "metrics": metrics,
            "rated": any(thresholds.rules(conn, m, c) for m, c in series), "outside": sum(r["label"] is not None for rows in series.values() for r in rows),
            "said": [{"week": v["gestational_week"], "date": v["visit_date"], "words": words} for v in reversed(visits) if (words := _words(v))]}
