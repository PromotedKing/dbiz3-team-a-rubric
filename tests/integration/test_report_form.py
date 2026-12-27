"""T017 — US-1 scenarios 1 - 3; ALR FR-010 - FR-013, BR-006 (S-027 and S-025A)."""
from .helpers import bp_form, counts
from .helpers import vi


def test_instructions_page_lists_active_metrics_and_symptoms(client, user_id):
    u01 = user_id("tci-000123")
    page = client.get(f"/m/{u01}/instructions").text
    assert vi("Blood pressure") in page and vi("Blood glucose") in page
    assert vi("+ Report metric") in page and vi("+ Report symptoms") in page


def test_change_metric_lists_every_group_2_metric_plus_symptom_mode(client, user_id):
    u01 = user_id("tci-000123")
    page = client.get(f"/m/{u01}/report", params={"metric": "Blood pressure"}).text
    assert 'value="Blood pressure"' in page and 'value="Blood glucose"' in page and 'value="Symptom"' in page
    assert 'value="Urine protein"' in page                         # D-164 (proposed): ALR-02 revised


def test_instruction_note_only_for_an_assigned_metric(client, user_id, protein_instruction_mother):
    u05 = user_id("tci-000126")
    page = client.get(f"/m/{u05}/report", params={"metric": "Urine protein"}).text
    assert 'value="Urine protein"' in page and 'value="Blood pressure"' in page


def test_instruction_box_shown_for_a_metric_hidden_in_symptom_mode(client, user_id):
    u01 = user_id("tci-000123")
    note = "Measure twice a day, morning and evening"  # W01 note
    assert vi(note) in client.get(f"/m/{u01}/report", params={"metric": "Blood pressure"}).text
    assert vi(note) not in client.get(f"/m/{u01}/report", params={"metric": "Symptom"}).text


def test_threshold_card_comes_from_threshold_rule(client, db, user_id, protein_instruction_mother):
    u01, u05 = user_id("tci-000123"), user_id("tci-000126")
    assert "140/90 mmHg" in client.get(f"/m/{u01}/report", params={"metric": "Blood pressure"}).text
    assert "7.8 mmol/L" in client.get(f"/m/{u01}/report", params={"metric": "Blood glucose", "glucose_context": "post_1h"}).text
    assert "1+" in client.get(f"/m/{u05}/report", params={"metric": "Urine protein"}).text
    assert "data-threshold-card" not in client.get(f"/m/{u01}/report", params={"metric": "Symptom"}).text
    db.execute("UPDATE THRESHOLD_RULE SET threshold_values = '150' WHERE metric = 'Blood pressure' AND component = 'systolic'")
    assert "150/90 mmHg" in client.get(f"/m/{u01}/report", params={"metric": "Blood pressure"}).text


def test_mother_without_instructions_can_report_a_metric(client, db, user_id):
    """D-164 (proposed): ALR-02 revised; the report has no watch-flag and is still checked against THRESHOLD_RULE."""
    u06 = user_id("tci-000128")
    page = client.get(f"/m/{u06}/report", params={"metric": "Blood pressure"}).text
    assert 'value="Blood pressure"' in page and 'value="Urine protein"' in page
    r = client.post(f"/m/{u06}/report", data=bp_form(150, 95, ["No symptoms"]))
    assert r.status_code == 303
    row = db.execute("SELECT watch_flag_id FROM METRIC_REPORT WHERE user_id = ? ORDER BY submitted_at DESC, rowid DESC LIMIT 1", (u06,)).fetchone()
    assert row[0] is None
