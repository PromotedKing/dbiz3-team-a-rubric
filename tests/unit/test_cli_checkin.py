"""Start of shift — spec-CLI v1.14.0 FR-044, BR-025 as amended, BR-027, notes of FR-034, FR-040, FR-041 (D-140, proposed).
Feature specs/014-cli-roster-checkin, research R1 – R10 (R9 confirmed by the user on 20/12/2026: the absent nurse's
banner line goes to the head nurse present only).

Seed at NOW (Sunday 27/09/2026 10:00): Trần Thị B, the head nurse Hoàng Thị Yến and the boundary nurse S06 started the
day shift at 07:00 (STAFF_PRESENCE On until 19:00); S06 is Away from 07:00. Lê Thị Hạnh works 19:00 – 07:00: she started
at 19:05 on 26/09 and ended her shift at 06:50. The grace `checkin_grace_min` is 15 in every STAFF_SHIFT row (team draft,
Pending SME) and is read from there only."""
import uuid
from datetime import datetime

import pytest

from mb360.cli import actions, assign, duty
from tests.cli_helpers import (NOW, add_nurse, assignments, case_row, new_case, presence_rows, set_grace, set_now,
                               start_shift)

S06 = "fadedc75-d27b-5ef7-b51f-d633f8dca42d"
ALARM = "Severe abdominal pain"          # an alarm symptom → Urgent (BR-016)


def at(text):
    return datetime.strptime(text, "%Y-%m-%d %H:%M")


@pytest.fixture
def b(staff_id):
    return staff_id("Trần Thị B")


@pytest.fixture
def yen(staff_id):
    return staff_id("Hoàng Thị Yến")


@pytest.fixture
def hanh(staff_id):
    return staff_id("Lê Thị Hạnh")


@pytest.fixture
def doctor(staff_id):
    return staff_id("Vũ Minh Hải")


@pytest.fixture
def lan(user_id):
    return user_id("tci-000123")


@pytest.fixture
def mai(user_id):
    """U04: no nurse holds an open case of hers (her only case is escalated)."""
    return user_id("tci-000126")


# ---------------------------------------------------------------- her time on shift: start and grace (R2)

def test_shift_start_is_the_start_of_her_time_on_shift_with_its_grace(db, b, hanh):
    grace = db.execute("SELECT checkin_grace_min FROM STAFF_SHIFT WHERE staff_id = ?", (b,)).fetchone()[0]
    assert duty.shift_start(db, b, NOW) == (at("2026-09-27 07:00"), grace)
    assert duty.shift_start(db, b, at("2026-09-27 07:00")) == (at("2026-09-27 07:00"), grace)
    assert duty.shift_start(db, hanh, at("2026-09-28 02:00")) == (at("2026-09-27 19:00"), grace)   # past midnight
    assert duty.shift_start(db, hanh, at("2026-09-27 19:00")) == (at("2026-09-27 19:00"), grace)
    assert duty.shift_start(db, hanh, NOW) is None                                                   # not on shift


def test_shift_start_reads_the_grace_of_the_row_that_begins_her_time_on_shift(db, b):
    set_grace(db, b, 30)
    assert duty.shift_start(db, b, NOW) == (at("2026-09-27 07:00"), 30)


def test_a_day_shift_followed_by_a_night_shift_is_one_time_on_shift(db):
    nurse = add_nurse(db, (("5", "07:00", "19:00"), ("5", "19:00", "07:00")))                     # Friday day + night
    assert duty.shift_start(db, nurse, at("2026-09-26 03:00")) == (at("2026-09-25 07:00"), 15)
    assert duty.shift_start(db, nurse, at("2026-09-25 12:00")) == (at("2026-09-25 07:00"), 15)


def test_shifts_that_never_begin_within_a_week_have_no_start(db):
    nurse = add_nurse(db, (("1234567", "07:00", "19:00"), ("1234567", "19:00", "07:00")))        # like the demo nurse
    assert duty.on_shift(db, nurse, NOW)
    assert duty.shift_start(db, nurse, NOW) is None


# ---------------------------------------------------------------- who is present (BR-025 as amended, R1)

def test_present_needs_a_start(db, b, yen, hanh, doctor):
    assert assign.present(db, b, NOW) and assign.present(db, yen, NOW)          # seed: started at 07:00
    assert assign.started(db, b, NOW)["status"] == "On"
    assert not assign.present(db, S06, NOW)                                     # started, but Away since 07:00
    assert assign.started(db, S06, NOW) is not None
    assert not assign.present(db, hanh, NOW)                                    # not on shift
    assert not assign.present(db, hanh, at("2026-09-26 19:02"))                 # on shift, started only at 19:05
    assert assign.started(db, hanh, at("2026-09-26 19:02")) is None
    assert assign.present(db, hanh, at("2026-09-26 19:05"))
    assert not assign.present(db, hanh, at("2026-09-27 06:55"))                 # Off: she ended her shift at 06:50
    assert not assign.present(db, doctor, NOW)                                  # a doctor is never present


def test_a_nurse_on_shift_who_has_not_started_is_not_present(db):
    nurse = add_nurse(db)
    assert duty.on_shift(db, nurse, NOW)
    assert not assign.present(db, nurse, NOW)
    start_shift(db, nurse, at("2026-09-27 09:00"))
    assert assign.present(db, nurse, NOW)
    assert not assign.present(db, nurse, at("2026-09-27 08:59"))


def test_an_on_row_that_has_ended_no_longer_counts(db):
    nurse = add_nurse(db)
    db.execute("INSERT INTO STAFF_PRESENCE VALUES (?, ?, 'On', '2026-09-26 07:00', '2026-09-26 19:00')", (str(uuid.uuid4()), nurse))
    db.commit()
    assert assign.present(db, nurse, at("2026-09-26 12:00"))
    assert not assign.present(db, nurse, NOW)                                   # yesterday's start is not today's


def test_away_or_off_after_a_start_is_not_present(db):
    nurse = add_nurse(db)
    start_shift(db, nurse, at("2026-09-27 07:05"))
    db.execute("INSERT INTO STAFF_PRESENCE VALUES (?, ?, 'Away', '2026-09-27 09:00', NULL)", (str(uuid.uuid4()), nurse))
    db.commit()
    assert not assign.present(db, nurse, NOW)
    assert assign.presence(db, nurse, NOW)["status"] == "Away"                  # presence() reads Away / Off only
    other = add_nurse(db, name="Đỗ Thị Thử Hai")
    start_shift(db, other, at("2026-09-27 07:05"))
    db.execute("UPDATE STAFF_PRESENCE SET until = '2026-09-27 09:00' WHERE staff_id = ? AND status = 'On'", (other,))
    db.execute("INSERT INTO STAFF_PRESENCE VALUES (?, ?, 'Off', '2026-09-27 09:00', '2026-09-27 19:00')", (str(uuid.uuid4()), other))
    db.commit()
    assert not assign.present(db, other, NOW)
    assert assign.presence(db, other, NOW)["status"] == "Off"


# ---------------------------------------------------------------- "Start shift" (FR-044, R3, R8; US-7 scenarios 2, 3)

def refused(fn, *args):
    with pytest.raises(actions.ActionError) as e:
        fn(*args)
    return e.value.status, e.value.message


def test_start_shift_writes_one_on_row_until_the_end_of_her_time_on_shift(db):
    nurse = add_nurse(db)
    assign.start_shift(db, nurse, NOW)
    assert [tuple(r) for r in presence_rows(db, nurse)] == [("On", "2026-09-27 10:00", "2026-09-27 19:00")]
    assert assign.present(db, nurse, NOW)
    assert refused(assign.start_shift, db, nurse, NOW.replace(minute=30)) == (409, "You have already started your shift")
    assert len(presence_rows(db, nurse)) == 1


def test_start_shift_after_end_shift_is_refused(db):
    nurse = add_nurse(db)
    db.execute("INSERT INTO STAFF_PRESENCE VALUES (?, ?, 'On', '2026-09-27 07:05', '2026-09-27 09:00')", (str(uuid.uuid4()), nurse))
    db.execute("INSERT INTO STAFF_PRESENCE VALUES (?, ?, 'Off', '2026-09-27 09:00', '2026-09-27 19:00')", (str(uuid.uuid4()), nurse))
    db.commit()
    assert refused(assign.start_shift, db, nurse, NOW) == (409, "You have already ended this shift")
    assert len(presence_rows(db, nurse)) == 2


def test_only_a_nurse_on_shift_starts_a_shift(db, hanh, doctor):
    assert refused(assign.start_shift, db, hanh, NOW) == (403, "You are not on shift: you can only view cases")
    assert refused(assign.start_shift, db, doctor, NOW) == (403, "Only a nurse can do this")
    assert refused(assign.start_shift, db, str(uuid.uuid4()), NOW)[0] == 404
    assert db.execute("SELECT COUNT(*) FROM STAFF_PRESENCE").fetchone()[0] == 8                      # the seed's rows only


def test_a_nurse_whose_shifts_never_end_starts_with_no_end(db):
    nurse = add_nurse(db, (("1234567", "07:00", "19:00"), ("1234567", "19:00", "07:00")))        # like the demo nurse
    assign.start_shift(db, nurse, NOW)
    assert [tuple(r) for r in presence_rows(db, nurse)] == [("On", "2026-09-27 10:00", None)]
    assert assign.present(db, nurse, NOW.replace(day=30))


def test_a_case_nobody_holds_reaches_the_first_nurse_who_starts(db, mai, hanh):
    """BR-023, R8: at night the night nurse had not started, so the new case had no holder; at her start it is hers."""
    set_now(at("2026-09-28 01:00"))
    case = new_case(db, mai, at("2026-09-28 01:00"))
    assert case_row(db, case)["claimed_by"] is None
    set_now(at("2026-09-28 02:00"))
    assign.start_shift(db, hanh, at("2026-09-28 02:00"))
    last = assignments(db, case)[-1]
    assert (last["reason"], last["staff_id"], last["assigned_at"]) == ("New case", hanh, "2026-09-28 02:00")
    assert assign.settle(db, case, at("2026-09-28 03:00")) == 0


# ---------------------------------------------------------------- before the start she only looks (R4; US-7 scenarios 1, 5)

EARLY = at("2026-09-27 07:05")           # within the grace: nothing has moved yet


def held_by(db, nurse, yen, user, when=at("2026-09-27 07:01")):
    """A case the head nurse gave her before she started (as data written before D-140)."""
    set_now(when)
    case = new_case(db, user, when)
    assign.record(db, case, nurse, when, assign.HEAD_NURSE, by=yen)
    db.commit()
    return case


def test_a_nurse_who_has_not_started_gets_no_new_case_and_is_no_backup(db, mai, b, yen):
    nurse = add_nurse(db)                                                     # no open case, on shift, not started
    assert assign.choose(db, mai, NOW)[0] == b                               # B holds two cases, yet she is chosen
    assert assign.choose(db, mai, NOW, exclude={b}, skip_head=True)[0] is None
    start_shift(db, nurse, NOW)
    assert assign.choose(db, mai, NOW)[0] == nurse


def test_before_the_start_every_action_is_refused(db, mai, yen, staff_id):
    nurse = add_nurse(db)
    case = held_by(db, nurse, yen, mai)
    set_now(EARLY)
    before = db.execute("SELECT COUNT(*) FROM CASE_STATUS_HISTORY").fetchone()[0], len(assignments(db, case))
    for fn in (actions.take, actions.acknowledge, actions.mark_viewed, actions.escalate, actions.close_case, actions.hand_back):
        assert refused(fn, db, case, nurse, EARLY) == (403, "Start your shift first"), fn.__name__
    assert refused(actions.send_guidance, db, case, nurse, EARLY, "", "Mẹ nghỉ ngơi.") == (403, "Start your shift first")
    assert actions.allowed(db, case, nurse) == set()
    assert (db.execute("SELECT COUNT(*) FROM CASE_STATUS_HISTORY").fetchone()[0], len(assignments(db, case))) == before
    assert case_row(db, case)["status"] == "Not viewed"


def test_the_head_nurse_cannot_assign_to_a_nurse_who_has_not_started(db, mai, yen):
    nurse = add_nurse(db)
    set_now(NOW)
    case = new_case(db, mai, NOW)
    assert refused(actions.assign, db, case, yen, NOW, nurse) == (422, "Choose a nurse who is present")
    start_shift(db, nurse, NOW)
    actions.assign(db, case, yen, NOW, nurse)
    assert case_row(db, case)["claimed_by"] == nurse


def test_once_started_she_acts_even_while_away(db, mai, yen):
    nurse = add_nurse(db)
    case = held_by(db, nurse, yen, mai)
    start_shift(db, nurse, at("2026-09-27 07:02"))
    db.execute("INSERT INTO STAFF_PRESENCE VALUES (?, ?, 'Away', '2026-09-27 07:03', NULL)", (str(uuid.uuid4()), nurse))
    db.commit()
    set_now(EARLY)
    actions.mark_viewed(db, case, nurse, EARLY)
    assert case_row(db, case)["status"] == "Viewed"


def test_staff_info_says_whether_she_started_and_how_late_she_is(db, b, yen):
    nurse = add_nurse(db)
    set_now(EARLY)
    me = actions.staff_info(db, nurse)
    assert (me["on_duty"], me["started"], me["shift_began"], me["late_min"]) == (1, False, at("2026-09-27 07:00"), None)
    set_now(at("2026-09-27 07:20"))
    assert actions.staff_info(db, nurse)["late_min"] == 20                    # past the grace (15, STAFF_SHIFT)
    me = actions.staff_info(db, b)
    assert (me["on_duty"], me["started"], me["late_min"]) == (1, True, None)
    assert actions.staff_info(db, yen)["started"]


# ---------------------------------------------------------------- Away and End shift need a start (R5, R6; FR-041 note)

def test_away_and_end_shift_before_the_start_are_refused(db):
    nurse = add_nurse(db)
    assert refused(assign.away, db, nurse, EARLY) == (409, "Start your shift first")
    assert refused(assign.end_shift, db, nurse, EARLY, {}) == (409, "Start your shift first")
    assert presence_rows(db, nurse) == []


def test_end_shift_ends_her_start_and_a_new_start_is_refused(db):
    nurse = add_nurse(db)
    assign.start_shift(db, nurse, EARLY)
    held = assign.open_case_ids(db, nurse)
    notes = {c: ("Ổn định", "Đã xem", "Theo dõi tiếp") for c in held}
    assign.end_shift(db, nurse, NOW, notes)
    assert [tuple(r) for r in presence_rows(db, nurse)] == [("On", "2026-09-27 07:05", "2026-09-27 10:00"),
                                                            ("Off", "2026-09-27 10:00", "2026-09-27 19:00")]
    assert not assign.present(db, nurse, NOW)
    assert refused(assign.start_shift, db, nurse, NOW.replace(minute=30)) == (409, "You have already ended this shift")


def test_end_shift_right_after_the_start_keeps_the_on_row_one_minute_long(db):
    nurse = add_nurse(db)
    assign.start_shift(db, nurse, EARLY)
    assign.end_shift(db, nurse, EARLY, {c: ("Ổn định", "Đã xem", "Theo dõi tiếp") for c in assign.open_case_ids(db, nurse)})
    rows = {r["status"]: r for r in presence_rows(db, nurse)}
    assert (rows["On"]["until"], rows["Off"]["since"]) == ("2026-09-27 07:06", "2026-09-27 07:05")
    assert not assign.present(db, nurse, EARLY)


# ---------------------------------------------------------------- absent past the grace (BR-027, R7, R10; US-7 scenario 4)

def hers(db, nurse, user, when=EARLY):
    """An open case she holds and acknowledged, written before she started (as data written before D-140): BR-024
    would never move it."""
    set_now(when)
    case = new_case(db, user, when)
    assign.record(db, case, nurse, when, assign.NEW_CASE, acknowledged=when)
    db.commit()
    return case


def test_her_open_case_moves_once_the_grace_has_passed(db, mai, b):
    nurse = add_nurse(db)
    case = hers(db, nurse, mai)
    assert assign.settle(db, case, at("2026-09-27 07:14")) == 0
    assert assign.settle(db, case, NOW) == 1
    last = assignments(db, case)[-1]
    assert (last["reason"], last["staff_id"], last["assigned_at"]) == ("Absent", b, "2026-09-27 07:15")
    row = case_row(db, case)
    assert (row["claimed_by"], row["claimed_at"]) == (b, "2026-09-27 07:15")
    assert assign.settle(db, case, NOW) == 0                                 # written once


def test_the_grace_is_read_from_her_shift(db, mai, b):
    nurse = add_nurse(db)
    set_grace(db, nurse, 30)
    case = hers(db, nurse, mai)
    assign.settle(db, case, NOW)
    assert assignments(db, case)[-1]["assigned_at"] == "2026-09-27 07:30"


def test_with_no_nurse_present_the_case_has_no_holder_until_one_is(db, mai, b, yen):
    for nurse in (b, yen):                                                    # both stepped away from 07:02 to 08:00
        db.execute("INSERT INTO STAFF_PRESENCE VALUES (?, ?, 'Away', '2026-09-27 07:02', '2026-09-27 08:00')", (str(uuid.uuid4()), nurse))
    db.commit()
    nurse = add_nurse(db)
    case = hers(db, nurse, mai)
    assign.settle(db, case, NOW)
    moves = [(r["reason"], r["staff_id"], r["assigned_at"]) for r in assignments(db, case)][-2:]
    assert moves == [("Absent", None, "2026-09-27 07:15"), ("Absent", b, "2026-09-27 08:00")]


def test_a_nurse_who_started_within_the_grace_keeps_her_cases(db, mai):
    nurse = add_nurse(db)
    case = hers(db, nurse, mai)
    start_shift(db, nurse, at("2026-09-27 07:10"))
    assert assign.settle(db, case, NOW) == 0
    assert case_row(db, case)["claimed_by"] == nurse


def test_a_late_start_gets_nothing_back(db, mai, b):
    nurse = add_nurse(db)
    case = hers(db, nurse, mai)
    assign.settle(db, case, at("2026-09-27 07:20"))
    assign.acknowledge(db, case, b, at("2026-09-27 07:20"))                 # B accepts it: BR-024 does not move it again
    db.commit()
    start_shift(db, nurse, at("2026-09-27 07:30"))
    assert assign.settle(db, case, NOW) == 0
    assert case_row(db, case)["claimed_by"] == b


def test_a_nurse_whose_shifts_never_begin_is_never_absent(db, mai):
    nurse = add_nurse(db, (("1234567", "07:00", "19:00"), ("1234567", "19:00", "07:00")))        # like the demo nurse
    case = hers(db, nurse, mai)
    assert assign.settle(db, case, NOW) == 0
    assert assign.absent_nurses(db, NOW) == []


def test_absent_nurses_lists_who_has_not_started_past_the_grace(db):
    nurse = add_nurse(db)
    assert assign.absent_nurses(db, at("2026-09-27 07:14")) == []
    assert assign.absent_nurses(db, at("2026-09-27 07:15")) == [{"staff_id": nurse, "full_name": "Đỗ Thị Thử", "late_min": 15}]
    assert [n["late_min"] for n in assign.absent_nurses(db, NOW)] == [180]
    start_shift(db, nurse, at("2026-09-27 09:00"))
    assert assign.absent_nurses(db, NOW) == []
    other = add_nurse(db, name="Đỗ Thị Thử Hai")
    db.execute("INSERT INTO STAFF_PRESENCE VALUES (?, ?, 'On', '2026-09-27 07:05', '2026-09-27 09:00')", (str(uuid.uuid4()), other))
    db.execute("INSERT INTO STAFF_PRESENCE VALUES (?, ?, 'Off', '2026-09-27 09:00', '2026-09-27 19:00')", (str(uuid.uuid4()), other))
    db.commit()
    assert assign.absent_nurses(db, NOW) == []                               # she ended her shift: not absent


def test_the_header_notice_of_a_nurse_whose_shifts_never_begin_names_her_current_shift(db):
    """FR-044: the one-line notice needs a time; for the demo nurse (day and night every day) it is the start of the shift
    she is in now, while BR-027 never counts her late."""
    nurse = add_nurse(db, (("1234567", "07:00", "19:00"), ("1234567", "19:00", "07:00")))
    set_now(NOW)
    me = actions.staff_info(db, nurse)
    assert (me["started"], me["shift_began"], me["late_min"]) == (False, at("2026-09-27 07:00"), None)
    set_now(at("2026-09-28 02:00"))
    assert actions.staff_info(db, nurse)["shift_began"] == at("2026-09-27 19:00")
