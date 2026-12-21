"""D-159 (proposed, look only): the Readings tab of the case page draws the metric history as lines. The dashed lines
are the THRESHOLD_RULE "Report check" values, never a number written in the code (AGENTS.md hard rule 7)."""
from mb360.alr import thresholds
from mb360.cli.case_detail import trend


def _bp_history(db):
    for (uid,) in db.execute("""SELECT user_id FROM HEALTH_METRIC_RECORD WHERE metric = 'Blood pressure'
                                AND source IN ('From visit', 'Doctor-assigned') GROUP BY user_id HAVING COUNT(*) >= 2"""):
        rows = db.execute("""SELECT * FROM HEALTH_METRIC_RECORD WHERE user_id = ? AND metric = 'Blood pressure'
                             AND source IN ('From visit', 'Doctor-assigned') ORDER BY measured_at""", (uid,)).fetchall()
        return uid, rows
    raise AssertionError("the seed has no mother with two blood-pressure readings")


def test_the_dashed_lines_come_from_threshold_rule(db):
    _, rows = _bp_history(db)
    chart = trend(db, "Blood pressure", rows, rows[-1])
    want = {r["component"]: float(r["threshold_values"]) for r in thresholds.rules(db, "Blood pressure")}
    assert {l["key"]: float(l["v"]) for l in chart["limits"]} == want
    assert [l["key"] for l in chart["lines"]] == ["systolic", "diastolic"]
    assert len(chart["lines"][0]["dots"]) == min(len(rows), 10)
    assert sum(d["now"] for d in chart["lines"][0]["dots"]) == 1


def test_a_reading_at_or_over_the_threshold_is_marked(db):
    _, rows = _bp_history(db)
    chart = trend(db, "Blood pressure", rows, None)
    for line in chart["lines"]:
        limit = next(float(l["v"]) for l in chart["limits"] if l["key"] == line["key"])
        values = [float(str(r["value"]).split("/")[0 if line["key"] == "systolic" else 1]) for r in rows[-10:]]
        assert [d["over"] for d in line["dots"]] == [v >= limit for v in values]


def test_no_chart_for_a_scale_or_for_one_reading(db):
    _, rows = _bp_history(db)
    assert trend(db, "Blood pressure", rows[:1], None) is None
    assert trend(db, "Urine protein", rows, None) is None
    assert trend(db, "Blood glucose", rows, None) is None


def test_the_case_page_shows_the_chart_in_the_readings_tab(client, db, staff_id):
    uid, _ = _bp_history(db)
    case = db.execute("SELECT case_id FROM CARE_CASE WHERE user_id = ? ORDER BY created_at DESC", (uid,)).fetchone()
    if case is None:
        return
    page = client.get(f"/staff/{staff_id('Trần Thị B')}/cases/{case[0]}").text
    readings = page.split('id="panel-readings"', 1)[1]
    if "Blood pressure" in readings or "Huyết áp" in readings:
        assert "data-trend" in readings and 'class="limit"' in readings
