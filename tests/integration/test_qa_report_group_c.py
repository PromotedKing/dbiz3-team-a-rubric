"""QA report of 17/12/2026, group C (D-123, proposed): thresholds, ranges and symptoms set from published sources.

Every new THRESHOLD_RULE row is "Pending SME": the values come from ACOG, NICE, ADA, CDC, WHO, RCOG and MEOWS, not from a
Thu Cuc doctor (ALR §5.2 BR-004a). The tests read the rows, so a doctor who changes a row changes the result (hard rule 7)."""
from datetime import date

from mb360.acc import setup
from mb360.alr import thresholds
from mb360.cli import actions, queue
from tests.cli_helpers import NOW, RPT010, case_by_code, case_row, mild_case, reply

from .helpers import bp_form, case_of, counts, latest_report, vi

D123 = ["Fewer fetal movements than usual", "Contractions before 37 weeks", "Fever of 38 °C or higher", "Fits or fainting",
        "Difficulty breathing or chest pain", "Sudden swelling of the face or hands", "Pain in the upper abdomen or under the ribs"]
NURSE = "Trần Thị B"


def _report(client, uid, data):
    return client.post(f"/m/{uid}/report", data=data)


def _row(db, value):
    return db.execute("SELECT * FROM THRESHOLD_RULE WHERE threshold_values = ?", (value,)).fetchone()


# Every new row is research-based and still waits for a doctor ----------------------------------------------------------------

def test_new_rows_are_pending_sme_and_name_their_source(db):
    rows = db.execute("SELECT * FROM THRESHOLD_RULE WHERE effective_from = '2026-12-17'").fetchall()
    assert len(rows) == 15
    assert {r["confirmation_status"] for r in rows} == {"Pending SME"}
    assert all(r["source"] for r in rows)
    assert {r["purpose"] for r in rows} == {"Report check", "Severe check", "Advice", "Valid range"}
    assert "ACOG" in _row(db, "160")["source"] and "ADA" in _row(db, "3.9")["source"]


# BUG-08: a severe level ------------------------------------------------------------------------------------------------------

def test_severe_range_from_threshold_rule(db):
    assert thresholds.severe(db, "Blood pressure", "160/100") and thresholds.severe(db, "Blood pressure", "150/110")
    assert not thresholds.severe(db, "Blood pressure", "159/109")
    assert thresholds.severe(db, "Blood glucose", "2.9", "fasting") and not thresholds.severe(db, "Blood glucose", "3.0", "post_1h")
    db.execute("UPDATE THRESHOLD_RULE SET threshold_values = '170' WHERE purpose = 'Severe check' AND component = 'systolic'")
    assert not thresholds.severe(db, "Blood pressure", "165/100")          # hard rule 7: the row decides, not the code


def test_a_severe_reading_gets_the_danger_card_on_the_alert_and_goes_first(client, db, user_id, staff_id):
    uid = user_id("tci-000126")
    r = _report(client, uid, bp_form(165, 112, ["No symptoms"]))
    assert r.headers["location"].endswith("/alert")
    page = client.get(r.headers["location"]).text
    assert "data-alarm-card" in page and vi("You need to be checked right away") in page
    case = case_of(db, latest_report(db, uid)["report_id"])["case_id"]
    rows = queue.list_cases(db, viewer=staff_id(NURSE))
    mine = next(r for r in rows if r["case_id"] == case)
    assert mine["severe"] and mine["alarm"] and queue.priority_rank(mine) == 0
    nurse_page = client.get(f"/staff/{staff_id(NURSE)}/cases/{case}").text
    assert "data-severe" in nurse_page and vi("Severe range") in nurse_page


def test_an_above_threshold_reading_below_the_severe_range_has_no_danger_card(client, user_id):
    uid = user_id("tci-000126")
    page = client.get(_report(client, uid, bp_form(145, 92, ["No symptoms"])).headers["location"]).text
    assert "data-alarm-card" not in page


# BUG-09: low values; temperature and heart rate ----------------------------------------------------------------------------

def test_low_values_are_below_threshold(db):
    assert thresholds.evaluate(db, "Blood pressure", "85/55") == thresholds.BELOW
    assert thresholds.evaluate(db, "Blood pressure", "90/60") == thresholds.NORMAL      # "<": 90 itself is not low
    assert thresholds.evaluate(db, "Blood glucose", "3.5", "post_2h") == thresholds.BELOW
    assert thresholds.evaluate(db, "Blood glucose", "3.9", "fasting") == thresholds.NORMAL
    assert thresholds.evaluate(db, "Blood pressure", "150/95") == thresholds.ABOVE        # high rows unchanged


def test_a_low_reading_opens_a_case_without_the_word_alert(client, db, user_id, staff_id):
    uid = user_id("tci-000126")
    r = _report(client, uid, bp_form(85, 55, ["No symptoms"]))
    assert "/alert" not in r.headers["location"]                                          # BR-010: "Alert" is above only
    case = case_of(db, latest_report(db, uid)["report_id"])
    assert case["case_source"] == "Metric report" and case["status"] == "Not viewed"
    page = client.get(r.headers["location"]).text
    assert vi("Below threshold") in page
    assert actions.must_escalate(db, case["case_id"]) == "below"
    assert "close" not in actions.allowed(db, case["case_id"], staff_id(NURSE))


def test_fever_gives_a_hint_but_no_report(client, db, user_id):
    uid = user_id("tci-000123")
    before = counts(db)
    r = client.post(f"/m/{uid}/self-tracked", data={"temperature": "38,5", "temperature_at": "2026-09-27T09:00"})
    assert r.status_code == 303
    page = client.get(r.headers["location"]).text
    assert 'data-advice="Temperature"' in page
    assert vi("A temperature of {limit} {unit} or higher is a fever in pregnancy.", limit="38,0", unit="°C") in page
    assert counts(db)["METRIC_REPORT"] == before["METRIC_REPORT"] and counts(db)["CARE_CASE"] == before["CARE_CASE"]   # HLT BR-003


def test_a_fast_heart_rate_gives_the_general_hint(client, user_id):
    uid = user_id("tci-000123")
    r = client.post(f"/m/{uid}/self-tracked", data={"heart_rate": "130", "heart_rate_at": "2026-09-27T09:00"})
    page = client.get(r.headers["location"]).text
    assert 'data-advice="Heart rate"' in page and vi("This value is outside the usual range at rest.") in page


def test_a_normal_temperature_gives_no_hint(client, user_id):
    uid = user_id("tci-000123")
    r = client.post(f"/m/{uid}/self-tracked", data={"temperature": "37,2", "temperature_at": "2026-09-27T09:00"})
    assert "data-advice" not in client.get(r.headers["location"]).text


# BUG-13: the symptom list ------------------------------------------------------------------------------------------------------

def test_each_new_symptom_is_an_alarm_sign(client, db, user_id):
    uid = user_id("tci-000133")
    for symptom in D123:
        r = _report(client, uid, {"metric": "Symptom", "measured_at": "2026-09-27T09:00", "symptoms": [symptom]})
        assert r.status_code == 303, symptom
        assert "data-alarm-card" in client.get(r.headers["location"]).text, symptom
        assert case_of(db, latest_report(db, uid)["report_id"])["status"] == "Not viewed"


def test_the_form_lists_the_new_symptoms(client, user_id):
    page = client.get(f"/m/{user_id('tci-000133')}/report?metric=Symptom").text
    for symptom in D123:
        assert vi(symptom) in page


# BUG-14 / BUG-15: impossible values and old dates ------------------------------------------------------------------------------

def test_impossible_blood_pressure_is_refused(client, db, user_id):
    uid = user_id("tci-000126")
    before = counts(db)
    r = _report(client, uid, bp_form(1200, 80, ["No symptoms"]))
    assert r.status_code == 422 and vi("Check the value: it is outside {low}–{high} {unit}.", low="50", high="300", unit="mmHg") in r.text
    assert _report(client, uid, bp_form(120, 130, ["No symptoms"])).status_code == 422          # diastolic above systolic
    assert counts(db) == before


def test_a_date_before_the_pregnancy_is_refused(client, db, user_id):
    uid = user_id("tci-000126")
    form = bp_form(120, 80, ["No symptoms"]) | {"measured_at": "2025-01-01T09:00"}
    r = _report(client, uid, form)
    assert r.status_code == 422 and vi("The measured time cannot be before this pregnancy began.") in r.text


def test_584_kg_is_refused_on_self_tracked_and_setup(client, db, user_id):
    r = client.post(f"/m/{user_id('tci-000123')}/self-tracked", data={"weight": "584", "weight_at": "2026-09-27T09:00"})
    assert r.status_code == 422
    errors = setup.validate({"date_type": "EDD", "date": "2027-02-01", "weight_kg": "584"}, date(2026, 9, 27),
                            thresholds.valid_ranges(db))
    assert "weight_kg" in errors
    assert "weight_kg" not in setup.validate({"date_type": "EDD", "date": "2027-02-01", "weight_kg": "58,4"}, date(2026, 9, 27),
                                             thresholds.valid_ranges(db))


# BUG-33: which cases need a doctor; no closing without a reply ---------------------------------------------------------------

def test_a_nurse_cannot_close_an_alarm_symptom_case(db, staff_id):
    case, nurse = case_by_code(db, RPT010), staff_id(NURSE)          # "Severe headache, dizziness or blurred vision"
    reply(db, case, nurse)
    assert actions.must_escalate(db, case) == "alarm" and "close" not in actions.allowed(db, case, nurse)
    try:
        actions.close_case(db, case, nurse, NOW)
        raise AssertionError("closed")
    except actions.ActionError as e:
        assert e.status == 403
    assert case_row(db, case)["status"] != "Resolved"


def test_no_case_is_closed_without_a_reply(client, db, staff_id):
    case, nurse = mild_case(db), staff_id(NURSE)
    assert "close" not in actions.allowed(db, case, nurse)
    page = client.get(f"/staff/{nurse}/cases/{case}").text
    assert "data-no-reply" in page and f"/cases/{case}/close" not in page
    reply(db, case, nurse)
    assert "close" in actions.allowed(db, case, nurse)
