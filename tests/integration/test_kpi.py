"""D-113 (proposed): product measures read from the data (kpi.py) and the staff "Measures" page."""
import re
from datetime import timedelta

from mb360 import clock, kpi
from tests.integration.helpers import bp_form, vi

NOW = clock.SEED_NOW


def test_percentile_is_nearest_rank():
    assert kpi.percentile([], 50) is None
    assert kpi.percentile([5], 95) == 5
    assert kpi.percentile(list(range(1, 101)), 50) == 50 and kpi.percentile(list(range(1, 101)), 95) == 95


def _case_of_latest_report(db, uid):
    return db.execute("""SELECT c.case_id, c.created_at FROM CARE_CASE c JOIN METRIC_REPORT r ON r.report_id = c.metric_report_id
                         WHERE r.user_id = ? ORDER BY r.submitted_at DESC, r.rowid DESC LIMIT 1""", (uid,)).fetchone()


def test_above_threshold_response_time_against_alr_sc_001(client, db, user_id, staff_id):
    """A report above THRESHOLD_RULE with no response after 45 min is late; answered after 10 min it is within target."""
    u09 = user_id("tci-000126")
    before = kpi.care(db, NOW + timedelta(minutes=45), 0)
    client.post(f"/m/{u09}/report", data=bp_form(150, 95, ["No symptoms"]))
    late = kpi.care(db, NOW + timedelta(minutes=45), 0)
    assert late["above"] == before["above"] + 1
    assert late["above_overdue_open"] == before["above_overdue_open"] + 1
    assert late["above_counted"] == before["above_counted"] + 1

    case_id, created = _case_of_latest_report(db, u09)
    db.execute("""INSERT INTO STAFF_RESPONSE (response_id, case_id, responder_id, responder_role, template_id, custom_text, sent_at)
                  VALUES ('00000000-0000-0000-0000-0000000000aa', ?, ?, 'Nurse', NULL, 'Mẹ nghỉ ngơi và đo lại sau 15 phút.', ?)""",
               (case_id, staff_id("Trần Thị B"), "2026-09-27 10:10"))
    answered = kpi.care(db, NOW + timedelta(minutes=45), 0)
    assert answered["above_within_target"] == before["above_within_target"] + 1
    assert answered["above_overdue_open"] == before["above_overdue_open"]


def test_a_report_below_threshold_is_not_counted_as_above(client, db, user_id):
    u09 = user_id("tci-000126")
    before = kpi.care(db, NOW, 0)["above"]
    client.post(f"/m/{u09}/report", data=bp_form(120, 80, ["Palpitations"]))
    assert kpi.care(db, NOW, 0)["above"] == before


def test_chatbot_measures_follow_the_routing(client, db, user_id):
    uid = user_id("tci-000123")
    before = kpi.chatbot(db, NOW, 0)
    client.post(f"/m/{uid}/chat", data={"text": "tôi cần y tá"})
    client.post(f"/m/{uid}/chat", data={"text": "Cách nấu phở bò"})
    after = kpi.chatbot(db, NOW, 0)
    assert after["questions"] == before["questions"] + 2
    assert after["handoff_offered"] == before["handoff_offered"] + 1
    assert after["by_intent"].get("out_of_scope", 0) == before["by_intent"].get("out_of_scope", 0) + 1
    assert set(after["by_intent"]) <= set(kpi.INTENTS)


def test_windows_leave_out_older_rows(db):
    assert kpi.care(db, NOW, 7)["cases"] <= kpi.care(db, NOW, 30)["cases"] <= kpi.care(db, NOW, 0)["cases"]


def test_measures_page(client, staff_id):
    nurse = staff_id("Hoàng Thị Yến")       # D-171 (proposed): "Measures" sits in the head nurse's menu, under "Follow-up"
    page = client.get(f"/staff/{nurse}/metrics").text
    assert 'href="/staff/' + nurse + '/metrics" class="on"' in page
    for key in ("above-within-target", "overdue", "agreed", "set-up", "answered"):
        assert f'data-kpi="{key}"' in page
    assert vi("Above-threshold cases answered within {m} min", m=30) in page
    doctor = client.get(f"/staff/{staff_id('Nguyễn Văn A')}/metrics").text              # D-183: this page stays for the others
    assert 'data-kpi="handoff"' in doctor and vi("Answered within {m} min", m=30) in doctor
    assert "Cảnh báo" not in page                                     # the word Alert stays on S-028 (ALR BR-010)
    assert client.get(f"/staff/{nurse}/metrics?days=7").status_code == 200
    assert 'aria-current="page">' + vi("Last 30 days") in client.get(f"/staff/{nurse}/metrics?days=999").text
    assert f'href="/staff/{nurse}/metrics"' in client.get(f"/staff/{nurse}/dashboard").text


def test_measures_name_no_mother(client, db, staff_id):
    page = client.get(f"/staff/{staff_id('Trần Thị B')}/metrics").text
    for (name,) in db.execute("SELECT full_name FROM USER_ACCOUNT"):
        assert name not in page


def test_adherence_and_above_threshold_share(client, db, user_id):
    """Measures taken from the remote blood-pressure programmes (docs/build/measurement-plan.md §7)."""
    u09 = user_id("tci-000126")
    before = kpi.mothers(db, NOW, 0)
    client.post(f"/m/{u09}/report", data=bp_form(150, 95, ["No symptoms"]))
    client.post(f"/m/{u09}/report", data=bp_form(118, 76, ["No symptoms"]))
    after = kpi.mothers(db, NOW, 0)
    assert after["metric_reports"] == before["metric_reports"] + 2
    assert after["metric_reports_above"] == before["metric_reports_above"] + 1
    assert 0 <= after["flagged_reporting"] <= after["flagged"]
    assert db.execute("SELECT 1 FROM WATCH_FLAG WHERE user_id = ? AND metric = 'Blood pressure' AND active = 1", (u09,)).fetchone()
    assert after["flagged_reporting"] >= 1                         # she was asked to watch blood pressure and reported it
