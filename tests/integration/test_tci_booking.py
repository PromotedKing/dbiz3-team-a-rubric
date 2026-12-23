import html
import re
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from mb360 import clock, persona, tci_booking
from mb360.main import create_app

NOW = datetime(2026, 11, 14, 10)


@pytest.fixture
def host(db, monkeypatch):
    clock.set(NOW)
    monkeypatch.setattr(persona, "_copy_art", lambda: None)
    persona.install(db, NOW)
    with TestClient(create_app(db), follow_redirects=False) as client:
        yield client


def booking_form(db, **overrides):
    doctor = db.execute("SELECT staff_id FROM STAFF WHERE full_name='Nguyễn Văn A'").fetchone()[0]
    return {"day": "2026-11-16", "time": "10:00", "doctor": doctor, "mode": "doctor",
            "facility": tci_booking.FACILITY, "specialty": tci_booking.SPECIALTY,
            "reason": "Khám thai mẫu", **overrides}


def draft(host, data):
    page = host.post("/tci/booking", data=data)
    assert page.status_code == 200
    return dict((name, html.unescape(value)) for name, value in re.findall(
        r'name="(payload|signature)" value="([^"]+)"', page.text))


def sign_in(host, db, user):
    identity = dict(db.execute("SELECT * FROM USER_ACCOUNT WHERE user_id=?", (user,)).fetchone())
    assert host.post("/tci/open", data={k: v for k,v in identity.items() if v is not None}).status_code == 303


def test_booking_replay_conflicts_and_owned_cancellation(host, db, user_id):
    form = booking_form(db)
    confirm = draft(host, form)
    confirm.update(reminder_enabled="on", reminder_day="2026-11-15", reminder_time="09:00")
    for _ in range(2):
        response = host.post("/tci/booking/confirm", data=confirm)
        assert response.status_code == 303 and response.headers["location"] == "/tci/appointments"
    appointment, = db.execute(f"SELECT * FROM {tci_booking.TABLE} WHERE reason=?", (form["reason"],)).fetchall()
    assert (appointment["status"], appointment["reminder_at"]) == ("Confirmed", "2026-11-15 09:00")
    assert "Đã đặt" in host.get("/tci/appointments").text
    other_doctor = db.execute("SELECT staff_id FROM STAFF WHERE full_name='Phạm Quốc Dũng'").fetchone()[0]
    assert host.post("/tci/booking/confirm", data=draft(host, {**form, "doctor": other_doctor})).status_code == 409
    url = f"/tci/appointments/{appointment['appointment_id']}/cancel"
    sign_in(host, db, user_id("tci-000123"))
    assert form["reason"] not in host.get("/tci/appointments").text
    assert host.post(url).status_code == 404
    assert host.post("/tci/booking/confirm", data=confirm).status_code == 403
    assert host.post("/tci/booking/confirm", data=draft(host, form)).status_code == 409
    host.cookies.delete("tci_demo_account")
    assert host.post(url).status_code == 422                       # QA BUG-17: not without the confirmation step
    assert "Đã hủy" not in host.get("/tci/appointments?tab=history").text
    assert host.post(url, data={"confirm": "1"}).status_code == 303
    assert "Đã hủy" in host.get("/tci/appointments?tab=history").text
    repeat = host.post(url, data={"confirm": "1"})   # a second device cancels again: the history, not an error (15/11/2026)
    assert repeat.status_code == 303 and repeat.headers["location"] == "/tci/appointments?tab=history"


@pytest.mark.parametrize("day,time", [("2026-11-14","09:00"), ("2026-11-15","06:59"),
                                      ("2026-11-15","20:01"), ("2026-12-15","09:00")])
def test_booking_rejects_invalid_slot(host, db, day, time):
    assert host.post("/tci/booking", data=booking_form(db, day=day, time=time)).status_code == 422


def test_host_history_matches_visits_and_empty_tabs(host, db, user_id):
    rows = db.execute(f"SELECT * FROM {tci_booking.TABLE} WHERE status='Completed'").fetchall()
    assert len(rows) == 22
    for row in rows:
        visit = db.execute("SELECT user_id,visit_date FROM VISIT WHERE visit_id=?", (row["visit_id"],)).fetchone()
        assert tuple(visit) == (row["user_id"], row["appointment_at"][:10])
    assert db.execute(f"SELECT COUNT(*) FROM {tci_booking.TABLE} WHERE status='Confirmed'").fetchone()[0] == 3
    sign_in(host, db, user_id("tci-000133"))
    for tab in ("current", "history"):
        assert "Bạn chưa có lịch hẹn nào!" in host.get(f"/tci/appointments?tab={tab}").text
    sign_in(host, db, user_id("tci-000123"))
    assert "Đã khám" in host.get("/tci/appointments?tab=history").text
    clock.set(datetime(2026, 11, 15, 10))
    assert "Đã qua giờ hẹn, chưa ghi nhận lần khám." in host.get("/tci/appointments?tab=history").text


@pytest.mark.parametrize("hour,minute,expected", [(10,0,"16:00"), (16,10,"17:10"), (19,30,"20:00"), (20,15,"20:00")])
def test_same_day_slot_is_deterministic(hour, minute, expected):
    now = NOW.replace(hour=hour, minute=minute)
    assert tci_booking.same_day_slot(now).strftime("%H:%M") == expected

def test_mb360_appointments_round_trip(host, db, user_id):
    for suffix, current_count, history_count in (("123", 1, 6), ("126", 0, 2), ("128", 1, 9), ("133", 0, 0), ("200", 1, 5)):
        user = user_id("tci-000" + suffix)
        # The runtime persona starts with consent pending; use its demo session.
        from mb360.acc import entry
        if suffix == "200":
            entry._new_session(db, user, NOW)
            db.commit()
            host.cookies.set(entry.COOKIE, entry.latest_session(db, user))
        else:
            sign_in(host, db, user)
        path = f"/m/{user}/appointments"
        current = host.get(path)
        history = host.get(path + "?tab=history")
        assert current.status_code == history.status_code == 200
        assert current.text.count('data-visit-row') == current_count
        assert history.text.count("data-visit-row") == history_count
        assert "data-back" in current.text and '<nav class="tabs"' not in current.text
        assert "/tci/booking?source=mb360" in current.text
        home = host.get(f"/m/{user}/home")
        if suffix != "200":
            assert path in home.text
            assert ("Chưa có lịch khám sắp tới" in home.text) == (current_count == 0)
    host.cookies.delete(entry.COOKIE)
    user = user_id("tci-000123")
    sign_in(host, db, user)
    path = f"/m/{user}/appointments"
    assert host.get(f"/m/{user_id('tci-000133')}/appointments").status_code == 404
    own = re.search(rf'href="({path}/[^"]+)"', host.get(path).text)[1]
    assert "/tci/appointments?source=mb360" in host.get(own).text
    management = host.get("/tci/appointments?source=mb360")
    assert management.status_code == 303 and management.headers["location"] == "/tci/appointments"
    assert path in host.get("/tci/appointments").text
    assert host.get("/tci/booking?source=mb360&return=https://example.invalid").status_code == 200
    form = draft(host, booking_form(db))
    form.update(reminder_enabled="on", reminder_day="2026-11-14", reminder_time="10:00")
    assert host.post("/tci/booking/confirm", data=form).status_code == 303
    assert path in host.get("/tci/appointments").text
    assert "example.invalid" not in host.get("/tci/appointments").text
    appointment = db.execute(f"SELECT appointment_id FROM {tci_booking.TABLE} WHERE reason='Khám thai mẫu'").fetchone()[0]
    assert appointment in host.get(path).text
    host.get(f"/m/{user}/home")
    notice = db.execute("SELECT notification_id FROM NOTIFICATION WHERE appointment_ref=? AND title='Appointment reminder'", (appointment,)).fetchone()[0]
    assert host.get(f"/m/{user}/notices/{notice}").headers["location"].endswith(f"#appointment-{appointment}")
    assert host.post(f"/tci/appointments/{appointment}/cancel", data={"confirm": "1"}).status_code == 303
    assert "Đã hủy" in host.get(path + "?tab=history").text
    host.get(f"/m/{user}/home")
    assert db.execute("SELECT COUNT(*) FROM NOTIFICATION WHERE appointment_ref=?", (appointment,)).fetchone()[0] == 3

def test_booking_and_cancellation_notices_ignore_reminder_switch(host, db, user_id):
    from mb360.acc import notices

    lan = user_id("tci-000123")
    sign_in(host, db, lan)
    db.execute("UPDATE NOTIFICATION_PREFERENCE SET appointment_reminder=0 WHERE user_id=?", (lan,))
    db.commit()
    before = {r[0]: notices.unread_count(db, r[0]) for r in db.execute("SELECT user_id FROM USER_ACCOUNT")}
    assert not db.execute("SELECT 1 FROM NOTIFICATION WHERE title='Đã đặt lịch thành công'").fetchone()
    form = draft(host, booking_form(db))
    form.update(reminder_enabled="on", reminder_day="2026-11-14", reminder_time="10:00")
    assert host.post("/tci/booking/confirm", data=form).status_code == 303
    path = f"/m/{lan}"
    for page in ("home", "notices"):
        assert host.get(f"{path}/{page}").status_code == 200
    appointment = db.execute(f"SELECT appointment_id FROM {tci_booking.TABLE} WHERE reason='Khám thai mẫu'").fetchone()[0]
    def titles():
        return [r[0] for r in db.execute("SELECT title FROM NOTIFICATION WHERE appointment_ref=? ORDER BY rowid", (appointment,))]
    assert titles() == ["Đã đặt lịch thành công"]
    assert host.post(f"/tci/appointments/{appointment}/cancel", data={"confirm": "1"}).status_code == 303
    assert host.get(f"{path}/notices").status_code == 200
    assert titles() == ["Đã đặt lịch thành công", "Lịch 16/11/2026 · 10:00 đã được hủy"]
    assert host.get(f"{path}/home").status_code == 200
    assert len(titles()) == 2
    assert {uid: notices.unread_count(db, uid) for uid in before} == {**before, lan: before[lan] + 2}
    anh = user_id("tci-000133")
    sign_in(host, db, anh)
    assert "Đã đặt lịch thành công" not in host.get(f"/m/{anh}/notices").text


def test_home_empty_appointment_card_states(host, db, user_id):
    from mb360.acc import entry
    from mb360.alr.reports import gestational_week
    from datetime import date

    def home(ref):
        sign_in(host, db, user_id(ref))
        response = host.get(f"/m/{user_id(ref)}/home")
        assert response.status_code == 200
        return response.text

    mother = user_id("tci-000126")
    page = home("tci-000126")
    assert 'data-empty-appointment' in page
    assert 'aria-label="Đặt lịch khám, mở ứng dụng TCI"' in page
    assert 'class="btn full" href="/tci/booking?source=mb360' in page
    visit = db.execute("SELECT MAX(visit_date) FROM VISIT WHERE user_id=?", (mother,)).fetchone()[0]
    edd = db.execute("SELECT edd FROM PREGNANCY_PROFILE WHERE user_id=?", (mother,)).fetchone()[0]
    week = gestational_week(date.fromisoformat(edd), date.fromisoformat(visit))
    assert f"Lần khám gần nhất: {date.fromisoformat(visit):%d/%m/%Y} · tuần {week}" in page
    assert len(re.findall(r'class="tab(?: on)?"', page)) == 5

    for ref in ("tci-000128", "tci-000123"):
        page = home(ref)
        assert 'data-appointment' in page and 'data-empty-appointment' not in page
        assert 'aria-label="Đặt lịch khám, mở ứng dụng TCI"' not in page

    anh = user_id("tci-000133")
    page = home("tci-000133")
    assert 'data-empty-appointment' in page
    assert "khám thai lần đầu" in page and "Lần khám gần nhất" not in page
    for tab in ("current", "history"):
        result = host.get(f"/m/{anh}/appointments?tab={tab}")
        assert result.text.count('aria-label="Đặt lịch khám, mở ứng dụng TCI"') == 1

    db.execute(f"DELETE FROM {tci_booking.TABLE} WHERE user_id=?", (anh,))
    db.commit()
    assert 'data-empty-appointment' in home("tci-000133")
    for tab, text in (("current", "Chưa có lịch khám sắp tới"), ("history", "Mẹ chưa có lần khám nào.")):
        result = host.get(f"/m/{anh}/appointments?tab={tab}")
        assert text in result.text
        assert result.text.count('aria-label="Đặt lịch khám, mở ứng dụng TCI"') == 1

    clock.set(NOW.replace(hour=21))
    assert 'data-empty-appointment' in home("tci-000128")


def test_an_appointment_opens_its_detail_only_for_its_mother(host, db, user_id):
    """D-189 (proposed): a row opens the visit; the sub-app only reads it, changing and cancelling stay in TCI."""
    lan, anh = user_id("tci-000123"), user_id("tci-000133")
    sign_in(host, db, lan)
    rows = db.execute(f"SELECT appointment_id,status FROM {tci_booking.TABLE} WHERE user_id=?", (lan,)).fetchall()
    for row in rows:
        page = host.get(f"/m/{lan}/appointments/{row['appointment_id']}")
        assert page.status_code == 200 and "Nơi khám" in page.text and "/cancel" not in page.text
        assert ("Xem kết quả khám" in page.text) == (row["status"] == "Completed")
    booked = next(r["appointment_id"] for r in rows if r["status"] == "Confirmed")
    handoff = host.get(f"/tci/appointments?source=mb360&open={booked}")
    assert handoff.status_code == 303 and handoff.headers["location"] == f"/tci/appointments/{booked}"
    assert f'action="/tci/appointments/{booked}/cancel"' in host.get(f"/tci/appointments/{booked}").text
    assert host.get("/tci/appointments?source=mb360&open=//example.invalid").headers["location"] == "/tci/appointments"
    assert host.get(f"/m/{lan}/appointments/none").status_code == 404
    sign_in(host, db, anh)
    assert host.get(f"/m/{anh}/appointments/{booked}").status_code == 404
    assert host.get(f"/tci/appointments/{booked}").status_code == 404


def test_the_reason_is_chosen_or_typed(host, db):
    """D-189 (proposed): two ready reasons; only "another reason" needs text."""
    for why, typed, shown in (("doctor", "", "Bác sĩ hẹn"), ("routine", "ignored", "Khám định kỳ"), ("other", "Đau lưng", "Đau lưng")):
        page = host.post("/tci/booking", data=booking_form(db, why=why, reason=typed))
        assert page.status_code == 200 and f"<dd>{shown}</dd>" in page.text
    refused = host.post("/tci/booking", data=booking_form(db, why="other", reason=" "))
    assert refused.status_code == 422 and 'data-error-for="reason"' in refused.text
    page = host.get("/tci/booking?day=2026-11-16&time=08:00&why=x&week=26").text
    assert re.search(r'value="doctor" required checked', page) and "16/11/2026 · 08:00" in page and "Tuần 26" in page
    assert re.search(r'data-times="07:00 07:30 08:00 08:30" required checked', page)
    assert host.get("/tci/booking?day=x&week=x").status_code == 200


def test_the_frames_hold_every_slot_once(db):
    p = tci_booking.slot_picker(db, "nobody", NOW)
    assert [t for f in p["frames"] for t in f["times"]] == p["times"]
    assert [f["label"] for f in p["frames"]] == ["7h - 9h", "9h - 11h", "11h - 13h", "13h - 15h", "15h - 17h", "17h - 20h"]


def test_any_obstetrician_is_one_who_is_free(host, db, user_id):
    """Two mothers asking for "any" in the same frame get the same earliest slot with two doctors, not a refusal."""
    booked = []
    for ref in ("tci-000126", "tci-000133"):
        sign_in(host, db, user_id(ref))
        form = draft(host, booking_form(db, doctor="", mode="", time="07:00", reason="Khám " + ref))
        assert host.post("/tci/booking/confirm", data=form).status_code == 303
        booked.append(db.execute(f"SELECT doctor_id FROM {tci_booking.TABLE} WHERE reason=?", ("Khám " + ref,)).fetchone()[0])
    assert len(set(booked)) == 2


def test_edit_details_gives_the_choices_back(host, db, user_id):
    form = booking_form(db, why="other", reason="Đau lưng", time="15:30", doctor="", mode="")
    confirm = draft(host, form)
    page = host.post("/tci/booking/edit", data=confirm)
    assert page.status_code == 200 and "Đau lưng</textarea>" in page.text and 'value="2026-11-16"' in page.text
    assert re.search(r'value="other" required checked', page.text) and re.search(r'data-times="15:00[^"]*" required checked', page.text)
    assert " selected" not in page.text                                   # still "any obstetrician", as she chose
    assert host.post("/tci/booking/edit", data={**confirm, "signature": "x"}).status_code == 400
    sign_in(host, db, user_id("tci-000123"))
    assert host.post("/tci/booking/edit", data=confirm).status_code == 403


# D-190: the earlier visit a doctor asked for ---------------------------------------------------------------------------

def _book(db, at, created, ref):
    db.execute(f"""INSERT INTO {tci_booking.TABLE} (appointment_id,user_id,facility,specialty,reason,appointment_at,status,created_at)
                   VALUES (?,?,'F','S','r',?,'Confirmed',?)""", (ref, persona.USER, at, created))


@pytest.mark.parametrize("at, created, asked_stays", [
    ("2026-11-17 09:00", "2026-11-14 10:05", False),   # booked now, before the day the doctor asked for
    ("2026-11-21 09:00", "2026-11-14 10:05", False),   # booked now, after that day but before the visit she had (24/11)
    ("2026-12-20 09:00", "2026-11-14 10:05", True),    # booked now, but later than the one she had
    ("2026-11-17 09:00", "2026-11-01 10:00", True),    # booked before the doctor asked: the doctor knew of it
    ("2026-11-16 09:00", "2026-11-01 10:00", False),   # two days away
])
def test_the_asked_visit_goes_away_when_she_comes_earlier_anyway(host, db, at, created, asked_stays):
    from mb360.acc import notices
    # the demo asks for 16/11; asked for 19/11 here, so that every case is about another day
    db.execute("UPDATE STAFF_RESPONSE SET custom_text = replace(custom_text, '16/11/2026', '19/11/2026')")
    assert len(notices.requested_visits(db, persona.USER, NOW)) == 1
    _book(db, at, created, "a-new")
    assert bool(notices.requested_visits(db, persona.USER, NOW)) is asked_stays


def test_do_not_book_takes_the_asked_visit_off_home_only(host, db):
    from mb360.acc import entry, notices
    persona.onboard(db, NOW)
    host.cookies.set(entry.COOKIE, entry.reopen(db, persona.USER, NOW))
    asked, = notices.requested_visits(db, persona.USER, NOW)
    home = f"/m/{persona.USER}/home"
    page = host.get(home).text
    assert "data-requested-visit" in page and "vis-booked" in page and "Còn 10 ngày" in page
    skip = f"/m/{persona.USER}/requested-visits/{{}}/skip"
    assert host.post(skip.format("unknown")).status_code == 404
    assert host.post(skip.format(asked["id"])).headers["location"] == home
    page = host.get(home).text
    assert "data-requested-visit" not in page and "24/11/2026 · 08:30" in page
    assert "data-requested-visit" in host.get(f"/m/{persona.USER}/appointments").text
    assert 'data-booking-back>Quay lại</a>' in host.get("/tci/booking").text      # D-195: a way out of the form


def test_do_not_book_is_forgotten_with_the_old_demo_data(host, db, monkeypatch):
    """D-193 (proposed): the demo data keeps its IDs, so a choice made before a restart must not hide the new card."""
    from mb360 import ui
    from mb360.acc import entry, notices
    persona.onboard(db, NOW)
    host.cookies.set(entry.COOKIE, entry.reopen(db, persona.USER, NOW))
    asked, = notices.requested_visits(db, persona.USER, NOW)
    home = f"/m/{persona.USER}/home"
    monkeypatch.setattr(ui, "DATA_SINCE", "2026-11-14 08:00")
    host.post(f"/m/{persona.USER}/requested-visits/{asked['id']}/skip")
    assert "data-requested-visit" not in host.get(home).text
    monkeypatch.setattr(ui, "DATA_SINCE", "2026-11-14 09:00")
    assert "data-requested-visit" in host.get(home).text
