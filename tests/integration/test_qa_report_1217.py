"""QA report of 17/12/2026 (D-121, proposed): each fixed finding, reproduced as the report describes it.

Covered elsewhere: BUG-06 (tests/unit/test_bot_chat.py, test_two_devices.py), BUG-07 (test_metric_alert.py),
BUG-17 (test_tci_booking.py)."""
import re
from datetime import date

import pytest
from fastapi.testclient import TestClient

from mb360 import clock, persona, tci_booking, ui
from mb360.alr import validation
from mb360.bot import classify
from mb360.cli import actions
from mb360.main import create_app
from tests.acc_helpers import NOW, tci_home

from .helpers import bp_form, vi

TODAY = date(2026, 9, 27)


# BUG-29: a doctor who does not look after the mother cannot write to her case ----------------------------------------

def _case_of_another_doctor(db, staff_id):
    doctor = staff_id("Nguyễn Văn A")
    other_doctor = staff_id("Phạm Quốc Dũng")
    mine = actions.visible_users(db, doctor, TODAY)
    case = db.execute("SELECT case_id, user_id FROM CARE_CASE WHERE user_id NOT IN (%s) LIMIT 1"
                      % ",".join("?" * len(mine)), tuple(mine)).fetchone()
    db.execute("UPDATE CARE_CASE SET status = 'Escalated to doctor', assigned_doctor_id = ?, closed_at = NULL, closed_by = NULL "
               "WHERE case_id = ?", (other_doctor, case["case_id"]))
    db.commit()
    return doctor, case


@pytest.mark.parametrize("action, data", [
    ("close", {}),
    ("guidance", {"custom_text": "Không có dấu hiệu nguy hiểm"}),
    ("instructions", {"metric": "Blood pressure", "note": "x", "template_id": "", "custom_text": ""}),
])
def test_a_doctor_cannot_write_to_a_case_he_may_not_open(client, db, staff_id, action, data):
    doctor, case = _case_of_another_doctor(db, staff_id)
    before = (db.execute("SELECT status, closed_by FROM CARE_CASE WHERE case_id = ?", (case["case_id"],)).fetchone()[:],
              db.execute("SELECT COUNT(*) FROM STAFF_RESPONSE").fetchone()[0], db.execute("SELECT COUNT(*) FROM WATCH_FLAG").fetchone()[0])
    assert client.get(f"/staff/{doctor}/cases/{case['case_id']}").status_code == 403
    assert client.post(f"/staff/{doctor}/cases/{case['case_id']}/{action}", data=data).status_code == 403
    after = (db.execute("SELECT status, closed_by FROM CARE_CASE WHERE case_id = ?", (case["case_id"],)).fetchone()[:],
             db.execute("SELECT COUNT(*) FROM STAFF_RESPONSE").fetchone()[0], db.execute("SELECT COUNT(*) FROM WATCH_FLAG").fetchone()[0])
    assert after == before


def test_the_assigned_doctor_can_still_work_on_the_case(client, db, staff_id):
    _, case = _case_of_another_doctor(db, staff_id)
    assert client.get(f"/staff/{staff_id('Phạm Quốc Dũng')}/cases/{case['case_id']}").status_code == 200


# BUG-32: the simulated TCI app's identity is signed --------------------------------------------------------------------

def _tci_form(page: str) -> dict:
    form = re.search(r'<form method="post" action="/tci/open".*?</form>', page, re.S).group(0)
    fields = {}
    for name, value in re.findall(r'name="([^"]+)" value="([^"]*)"', form):
        fields[name] = value.replace("&amp;", "&")
    return fields


def test_an_unsigned_identity_is_refused_on_the_hosted_app(db, user_id):
    app = create_app(db)
    app.state.trusted_tester = lambda request: False                 # the hosted app, without the team password
    client = TestClient(app, follow_redirects=False)
    stranger = dict(db.execute("SELECT * FROM USER_ACCOUNT WHERE user_id = ?", (user_id("tci-000123"),)).fetchone())
    r = client.post("/tci/open", data={k: v for k, v in stranger.items() if v is not None and k != "user_id"})
    assert r.status_code == 403
    assert db.execute("SELECT full_name FROM USER_ACCOUNT WHERE user_id = ?", (user_id("tci-000123"),)).fetchone()[0] == stranger["full_name"]
    forged = {**_tci_form(tci_home(client, "tci-000123")), "full_name": "Người khác"}      # a signed form with one value changed
    assert client.post("/tci/open", data=forged).status_code == 403


def test_the_signed_form_of_the_tci_home_still_opens_the_sub_app(db, user_id):
    app = create_app(db)
    app.state.trusted_tester = lambda request: False
    client = TestClient(app, follow_redirects=False)
    r = client.post("/tci/open", data=_tci_form(tci_home(client, "tci-000123")))
    assert r.status_code in (200, 303)                                  # consent or the sub-app, not 403


# BUG-20: forms from another site are refused; security headers --------------------------------------------------------

def test_a_form_sent_from_another_site_is_refused(client, db, user_id, staff_id, boundary_case):
    nurse = staff_id("Trần Thị B")
    r = client.post(f"/staff/{nurse}/cases/{boundary_case}/close", headers={"Origin": "https://evil.example"})
    assert r.status_code == 403
    assert db.execute("SELECT status FROM CARE_CASE WHERE case_id = ?", (boundary_case,)).fetchone()[0] != "Resolved"
    uid = user_id("tci-000133")
    assert client.post(f"/m/{uid}/chat", data={"text": "Bà bầu nên ăn gì?"}, headers={"Origin": "http://testserver"}).status_code == 303


def test_security_headers(client, user_id):
    r = client.get(f"/m/{user_id('tci-000133')}/home")
    assert r.headers["X-Frame-Options"] == "DENY" and r.headers["X-Content-Type-Options"] == "nosniff"
    assert "frame-ancestors 'none'" in r.headers["Content-Security-Policy"] and r.headers["Cache-Control"] == "no-store"


# BUG-05: danger signs the chatbot missed --------------------------------------------------------------------------------

@pytest.mark.parametrize("question", [
    "Bụng gò cứng từng cơn 5 phút một lần, tuần 30", "Em ra huyết hồng", "Thai 30 tuần mà cơn gò đều 5 phút một lần",
    "Nước chảy ra ướt hết quần, không phải nước tiểu", "Nhìn cái gì cũng mờ mờ, phù cả mặt", "Sốt 39 độ rét run",
    "Em khó thở, tim đập nhanh", "Hôm nay con đạp ít hơn mọi ngày",
])
def test_danger_signs_from_the_qa_report(question):
    kind = classify.classify(question)
    assert (kind["category"], kind["danger"]) == ("needs_nurse", True)


def test_news_of_a_miscarriage_goes_to_a_nurse_not_to_the_model():
    assert classify.classify("Em vừa bị sảy thai")["category"] == "needs_nurse"
    assert classify.classify("Dấu hiệu sảy thai là gì?")["category"] == "general"


# BUG-03: "latest" is the latest measured -------------------------------------------------------------------------------

def test_latest_reading_is_the_latest_measured_not_the_latest_sent(client, user_id):
    uid = user_id("tci-000123")                                        # has a blood-pressure instruction (W01)
    client.post(f"/m/{uid}/report", data={**bp_form(170, 110, ["No symptoms"]), "measured_at": "2026-09-27T08:22"})
    client.post(f"/m/{uid}/report", data={**bp_form(118, 76, ["No symptoms"]), "measured_at": "2026-09-20T07:00"})
    page = client.get(f"/m/{uid}/instructions").text
    assert "170/110" in page and "118/76" not in page


# BUG-21, BUG-31: numbers ------------------------------------------------------------------------------------------------

def _glucose(value):
    return {"metric": "Blood glucose", "value": value, "glucose_context": "fasting", "measured_at": "2026-09-27T09:00",
            "symptoms": ["No symptoms"]}


@pytest.mark.parametrize("value", ["inf", "nan", "1e3", "-5", "0", "abc"])
def test_impossible_glucose_values_are_refused(value):
    assert "value" in validation.validate(_glucose(value), {"Blood glucose"}, NOW)


def test_a_decimal_comma_is_accepted_and_stored_with_a_dot(client, db, user_id):
    assert validation.validate(_glucose("5,3"), {"Blood glucose"}, NOW) == {}
    from mb360.alr import reports
    assert reports.value_of(_glucose("5,3")) == "5.3"


def test_blood_pressure_zero_is_refused():
    assert "systolic" in validation.validate(bp_form(0, 80, ["No symptoms"]), {"Blood pressure"}, NOW)


# BUG-22: a double send makes one report ---------------------------------------------------------------------------------

def test_the_same_report_sent_twice_is_stored_once(client, db, user_id):
    uid = user_id("tci-000123")
    n = db.execute("SELECT COUNT(*) FROM METRIC_REPORT WHERE user_id = ?", (uid,)).fetchone()[0]
    first = client.post(f"/m/{uid}/report", data=bp_form(150, 95, ["Palpitations"]))
    second = client.post(f"/m/{uid}/report", data=bp_form(150, 95, ["Palpitations"]))
    assert first.headers["location"] == second.headers["location"]
    assert db.execute("SELECT COUNT(*) FROM METRIC_REPORT WHERE user_id = ?", (uid,)).fetchone()[0] == n + 1
    client.post(f"/m/{uid}/report", data=bp_form(151, 95, ["Palpitations"]))     # another value is another report
    assert db.execute("SELECT COUNT(*) FROM METRIC_REPORT WHERE user_id = ?", (uid,)).fetchone()[0] == n + 2


# BUG-23: language -----------------------------------------------------------------------------------------------------------

def test_a_list_of_symptoms_is_translated_symptom_by_symptom(client, user_id):
    uid = user_id("tci-000133")
    client.post(f"/m/{uid}/report", data={"metric": "Symptom", "measured_at": "2026-09-27T09:00",
                                          "symptoms": ["Absence of fetal movement", "Severe abdominal pain", "Vaginal bleeding"]})
    page = client.get(f"/m/{uid}/notices").text
    assert "Absence" not in page and "Severe abdominal pain" not in page and vi("Vaginal bleeding") in page


def test_the_english_title_is_the_app_name(client, user_id):
    client.cookies.set(ui.LANGUAGE_COOKIE, "en")
    page = client.get(f"/m/{user_id('tci-000133')}/home").text
    assert "App name" not in page and "<title>Mother &amp; Baby 360</title>" in page


# BUG-26, BUG-27: the simulated TCI app ----------------------------------------------------------------------------------------

@pytest.fixture
def host(db, monkeypatch):
    clock.set(NOW)
    monkeypatch.setattr(persona, "_copy_art", lambda: None)
    persona.install(db, NOW)
    with TestClient(create_app(db), follow_redirects=False) as c:
        yield c


def test_a_booking_error_is_shown_at_its_field_and_keeps_what_was_typed(host, db):
    doctor = db.execute("SELECT staff_id FROM STAFF WHERE full_name='Nguyễn Văn A'").fetchone()[0]
    r = host.post("/tci/booking", data={"day": "2026-11-16", "time": "21:30", "doctor": doctor, "mode": "doctor",
                                        "facility": tci_booking.FACILITY, "specialty": tci_booking.SPECIALTY, "reason": "Khám thai sớm"})
    assert r.status_code == 422
    assert 'data-error-for="time"' in r.text and "Khám thai sớm</textarea>" in r.text and 'value="2026-11-16"' in r.text


def test_tci_tiles_that_open_nothing_say_so(host):
    page = tci_home(host)
    assert page.count("Sắp có") >= 3
