"""QA report of 17/12/2026, group B (D-122, proposed): the findings that needed a spec change, reproduced as reported.

Covered elsewhere: BUG-34 (tests/unit/test_cli_routing.py), BUG-10 validation (tests/unit/test_acc_setup.py)."""
import re
from datetime import datetime

from mb360.acc import entry, setup
from mb360.cli import actions, queue
from tests.acc_helpers import NOW, new_identity

from .helpers import bp_form, vi

ALARM = "Absence of fetal movement"


def _symptoms(*names):
    return {"metric": "Symptom", "measured_at": "2026-09-27T09:00", "symptoms": list(names)}


def _last_case(db, uid):
    return db.execute("SELECT case_id FROM CARE_CASE WHERE user_id = ? ORDER BY created_at DESC, rowid DESC LIMIT 1", (uid,)).fetchone()[0]


# BUG-01: an alarm symptom is told to go now -------------------------------------------------------------------------------

def test_an_alarm_symptom_gets_the_danger_card_first(client, user_id):
    uid = user_id("tci-000133")
    page = client.get(client.post(f"/m/{uid}/report", data=_symptoms(ALARM)).headers["location"]).text
    assert "data-alarm-card" in page and vi("You need to be checked right away") in page
    assert page.index("data-alarm-card") < page.index("data-sent")
    assert vi("Safety note") not in page and "alert" not in page.lower()          # "Alert" stays on S-028 (ALR BR-010)


def test_a_symptom_that_is_not_an_alarm_keeps_the_safety_note(client, user_id):
    uid = user_id("tci-000133")
    page = client.get(client.post(f"/m/{uid}/report", data=_symptoms("Palpitations")).headers["location"]).text
    assert "data-alarm-card" not in page and vi("Safety note") in page


# BUG-25: "sent" is not "done" ----------------------------------------------------------------------------------------------

def test_the_sent_box_explains_not_viewed_without_a_green_tick(client, user_id):
    uid = user_id("tci-000133")
    page = client.get(client.post(f"/m/{uid}/report", data=_symptoms("Palpitations")).headers["location"]).text
    box = re.search(r'<div class="sentbox" data-sent>.*?</div></div>', page, re.S).group(0)
    assert vi("Report submitted") in box and vi("Not viewed") in box and "okbox" not in page


# BUG-30: alarm symptoms and chatbot danger flags first in the nurse's queue ------------------------------------------------

def test_a_new_alarm_symptom_comes_before_an_older_ordinary_report(client, db, user_id, staff_id):
    uid = user_id("tci-000133")
    client.post(f"/m/{uid}/report", data=_symptoms("Palpitations"))
    older = _last_case(db, uid)
    db.execute("UPDATE CARE_CASE SET created_at = '2026-09-27 09:45' WHERE case_id = ?", (older,))   # D-169: inside
    db.execute("UPDATE METRIC_REPORT SET submitted_at = '2026-09-27 09:45' WHERE report_id = "        # its act limit
               "(SELECT metric_report_id FROM CARE_CASE WHERE case_id = ?)", (older,))
    db.commit()
    client.post(f"/m/{uid}/report", data=_symptoms(ALARM, "Vaginal bleeding"))
    newer = _last_case(db, uid)
    order = [r["case_id"] for r in queue.list_cases(db, "Not viewed", viewer=staff_id("Trần Thị B"), order=queue.PRIORITY)]
    assert order.index(newer) < order.index(older)
    page = client.get(f"/staff/{staff_id('Trần Thị B')}/cases").text
    assert page.index(f"/cases/{newer}") < page.index(f"/cases/{older}")


def test_a_case_without_a_response_after_the_target_is_tagged(db, staff_id):
    late = datetime(2026, 9, 27, 23, 0)
    rows = queue.list_cases(db, "Not viewed", viewer=staff_id("Trần Thị B"), order=queue.PRIORITY)
    assert all(r["overdue"] == actions.overdue(db, r["case_id"], db.execute(
        "SELECT created_at FROM CARE_CASE WHERE case_id = ?", (r["case_id"],)).fetchone()[0], NOW) for r in rows)
    case = rows[0]["case_id"]
    assert actions.overdue(db, case, "2026-09-27 22:00", late)
    assert not actions.overdue(db, case, "2026-09-27 22:45", late)


# BUG-04: Home shows the newest value, with its date and source -----------------------------------------------------------

def test_home_shows_a_newer_reported_blood_pressure_above_the_visit_value(client, user_id):
    page = client.get(f"/m/{user_id('tci-000123')}/home").text       # seed: visit 15/09 132/84, reported 26/09 150/95
    tile = re.search(r'<a href="[^"]+/history\?metric=Blood%20pressure&amp;single=1" class="tile" data-reported>.*?</a>', page, re.S).group(0)
    assert "150/95" in tile and vi("Above threshold") in tile and vi("Doctor-assigned") in tile and "26/09/2026" in tile
    assert "data-visit-value" in tile and "132/84" in tile


# BUG-10: a pregnancy past its due date -------------------------------------------------------------------------------------

def test_a_mother_past_her_due_date_can_use_the_app(client, db):
    uid = entry.agree(db, new_identity(), True, NOW)
    setup.save(db, uid, {"date_type": "EDD", "date": "2026-09-20", "height_cm": "", "weight_kg": "", "first_visit_date": ""}, NOW)
    page = client.get(f"/m/{uid}/home").text
    assert "data-past-due" in page and vi("{n} days past the due date", n=7) in page
    assert vi("You are past your due date. Please contact the hospital for advice.") in page
    for path in ("health", "timeline", "journey", "report"):
        assert client.get(f"/m/{uid}/{path}").status_code == 200, path


# BUG-11: the earlier visit a doctor asks for --------------------------------------------------------------------------------

def test_a_visit_asked_for_in_an_answer_shows_on_home_and_appointments(client, db, user_id, staff_id, boundary_case):
    uid = db.execute("SELECT user_id FROM CARE_CASE WHERE case_id = ?", (boundary_case,)).fetchone()[0]
    nurse = staff_id("Trần Thị B")
    actions.send_guidance(db, boundary_case, nurse, NOW, custom_text="Mẹ cần khám lại sớm.\nHẹn khám: 30/09/2026 · 08:00")
    home = client.get(f"/m/{uid}/home").text
    assert 'data-requested-visit="2026-09-30"' in home and "30/09/2026 · 08:00" in home
    assert "/tci/booking?source=mb360&amp;day=2026-09-30&amp;time=08:00" in home
    client.cookies.set(entry.COOKIE, entry.reopen(db, uid, NOW))
    assert 'data-requested-visit="2026-09-30"' in client.get(f"/m/{uid}/appointments").text


def test_a_past_or_unreadable_visit_is_not_shown(client, db, staff_id, boundary_case):
    uid = db.execute("SELECT user_id FROM CARE_CASE WHERE case_id = ?", (boundary_case,)).fetchone()[0]
    actions.send_guidance(db, boundary_case, staff_id("Trần Thị B"), NOW, custom_text="Hẹn khám: 20/09/2026 · 08:00")
    assert "data-requested-visit" not in client.get(f"/m/{uid}/home").text
    actions.send_guidance(db, boundary_case, staff_id("Trần Thị B"), NOW, custom_text="Hẹn khám: tuần sau")
    assert "data-requested-visit" not in client.get(f"/m/{uid}/home").text


# BUG-16: the mother's own submissions do not crowd out a staff answer ----------------------------------------------------

def test_her_own_reports_do_not_raise_the_badge(client, db, user_id):
    uid = user_id("tci-000123")
    before = db.execute("SELECT COUNT(*) FROM NOTIFICATION WHERE user_id = ? AND read_at IS NULL", (uid,)).fetchone()[0]
    for value in (150, 152, 155):
        client.post(f"/m/{uid}/report", data=bp_form(value, 95, ["Palpitations"]))
    assert db.execute("SELECT COUNT(*) FROM NOTIFICATION WHERE user_id = ? AND read_at IS NULL", (uid,)).fetchone()[0] == before


def test_an_unread_staff_answer_stays_first_in_the_list(client, db, user_id, staff_id):
    from mb360.acc import notices
    uid = user_id("tci-000123")
    db.execute("UPDATE NOTIFICATION SET read_at = '2026-09-27 08:00' WHERE user_id = ?", (uid,))
    client.post(f"/m/{uid}/report", data=bp_form(150, 95, ["Palpitations"]))
    answered = _last_case(db, uid)
    actions.send_guidance(db, answered, staff_id("Trần Thị B"), NOW, custom_text="Mẹ nghỉ ngơi rồi đo lại.")
    for value in (152, 155):
        client.post(f"/m/{uid}/report", data=bp_form(value, 95, ["Headache"]))
    cards = notices.cards_for(db, uid)
    assert cards[0]["n"]["case_id"] == answered and cards[0]["doctor"]


# BUG-18: one visit per 30-minute slot -------------------------------------------------------------------------------------

def test_a_time_off_the_slot_grid_is_refused_at_its_field(db, monkeypatch):
    from fastapi.testclient import TestClient
    from mb360 import clock, persona, tci_booking
    from mb360.main import create_app
    clock.set(NOW)
    monkeypatch.setattr(persona, "_copy_art", lambda: None)
    persona.install(db, NOW)
    doctor = db.execute("SELECT staff_id FROM STAFF WHERE full_name='Nguyễn Văn A'").fetchone()[0]
    with TestClient(create_app(db), follow_redirects=False) as host:
        form = {"day": "2026-10-16", "time": "10:07", "doctor": doctor, "mode": "doctor",
                "facility": tci_booking.FACILITY, "specialty": tci_booking.SPECIALTY, "reason": "Khám thai"}
        r = host.post("/tci/booking", data=form)
        assert r.status_code == 422 and 'data-error-for="time"' in r.text and "30 phút" in r.text
        assert host.post("/tci/booking", data={**form, "time": "10:30"}).status_code == 200


# BUG-12: the sample doctor's answer agrees with the report ---------------------------------------------------------------

def test_the_demo_answer_saying_no_danger_sign_is_on_a_report_without_symptoms(db, monkeypatch):
    from mb360 import persona
    monkeypatch.setattr(persona, "_copy_art", lambda: None)
    persona.install(db, NOW)
    rep = db.execute("SELECT report_id FROM METRIC_REPORT WHERE report_code = 'BC-M030'").fetchone()[0]
    assert [r[0] for r in db.execute("SELECT symptom FROM REPORT_SYMPTOM WHERE report_id = ?", (rep,))] == ["No symptoms"]


# BUG-24: contrast --------------------------------------------------------------------------------------------------------

def _ratio(a: str, b: str) -> float:
    def lum(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def test_text_and_button_colours_meet_wcag_aa(client):
    css = client.get("/static/tci.css").text
    token = dict(re.findall(r"--([a-z0-9-]+):(#[0-9A-Fa-f]{6})", css))
    for fg, bg in (("#FFFFFF", token["p"]), ("#FFFFFF", token["acc"]), (token["p"], "#FFFFFF"), (token["t2"], "#FFFFFF"),
                   (token["ok"], token["ok-bg"]), (token["al"], token["al-bg"])):
        assert _ratio(fg, bg) >= 4.5, (fg, bg)
    assert ".tab{" in css and "color:var(--t2)" in css.split(".tab{", 1)[1].split("}", 1)[0]
