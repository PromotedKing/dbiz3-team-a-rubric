"""D-220 (proposed): the past visits of a mother summed up for her doctor, by the app and not by AI."""
import pytest
from fastapi.testclient import TestClient

from mb360 import clock, persona
from mb360.cli import visit_summary
from mb360.main import create_app
from tests.integration.helpers import vi
from tests.integration.test_tci_booking import NOW

MAI, NURSE, DOCTOR = persona.USER, persona.NURSE, persona.DOCTOR
PAGE = f"/staff/{DOCTOR}/mothers/{MAI}"


@pytest.fixture
def app(db, monkeypatch):
    clock.set(NOW)
    monkeypatch.setattr(persona, "_copy_art", lambda: None)
    persona.install(db, NOW)
    persona.onboard(db, NOW)
    with TestClient(create_app(db), follow_redirects=False) as client:
        yield client


def visits(db):
    return db.execute("SELECT * FROM VISIT WHERE user_id = ? ORDER BY visit_date", (MAI,)).fetchall()


def card(page):
    return page.split("data-visit-summary", 1)[1].split("</section>", 1)[0]


def test_the_doctor_reads_the_visits_on_one_card_and_nothing_is_stored(app, db):
    tables = db.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()[0]
    seen = card(app.get(PAGE).text)
    assert vi("Summary of {n} visits", n=5) in seen and "110/70" in seen and "116/74" in seen      # first and latest
    assert "112/70" not in seen and "650 g" in seen and "30 cm" in seen
    assert vi("Week {n}", n=8) in seen and "Đã thấy tim thai" in seen and vi("No visit reading was outside the thresholds.") in seen
    assert db.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()[0] == tables


def test_every_visit_reading_outside_the_threshold_stays_on_the_card(app, db):
    db.execute("UPDATE HEALTH_METRIC_RECORD SET value = '150/95' WHERE visit_id = ? AND metric = 'Blood pressure'", (visits(db)[1]["visit_id"],))
    seen = card(app.get(PAGE).text)
    assert seen.count("data-outside") == 1 and "150/95" in seen.split("data-outside", 1)[1][:60]
    assert vi("Above threshold") in seen and vi("No visit reading was outside the thresholds.") not in seen


def test_the_doctors_words_stay_as_he_wrote_them(app, db):
    db.execute("UPDATE VISIT SET conclusion = 'Ổn định', doctor_note = 'Chị Mai tái khám tuần 28. Nguyễn Thị Mai uống viên sắt.' WHERE visit_id = ?", (visits(db)[-1]["visit_id"],))
    seen = card(app.get(PAGE).text)
    assert "Chị Mai tái khám tuần 28. Nguyễn Thị Mai uống viên sắt." in seen and "Ổn định" in seen


def test_a_conclusion_the_note_repeats_is_shown_once(app, db):
    assert card(app.get(PAGE).text).count("Thai phát triển phù hợp tuổi thai") == 1


def test_one_visit_needs_no_summary(db):
    lone = db.execute("SELECT user_id FROM VISIT GROUP BY user_id HAVING COUNT(*) = 1").fetchone()
    none = db.execute("SELECT user_id FROM USER_ACCOUNT WHERE user_id NOT IN (SELECT user_id FROM VISIT)").fetchone()
    assert all(visit_summary.build(db, row[0]) is None for row in (lone, none) if row) and (lone or none)


def test_the_doctor_has_it_on_the_case_page_and_the_nurse_keeps_her_list(app, db):
    case = db.execute("SELECT case_id FROM CARE_CASE WHERE user_id = ? AND assigned_doctor_id = ?", (MAI, DOCTOR)).fetchone()[0]
    his = app.get(f"/staff/{DOCTOR}/cases/{case}").text
    assert "data-visit-summary" in his and vi("Past visits") not in his
    hers = app.get(f"/staff/{NURSE}/cases/{case}").text
    assert "data-visit-summary" not in hers and vi("Visit history") in hers


def test_the_note_of_a_phone_call_is_withdrawn(app, db):
    """D-219, withdrawn on 28/12/2026: no page, no menu item, no switch, no table."""
    assert app.get(f"/staff/{NURSE}/calls").status_code == 404
    assert "/calls" not in app.get(f"/staff/{NURSE}/dashboard").text and "call-summary" not in app.get(f"/m/{MAI}/profile").text
    assert not db.execute("SELECT name FROM sqlite_master WHERE name LIKE 'CALL%'").fetchall()
