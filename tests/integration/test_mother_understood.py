"""D-181 (proposed): the mother says "Understood" on an answer while the case is open; the staff member sees it."""
from mb360.cli import actions
from tests.cli_helpers import NOW


def _notice(db, case):
    return db.execute("SELECT notification_id, user_id FROM NOTIFICATION WHERE case_id = ? ORDER BY created_at DESC, rowid DESC LIMIT 1",
                      (case,)).fetchone()


def test_understood_is_recorded_once_and_shown_to_staff(client, db, staff_id, boundary_case):
    nurse = staff_id("Trần Thị B")
    actions.send_guidance(db, boundary_case, nurse, NOW, custom_text="Mẹ nghỉ ngơi và đo lại sau 15 phút.")
    nid, uid = _notice(db, boundary_case)
    page = client.get(f"/m/{uid}/notices/{nid}").text
    assert "data-understood-button" in page and "data-understood>" not in page

    done = client.post(f"/m/{uid}/notices/{nid}/understood")
    assert done.status_code == 303 and done.headers["location"] == f"/m/{uid}/notices/{nid}"
    first = db.execute("SELECT understood_at FROM STAFF_RESPONSE WHERE case_id = ?", (boundary_case,)).fetchone()[0]
    assert first is not None
    page = client.get(f"/m/{uid}/notices/{nid}").text
    assert "data-understood-button" not in page and "data-understood>" in page

    client.post(f"/m/{uid}/notices/{nid}/understood")                     # a second tap changes nothing
    assert db.execute("SELECT understood_at FROM STAFF_RESPONSE WHERE case_id = ?", (boundary_case,)).fetchone()[0] == first
    assert "data-mother-understood" in client.get(f"/staff/{nurse}/cases/{boundary_case}").text


def test_no_understood_button_once_the_case_is_closed(client, db, resolved_escalated_case):
    case = resolved_escalated_case
    row = db.execute("""SELECT n.notification_id, n.user_id FROM NOTIFICATION n WHERE n.case_id = ?
                        AND EXISTS (SELECT 1 FROM STAFF_RESPONSE r WHERE r.case_id = n.case_id) LIMIT 1""", (case,)).fetchone()
    nid, uid = row
    assert "data-understood-button" not in client.get(f"/m/{uid}/notices/{nid}").text
    client.post(f"/m/{uid}/notices/{nid}/understood")
    assert db.execute("SELECT COUNT(*) FROM STAFF_RESPONSE WHERE case_id = ? AND understood_at IS NOT NULL", (case,)).fetchone()[0] == 0


def test_the_served_demo_has_no_sample_report_above_the_threshold(db):
    from mb360 import clock, persona

    persona.install(db, clock.now(), sample_alerts=False)
    codes = {r[0] for r in db.execute("SELECT report_code FROM METRIC_REPORT")}
    assert "BC-0926-015" not in codes
    from mb360.acc.notices import requested_visits
    from mb360.alr.my_reports import open_alert
    mai = db.execute("SELECT user_id FROM USER_ACCOUNT WHERE tci_account_ref = ?", (persona.TCI_REF,)).fetchone()[0]
    asked, = requested_visits(db, mai, clock.now())                     # Mai keeps the visit her doctor asked for
    assert asked["role"] == "Doctor"
    assert "BC-M030" not in codes                                       # D-190: no trace of 146/94, so no notice when Home opens
    assert not db.execute("SELECT 1 FROM NOTIFICATION WHERE user_id = ? AND read_at IS NULL", (mai,)).fetchone()
    marks = ", ".join("?" * len(persona.DEMO_MOTHERS))
    for uid, in db.execute(f"SELECT user_id FROM USER_ACCOUNT WHERE tci_account_ref IN ({marks})", persona.DEMO_MOTHERS).fetchall():
        assert open_alert(db, uid) is None                              # no red card on any demo mother's Home
    assert not db.execute("PRAGMA foreign_key_check").fetchall()


def test_booking_slots_mark_what_is_taken_and_keep_the_asked_day(db):
    from datetime import timedelta
    from mb360 import tci_booking
    db.execute(tci_booking.DDL)
    user, doctor = db.execute("SELECT user_id FROM USER_ACCOUNT LIMIT 1").fetchone()[0], "doc-x"
    at = (NOW + timedelta(days=2)).replace(hour=8, minute=0).strftime(tci_booking.STAMP)
    db.execute(f"""INSERT INTO {tci_booking.TABLE} (appointment_id,user_id,facility,doctor_id,specialty,reason,appointment_at,
                   status,created_at) VALUES ('a-x','someone-else','F',?,'S','r',?,'Confirmed',?)""", (doctor, at, at))
    far = (NOW + timedelta(days=25)).date().isoformat()
    p = tci_booking.slot_picker(db, user, NOW, far)
    assert p["times"][0] == "07:00" and p["times"][-1] == "20:00" and len(p["times"]) == 27
    assert at in p["taken"]["doctors"][doctor] and at not in p["taken"]["mine"]
    assert p["days"][0]["iso"] == NOW.date().isoformat() and p["days"][-1]["iso"] == far
