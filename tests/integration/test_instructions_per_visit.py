"""D-175 — Doctor's instructions follow each visit: CLI FR-025, FR-048, FR-008, BR-030; ALR FR-011, FR-020, FR-022; HLT BR-010."""
import re
from datetime import timedelta
from uuid import uuid4

import pytest

from mb360 import ui
from mb360.cli import actions, instructions
from tests.cli_helpers import NOW
from tests.integration.helpers import bp_form, latest_report, vi

MOTHER, DOCTOR, NURSE = "tci-000126", "Phạm Quốc Dũng", "Trần Thị B"


def visit(db, user, day):
    vid = str(uuid4())
    db.execute("""INSERT INTO VISIT (visit_id, user_id, visit_date, facility, visit_type, gestational_week)
                  VALUES (?, ?, ?, 'Thu Cuc', 'Routine', 28)""", (vid, user, day))
    db.commit()
    return vid


def reading(db, user, value, at="2026-09-26 20:00"):
    db.execute("""INSERT INTO HEALTH_METRIC_RECORD (record_id, user_id, metric, metric_group, value, unit, measured_at, source,
                      gestational_week, created_at) VALUES (?, ?, 'Blood pressure', 'Group 2', ?, 'mmHg', ?, 'Doctor-assigned', 28, ?)""",
               (str(uuid4()), user, value, at, at))
    db.commit()


def active(db, user):
    return {f["metric"]: f for f in db.execute("SELECT * FROM WATCH_FLAG WHERE user_id = ? AND active = 1", (user,))}


def notices(db, user):
    return db.execute("SELECT * FROM NOTIFICATION WHERE user_id = ? AND type = 'Instruction reminder' ORDER BY rowid", (user,)).fetchall()


@pytest.fixture
def ward(db, user_id, staff_id, assigned_mother):
    """A mother in the doctor's care with one active instruction (blood pressure) and a visit after it."""
    user = user_id(MOTHER)
    db.execute("DELETE FROM NOTIFICATION WHERE user_id = ?", (user,))
    vid = visit(db, user, "2026-09-26")
    return {"user": user, "doctor": staff_id(DOCTOR), "nurse": staff_id(NURSE), "visit": vid, "flag": active(db, user)["Blood pressure"]}


def test_continue_writes_a_new_row_for_the_latest_visit_and_tells_nobody(db, ward):
    old = ward["flag"]
    instructions.save_review(db, ward["user"], ward["doctor"], NOW, [{"action": "Continue", "flag_id": old["flag_id"]}])
    new = active(db, ward["user"])["Blood pressure"]
    assert new["flag_id"] != old["flag_id"] and new["visit_id"] == ward["visit"]
    assert (new["note"], new["template_id"], new["custom_text"]) == (old["note"], old["template_id"], old["custom_text"])
    assert (new["flagged_by"], new["flagged_at"]) == (ward["doctor"], "2026-09-27")
    assert db.execute("SELECT active FROM WATCH_FLAG WHERE flag_id = ?", (old["flag_id"],)).fetchone()[0] == 0
    assert notices(db, ward["user"]) == []
    assert not instructions.review(db, ward["user"], NOW.date())["to_review"]


def test_a_report_keeps_the_guidance_she_saw(client, db, ward):
    """DM-15: an edit is a new row, so the earlier report still shows its own guidance."""
    db.execute("UPDATE WATCH_FLAG SET custom_text = 'Old guidance', template_id = NULL WHERE flag_id = ?", (ward["flag"]["flag_id"],))
    sent = client.post(f"/m/{ward['user']}/report", data=bp_form(150, 95, ["No symptoms"]))
    instructions.save_review(db, ward["user"], ward["doctor"], NOW,
                             [{"action": "Edit", "flag_id": ward["flag"]["flag_id"], "custom_text": "New guidance"}])
    page = client.get(sent.headers["location"]).text
    assert "Old guidance" in page and "New guidance" not in page


def test_several_changes_make_one_notice_whatever_the_switch(client, db, ward):
    db.execute("UPDATE NOTIFICATION_PREFERENCE SET watch_flag_reminder = 0 WHERE user_id = ?", (ward["user"],))
    instructions.save_review(db, ward["user"], ward["doctor"], NOW, [
        {"action": "Edit", "flag_id": ward["flag"]["flag_id"], "note": "Twice a day"},
        {"action": "Add", "metric": "Urine protein", "note": "Every morning"}])
    assert {m: f["visit_id"] for m, f in active(db, ward["user"]).items()}["Urine protein"] == ward["visit"]
    (n,) = notices(db, ward["user"])
    assert vi("Your doctor changed the metrics to watch") in client.get(f"/m/{ward['user']}/notices").text
    opened = client.get(f"/m/{ward['user']}/notices/{n['notification_id']}")
    assert opened.headers.get("location", "").endswith("/instructions") or "/instructions" in opened.text


def test_no_choice_changes_nothing(client, db, ward):
    r = client.post(f"/staff/{ward['doctor']}/mothers/{ward['user']}", data={})
    assert r.status_code == 303
    assert active(db, ward["user"])["Blood pressure"]["flag_id"] == ward["flag"]["flag_id"] and notices(db, ward["user"]) == []


def test_edit_without_a_change_is_a_continue(db, ward):
    f = ward["flag"]
    same = {"note": f["note"], "template_id": f["template_id"], "custom_text": f["custom_text"]}
    instructions.save_review(db, ward["user"], ward["doctor"], NOW, [{"action": "Edit", "flag_id": f["flag_id"], **same}])
    assert notices(db, ward["user"]) == [] and active(db, ward["user"])["Blood pressure"]["visit_id"] == ward["visit"]


def test_stop_needs_no_reason_when_the_newest_value_is_normal(client, db, ward):
    reading(db, ward["user"], "118/76", "2026-09-27 08:00")
    r = client.post(f"/staff/{ward['doctor']}/mothers/{ward['user']}", data={f"action_{ward['flag']['flag_id']}": "Stop"})
    assert r.status_code == 303 and "Blood pressure" not in active(db, ward["user"])
    assert len(notices(db, ward["user"])) == 1
    assert db.execute("SELECT staff_id FROM ACCESS_LOG WHERE action = 'instruction' AND user_id = ?", (ward["user"],)).fetchone()[0] == ward["doctor"]


def test_stop_above_threshold_must_be_confirmed(client, db, ward):
    reading(db, ward["user"], "150/95", "2026-09-27 08:00")
    url, choice = f"/staff/{ward['doctor']}/mothers/{ward['user']}", {f"action_{ward['flag']['flag_id']}": "Stop"}
    refused = client.post(url, data=choice)
    assert refused.status_code == 422 and vi(instructions.CONFIRM) in refused.text
    assert "Blood pressure" in active(db, ward["user"]) and notices(db, ward["user"]) == []
    assert client.post(url, data={**choice, f"confirm_{ward['flag']['flag_id']}": "1"}).status_code == 303
    assert "Blood pressure" not in active(db, ward["user"])


def test_a_refused_choice_saves_nothing_at_all(db, ward):
    reading(db, ward["user"], "150/95", "2026-09-27 08:00")
    with pytest.raises(actions.ActionError):
        instructions.save_review(db, ward["user"], ward["doctor"], NOW, [
            {"action": "Add", "metric": "Urine protein"}, {"action": "Stop", "flag_id": ward["flag"]["flag_id"]}])
    assert "Urine protein" not in active(db, ward["user"])


def test_a_choice_on_a_changed_instruction_is_refused(client, db, ward):
    instructions.save_review(db, ward["user"], ward["doctor"], NOW, [{"action": "Continue", "flag_id": ward["flag"]["flag_id"]}])
    r = client.post(f"/staff/{ward['doctor']}/mothers/{ward['user']}", data={f"action_{ward['flag']['flag_id']}": "Edit"})
    assert r.status_code == 409 and vi(instructions.CHANGED) in r.text


def test_list_shows_a_mother_without_a_case_newest_visit_first(client, db, ward):
    db.execute("UPDATE CARE_CASE SET status = 'Resolved', closed_at = '2026-09-27 09:59', closed_by = ? WHERE user_id = ?", (ward["doctor"], ward["user"]))
    page = client.get(f"/staff/{ward['doctor']}/mothers").text
    row = re.search(rf'data-mother="{ward["user"]}".*?</tr>', page, re.S).group(0)
    assert "26/09/2026" in row and vi("Instructions to review") in row and vi("Blood pressure") in row
    days = re.findall(r'data-visit="([\d-]*)"', page)
    assert days == sorted(days, reverse=True)
    instructions.save_review(db, ward["user"], ward["doctor"], NOW, [{"action": "Continue", "flag_id": ward["flag"]["flag_id"]}])
    page = client.get(f"/staff/{ward['doctor']}/mothers").text
    assert vi("Instructions to review") not in re.search(rf'data-mother="{ward["user"]}".*?</tr>', page, re.S).group(0)


def test_only_a_doctor_who_cares_for_her_may_review(client, db, ward):
    other = db.execute("SELECT staff_id FROM STAFF WHERE role = 'Doctor' AND staff_id <> ?", (ward["doctor"],)).fetchone()[0]
    db.execute("UPDATE STAFF SET on_duty = 0 WHERE staff_id = ?", (other,))
    db.execute("UPDATE CARE_CASE SET status = 'Resolved', closed_at = '2026-09-27 09:59', closed_by = ? WHERE user_id = ?", (ward["doctor"], ward["user"]))
    for staff in (ward["nurse"], other):
        assert client.get(f"/staff/{staff}/mothers/{ward['user']}").status_code == 403
        assert client.post(f"/staff/{staff}/mothers/{ward['user']}", data={f"action_{ward['flag']['flag_id']}": "Stop", f"confirm_{ward['flag']['flag_id']}": "1"}).status_code == 403
    assert client.get(f"/staff/{ward['nurse']}/mothers").status_code == 403
    assert "Blood pressure" in active(db, ward["user"])
    assert f"/staff/{ward['doctor']}/mothers\"" in client.get(f"/staff/{ward['doctor']}/dashboard").text
    assert "/mothers\"" not in client.get(f"/staff/{ward['nurse']}/dashboard").text


def test_report_without_an_instruction_is_self_entered_and_still_seen(client, db, ward):
    db.execute("UPDATE WATCH_FLAG SET active = 0 WHERE user_id = ?", (ward["user"],))
    client.post(f"/m/{ward['user']}/report", data=bp_form(151, 96, ["No symptoms"]))
    rep = latest_report(db, ward["user"])
    assert db.execute("SELECT source FROM HEALTH_METRIC_RECORD WHERE record_id = ?", (rep["health_metric_record_id"],)).fetchone()[0] == "Self-entered"
    case = db.execute("SELECT case_id FROM CARE_CASE WHERE metric_report_id = ?", (rep["report_id"],)).fetchone()[0]
    page = client.get(f"/staff/{ward['nurse']}/cases/{case}").text                   # FR-008: every Group 2 value
    assert page.count("151/96") >= 2 and vi("Self-entered") in page
    assert "151/96" in client.get(f"/m/{ward['user']}/home").text                    # her newest value


def test_report_form_has_one_order_for_every_mother(client, db, ward):
    db.execute("UPDATE WATCH_FLAG SET metric = 'Urine protein' WHERE flag_id = ?", (ward["flag"]["flag_id"],))
    page = client.get(f"/m/{ward['user']}/report").text
    tabs = re.findall(r'<button name="metric" value="([^"]+)"', page)
    assert tabs == ["Blood pressure", "Blood glucose", "Urine protein", "Symptom"]      # D-198: assigned or not
    db.execute("UPDATE WATCH_FLAG SET active = 0 WHERE user_id = ?", (ward["user"],))
    assert re.findall(r'<button name="metric" value="([^"]+)"', client.get(f"/m/{ward['user']}/report").text) == tabs


def test_mother_sees_the_date_of_each_instruction(client, db, ward):
    instructions.save_review(db, ward["user"], ward["doctor"], NOW, [{"action": "Continue", "flag_id": ward["flag"]["flag_id"]}])
    assert vi("Assigned {date} · Dr. {name}", date="27/09/2026", name=DOCTOR) in client.get(f"/m/{ward['user']}/instructions").text
    assert vi("Assigned {date}", date="27/09/2026") in client.get(f"/m/{ward['user']}/health").text


def test_the_pages_read_in_english(client, db, ward):
    client.cookies.set(ui.LANGUAGE_COOKIE, "en")
    assert "Mothers after a visit" in client.get(f"/staff/{ward['doctor']}/mothers").text
    page = client.get(f"/staff/{ward['doctor']}/mothers/{ward['user']}").text
    assert "Continue" in page and "Stop" in page and "Tiếp tục" not in page


@pytest.fixture
def missed(db, ward):
    """Assigned at her visit of week 28; she is now in week 32, past the routine check-up of week 30, with no new visit."""
    db.execute("UPDATE PREGNANCY_PROFILE SET edd = '2026-11-22' WHERE user_id = ?", (ward["user"],))
    db.execute("UPDATE VISIT SET visit_date = '2026-08-30' WHERE user_id = ?", (ward["user"],))
    vid = instructions.latest_visit(db, ward["user"], NOW.date())["visit_id"]
    db.execute("UPDATE WATCH_FLAG SET visit_id = ?, flagged_at = '2026-08-30' WHERE flag_id = ?", (vid, ward["flag"]["flag_id"]))
    db.commit()
    return ward


def test_an_old_instruction_is_marked_when_a_routine_checkup_passed_without_a_visit(client, db, missed):
    r = instructions.review(db, missed["user"], NOW.date())
    assert r["missed_week"] == 30 and not r["to_review"]
    mark = vi("Past the week {n} check-up, no new visit", n=30)
    page = client.get(f"/staff/{missed['doctor']}/mothers").text
    assert mark in re.search(rf'data-mother="{missed["user"]}".*?</tr>', page, re.S).group(0)
    assert re.search(r'data-mother="([^"]+)"', page).group(1) == missed["user"]       # first: she would be last by visit date
    assert mark in client.get(f"/staff/{missed['doctor']}/mothers/{missed['user']}").text
    assert "Blood pressure" in active(db, missed["user"])                             # a mark only: nothing ends by itself


def test_the_mark_waits_one_week_and_goes_when_the_doctor_continues(db, missed):
    assert instructions.review(db, missed["user"], NOW.date() - timedelta(days=7))["missed_week"] is None      # week 31
    instructions.save_review(db, missed["user"], missed["doctor"], NOW, [{"action": "Continue", "flag_id": missed["flag"]["flag_id"]}])
    assert instructions.review(db, missed["user"], NOW.date())["missed_week"] is None


def test_a_new_visit_replaces_the_mark(db, missed):
    visit(db, missed["user"], "2026-09-26")
    r = instructions.review(db, missed["user"], NOW.date())
    assert r["to_review"] and r["missed_week"] is None


def test_a_mother_never_seen_is_listed_once_a_checkup_passed(client, db, missed):
    db.execute("UPDATE VISIT SET visit_date = '2026-12-01' WHERE user_id = ?", (missed["user"],))       # nothing up to today
    db.execute("UPDATE WATCH_FLAG SET visit_id = NULL WHERE user_id = ?", (missed["user"],))
    page = client.get(f"/staff/{missed['doctor']}/mothers").text
    assert vi("No visit yet.") in re.search(rf'data-mother="{missed["user"]}".*?</tr>', page, re.S).group(0)


def test_settings_say_that_a_change_is_always_told(client, db, ward):
    """ACC Q25 (D-175): the switch stops the reminders, not the notice of a change, and the page says so."""
    assert vi("You are always told when your doctor changes the metrics to watch.") in client.get(f"/m/{ward['user']}/settings/notifications").text
