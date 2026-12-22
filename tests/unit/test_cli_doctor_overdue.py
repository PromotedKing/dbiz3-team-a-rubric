"""A case a doctor does not answer in time — spec-CLI v1.16.0 BR-028, FR-046 (D-170, proposed); feature
specs/016-cli-doctor-overdue, research R1 – R9.

Seed: at NOW (Sunday 27/09/2026 10:00) Trần Thị B and the head nurse Hoàng Thị Yến are present; Vũ Minh Hải is the doctor
on duty; Nguyễn Văn A is the backup doctor on duty and the responsible doctor of Lan (tci-000123), so a case of Lan
escalated by a nurse goes to him (BR-011). A "Palpitations" case is Routine: take 10, act 30 (RESPONSE_RULE, read from the
table below, never written in the code)."""
from datetime import timedelta

import pytest

from mb360.cli import actions, assign
from tests.cli_helpers import NOW, assignments, case_row, make_away, new_case


@pytest.fixture
def yen(staff_id):
    return staff_id("Hoàng Thị Yến")


@pytest.fixture
def hai(staff_id):
    return staff_id("Vũ Minh Hải")


@pytest.fixture
def van_a(staff_id):
    return staff_id("Nguyễn Văn A")


@pytest.fixture
def rule(db):
    row = db.execute("SELECT take_within_min, act_within_min FROM RESPONSE_RULE WHERE level = 'Routine'").fetchone()
    return timedelta(minutes=row[0]), timedelta(minutes=row[1])


ESCALATED_AT = NOW.replace(hour=9, minute=50)


@pytest.fixture
def escalated(db, user_id, van_a):
    """A Routine case of Lan, created 09:45, escalated by its nurse at 09:50 to her responsible doctor Nguyễn Văn A."""
    case = new_case(db, user_id("tci-000123"), NOW.replace(hour=9, minute=45))
    nurse = case_row(db, case)["claimed_by"]
    assert actions.escalate(db, case, nurse, ESCALATED_AT) == van_a
    return case


def doctor_reply(db, case, doctor, at):
    actions.send_guidance(db, case, doctor, at, custom_text="Mẹ nghỉ ngơi, đo lại huyết áp sau 15 phút.")


def last(db, case):
    return assignments(db, case)[-1]


# ---------------------------------------------------------------- R1, R2: in time, nothing moves

def test_a_doctor_who_answers_in_time_keeps_the_case(db, escalated, van_a, rule):
    take, act = rule
    doctor_reply(db, escalated, van_a, ESCALATED_AT + act - timedelta(minutes=1))
    assert assign.settle(db, escalated, ESCALATED_AT + act * 3) == 0
    assert case_row(db, escalated)["assigned_doctor_id"] == van_a


def test_nothing_moves_before_act_within_min(db, escalated, rule):
    take, act = rule
    assert assign.settle(db, escalated, ESCALATED_AT + act - timedelta(minutes=1)) == 0


def test_a_nurse_reply_does_not_count_for_the_doctor(db, escalated, yen, rule):
    take, act = rule
    nurse = case_row(db, escalated)["claimed_by"]
    actions.send_guidance(db, escalated, nurse, ESCALATED_AT + timedelta(minutes=5), custom_text="Y tá đã báo bác sĩ.")
    assign.settle(db, escalated, ESCALATED_AT + act)
    assert (last(db, escalated)["reason"], last(db, escalated)["staff_id"]) == ("Doctor overdue", yen)


# ---------------------------------------------------------------- BR-028: to the head nurse, then on

def test_not_answered_in_time_it_goes_to_the_head_nurse_and_the_doctor_keeps_it(db, escalated, yen, van_a, rule):
    take, act = rule
    nurse = case_row(db, escalated)["claimed_by"]
    assert assign.settle(db, escalated, ESCALATED_AT + act) == 1
    row = last(db, escalated)
    assert (row["reason"], row["staff_id"], row["assigned_at"]) == ("Doctor overdue", yen, "2026-09-27 10:20")
    case = case_row(db, escalated)
    assert (case["assigned_doctor_id"], case["claimed_by"], case["status"]) == (van_a, nurse, "Escalated to doctor")
    assert assign.waiting_for_head(db, case) and assign.left_to_give(db, case, ESCALATED_AT + act) == take.seconds // 60
    assert assign.settle(db, escalated, ESCALATED_AT + act) == 0                   # reading twice writes nothing more


def test_the_head_nurse_gives_it_to_the_doctor_on_duty(db, escalated, yen, hai, rule):
    take, act = rule
    when = ESCALATED_AT + act + timedelta(minutes=2)
    assert actions.give_doctor(db, escalated, yen, when) == hai
    row = last(db, escalated)
    assert (row["reason"], row["staff_id"], row["assigned_by"]) == ("Doctor on duty", hai, yen)
    case = case_row(db, escalated)
    assert case["assigned_doctor_id"] == hai and not assign.waiting_for_head(db, case)
    assert "guidance" in actions.allowed(db, escalated, hai)
    assert actions.receivers(db, escalated, when) == {hai}


def test_only_a_head_nurse_and_only_a_case_waiting_for_her(db, escalated, staff_id, yen, rule):
    take, act = rule
    nurse = case_row(db, escalated)["claimed_by"]
    with pytest.raises(actions.ActionError) as e:
        actions.give_doctor(db, escalated, yen, ESCALATED_AT + act - timedelta(minutes=1))
    assert e.value.status == 409                                                   # not waiting for her yet
    with pytest.raises(actions.ActionError) as e:
        actions.give_doctor(db, escalated, nurse, ESCALATED_AT + act)
    assert e.value.status == 403
    assert "give_doctor" not in actions.allowed(db, escalated, nurse)


def test_a_head_nurse_who_does_not_act_lets_the_system_give_it_on(db, escalated, hai, rule):
    take, act = rule
    assign.settle(db, escalated, ESCALATED_AT + act + take)
    row = last(db, escalated)
    assert (row["reason"], row["staff_id"], row["assigned_by"], row["assigned_at"]) == ("Doctor on duty", hai, None, "2026-09-27 10:30")
    assert case_row(db, escalated)["assigned_doctor_id"] == hai


def test_with_no_head_nurse_present_the_system_gives_it_on_at_once(db, escalated, yen, hai, rule):
    take, act = rule
    make_away(db, yen, since="2026-09-27 10:00")
    assign.settle(db, escalated, ESCALATED_AT + act)
    reasons = [r["reason"] for r in assignments(db, escalated)]
    assert "Doctor overdue" not in reasons and last(db, escalated)["staff_id"] == hai


def test_the_late_doctors_answer_while_she_waits_ends_her_part(db, escalated, yen, van_a, rule):
    take, act = rule
    assign.settle(db, escalated, ESCALATED_AT + act)
    doctor_reply(db, escalated, van_a, ESCALATED_AT + act + timedelta(minutes=1))
    assert assign.settle(db, escalated, ESCALATED_AT + act + take * 3) == 0
    case = case_row(db, escalated)
    assert case["assigned_doctor_id"] == van_a and not assign.waiting_for_head(db, case)
    assert "give_doctor" not in actions.allowed(db, escalated, yen)


# ---------------------------------------------------------------- R4: the doctor on duty late → the backup doctor

def test_when_the_doctor_on_duty_is_late_the_backup_doctor_gets_it(db, escalated, yen, hai, van_a, rule):
    take, act = rule
    first = ESCALATED_AT + act + take                                              # the system gives it to Hải at 10:30
    assign.settle(db, escalated, first + act)                                      # Hải silent until 11:00 → the head nurse
    assert (last(db, escalated)["reason"], last(db, escalated)["staff_id"]) == ("Doctor overdue", yen)
    assert actions.give_doctor(db, escalated, yen, first + act) == van_a
    row = last(db, escalated)
    assert (row["reason"], row["staff_id"], row["assigned_by"]) == ("Backup doctor", van_a, yen)


def test_no_backup_doctor_the_responsible_doctor(db, escalated, user_id, hai, van_a):
    db.execute("UPDATE STAFF SET backup_on_duty = 0")
    db.commit()
    case = case_row(db, escalated)
    assert assign.other_doctor(db, case, hai, NOW) == (van_a, "Responsible doctor")


def test_nobody_available_every_doctor(db, escalated, hai, van_a, rule):
    take, act = rule
    db.execute("UPDATE STAFF SET backup_on_duty = 0")
    db.execute("UPDATE STAFF SET availability = 'Away' WHERE staff_id = ?", (hai,))
    db.commit()
    assign.settle(db, escalated, ESCALATED_AT + act + take)
    row = last(db, escalated)
    assert (row["reason"], row["staff_id"]) == ("All doctors", None)
    assert case_row(db, escalated)["assigned_doctor_id"] is None
    assert actions.receivers(db, escalated, ESCALATED_AT + act + take) is None    # every doctor (BR-011 step 4)
    assert assign.settle(db, escalated, ESCALATED_AT + act * 10) == 0             # "All doctors" stays (R5)


def test_the_new_doctor_has_act_within_min_again(db, escalated, hai, rule):
    take, act = rule
    given = ESCALATED_AT + act + take
    assign.settle(db, escalated, given + act - timedelta(minutes=1))
    assert last(db, escalated)["reason"] == "Doctor on duty"
    doctor_reply(db, escalated, hai, given + act - timedelta(minutes=1))
    assert assign.settle(db, escalated, given + act * 5) == 0


def staff_id_a(db):
    return db.execute("SELECT staff_id FROM STAFF WHERE full_name = 'Nguyễn Văn A'").fetchone()[0]


def test_a_take_over_starts_the_doctors_clock(db, user_id, hai, rule):
    """BR-020 / R2: an Urgent case the doctor on duty took over counts from his take-over."""
    urgent = db.execute("SELECT take_within_min, act_within_min FROM RESPONSE_RULE WHERE level = 'Urgent'").fetchone()
    monday = NOW.replace(day=28, hour=7, minute=5)                                 # no nurse present: the doctor on duty
    case = new_case(db, user_id("tci-000126"), monday, "Severe abdominal pain")
    actions.take_over(db, case, hai, monday + timedelta(minutes=3))
    assert assign.settle(db, case, monday + timedelta(minutes=3 + urgent[1] - 1)) == 0
    assign.settle(db, case, monday + timedelta(minutes=3 + urgent[1]))
    # no head nurse present yet on Monday: the system gives it on at once; Hải is the late doctor → the backup doctor
    assert (last(db, case)["reason"], last(db, case)["staff_id"]) == ("Backup doctor", staff_id_a(db))
