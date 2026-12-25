"""D-201 (proposed): a doctor asks the mother to come in earlier — from her page, or in the answer to an urgent report."""
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from mb360 import clock, persona, tci_booking, visit_invite
from mb360.acc import entry, notices
from mb360.cli import queue
from mb360.main import create_app
from tests.integration.helpers import bp_form, case_of, latest_report, vi
from tests.integration.test_tci_booking import NOW

MAI = persona.USER
HOME = f"/m/{MAI}/home"


@pytest.fixture
def app(db, monkeypatch):
    clock.set(NOW)
    monkeypatch.setattr(persona, "_copy_art", lambda: None)
    persona.install(db, NOW)
    persona.onboard(db, NOW)
    with TestClient(create_app(db), follow_redirects=False) as client:
        client.cookies.set(entry.COOKIE, entry.reopen(db, MAI, NOW))
        yield client


@pytest.fixture
def doctor(db):
    return db.execute("SELECT doctor_id FROM PATIENT_ASSIGNMENT WHERE user_id = ? ORDER BY valid_from DESC LIMIT 1", (MAI,)).fetchone()[0]


def book(db, at, ref="b-1"):
    db.execute(f"""INSERT INTO {tci_booking.TABLE} (appointment_id,user_id,facility,specialty,reason,appointment_at,status,created_at)
                   VALUES (?,?,'F','S','r',?,'Confirmed',?)""", (ref, MAI, at.strftime("%Y-%m-%d %H:%M"), clock.now().strftime("%Y-%m-%d %H:%M")))


def urgent_case(app, db, doctor):
    app.post(f"/m/{MAI}/report", data={**bp_form(168, 112, ["Severe headache, dizziness or blurred vision"]), "measured_at": NOW.strftime("%Y-%m-%dT%H:%M")})
    case = case_of(db, latest_report(db, MAI)["report_id"])["case_id"]
    db.execute("UPDATE CARE_CASE SET status = 'Escalated to doctor', assigned_doctor_id = ? WHERE case_id = ?", (doctor, case))
    db.commit()
    assert queue.level(db, case) == queue.URGENT
    return case


def test_the_doctor_invites_from_her_page_and_sees_that_she_booked(app, db, doctor):
    url, day = f"/staff/{doctor}/mothers/{MAI}", NOW.date() + timedelta(days=3)
    assert "data-her-visits" in app.get(url).text
    sent = app.post(url + "/invite", data={"visit_day": day.isoformat(), "visit_frame": "9", "message": "Mẹ đến sớm hơn nhé."})
    assert sent.status_code == 303
    asked, = notices.requested_visits(db, MAI, NOW)                        # it takes the place of the older request
    assert asked["when"] == f"{day:%d/%m/%Y} · 9h - 11h" and asked["say"] == "Mẹ đến sớm hơn nhé."
    home = app.get(HOME).text
    assert asked["when"] in home and "Mẹ đến sớm hơn nhé." in home and "vis-booked" in home and f"day={day}&amp;time=09:00&amp;frame=1" in home
    notice = db.execute("SELECT * FROM NOTIFICATION WHERE user_id = ? AND appointment_ref = ?", (MAI, asked["id"])).fetchone()
    assert notice["type"] == "Appointment" and notice["read_at"] is None
    assert vi("Not booked by the mother yet") in app.get(url).text

    clock.set(NOW + timedelta(minutes=5))
    book(db, NOW.replace(hour=10, minute=0) + timedelta(days=3))
    assert notices.requested_visits(db, MAI, clock.now()) == []
    assert 'data-visit-asked="booked"' in app.get(url).text
    assert vi("Your visit on {day} is still in All visits", day="24/11") in app.get(HOME).text


def test_an_urgent_invitation_shows_although_she_has_a_visit_tomorrow(app, db, doctor):
    book(db, NOW + timedelta(days=1))
    case = urgent_case(app, db, doctor)
    page = app.get(f"/staff/{doctor}/cases/{case}").text
    assert 'value="now" checked' in page
    assert app.post(f"/staff/{doctor}/cases/{case}/guidance", data={"invite": "1", "visit_day": "now", "custom_text": "Mẹ đừng chờ lịch ngày mai."}).status_code == 303
    asked = notices.requested_visits(db, MAI, clock.now())[0]
    assert asked["now"] and asked["state"] == "open"
    home = app.get(HOME).text
    assert 'data-come-now="open"' in home and "Mẹ đừng chờ lịch ngày mai." in home
    assert 'data-visit-asked="open"' in app.get(f"/staff/{doctor}/cases/{case}").text
    app.post(f"/staff/{doctor}/cases/{case}/close")                          # the case may be closed before she answers
    assert app.post(f"/m/{MAI}/requested-visits/{asked['id']}/coming").headers["location"] == HOME
    assert 'data-come-now="coming"' in app.get(HOME).text
    assert 'data-visit-asked="coming"' in app.get(f"/staff/{doctor}/cases/{case}").text
    clock.set(NOW + timedelta(hours=visit_invite.AT_ONCE_HOURS + 1))
    assert not any(a["now"] for a in notices.requested_visits(db, MAI, clock.now()))


def test_an_urgent_day_is_open_until_a_visit_is_early_enough(app, db, doctor):
    book(db, NOW.replace(hour=16, minute=0) + timedelta(days=1), "tomorrow")
    case = urgent_case(app, db, doctor)
    day = (NOW.date() + timedelta(days=1)).isoformat()
    app.post(f"/staff/{doctor}/cases/{case}/guidance", data={"invite": "1", "visit_day": day, "visit_frame": "7"})     # no words needed
    mine = lambda: next(a for a in notices.visit_requests(db, MAI, clock.now()) if a["case_id"] == case)
    assert mine()["state"] == "open" and mine()["when"].endswith("7h - 9h")
    book(db, NOW.replace(hour=8, minute=0) + timedelta(days=1), "early")
    assert mine()["state"] == "booked"


@pytest.mark.parametrize("day, frame", [("now", "9"), ("", "9"), ("2026-11-13", "9"), ("2026-11-17", "8"), ("2027-01-30", "9")])
def test_a_day_she_could_not_book_is_refused(app, db, doctor, day, frame):
    assert app.post(f"/staff/{doctor}/mothers/{MAI}/invite", data={"visit_day": day, "visit_frame": frame}).status_code == 422
    assert db.execute("SELECT COUNT(*) FROM VISIT_INVITE").fetchone()[0] == 0


def test_only_her_doctor_can_invite(app, db, doctor):
    nurse = db.execute("SELECT staff_id FROM STAFF WHERE role = 'Nurse' LIMIT 1").fetchone()[0]
    form = {"visit_day": (NOW.date() + timedelta(days=3)).isoformat(), "visit_frame": "9"}
    assert app.post(f"/staff/{nurse}/mothers/{MAI}/invite", data=form).status_code in (403, 404)
    assert db.execute("SELECT COUNT(*) FROM VISIT_INVITE").fetchone()[0] == 0
