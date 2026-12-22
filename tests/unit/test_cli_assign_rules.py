"""Case assignment rules after the flow review — spec-CLI v1.15.0 FR-044 (amended), FR-045, BR-023 – BR-027 notes
(D-169, proposed); feature specs/015-cli-assign-rules, research R1 – R20.

Seed (phase 2): at NOW (Sunday 27/09/2026 10:00) Trần Thị B and the head nurse Hoàng Thị Yến are present (started
07:00); the boundary nurse S06 is Away; Lê Thị Hạnh works 19:00 – 07:00; Vũ Minh Hải is the doctor on duty; Nguyễn Văn A
is the responsible doctor of Lan and Mai (Available); Phạm Quốc Dũng is Away. Grace 10 min. RESPONSE_RULE (team draft,
Pending SME): Urgent 5 / 15, High 10 / 30, Routine 10 / 30; weights 3 / 2 / 1; `max_load` 16. On Monday 28/09 nobody has
started the day shift (no seed On row), so at 07:05 B and Yến are on the roster, not present.
Every limit, weight and cap below is read from the tables, never written as a number in the code."""
from datetime import datetime

import pytest

from mb360.cli import actions, assign, roster
from tests.cli_helpers import NOW, add_nurse, make_away, new_case, presence_rows, start_shift

ALARM = "Severe abdominal pain"          # an alarm symptom → Urgent (BR-016); "Palpitations" → Routine
MONDAY = datetime(2026, 9, 28, 7, 5)


def at(text):
    return datetime.strptime(text, "%Y-%m-%d %H:%M")


@pytest.fixture
def b(staff_id):
    return staff_id("Trần Thị B")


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
def dung(staff_id):
    return staff_id("Phạm Quốc Dũng")


@pytest.fixture
def mai(user_id):
    """U04: no open case of hers is held by a nurse; her responsible doctor is Nguyễn Văn A (Available)."""
    return user_id("tci-000126")


@pytest.fixture
def lan(user_id):
    return user_id("tci-000123")


def moves(db, case_id):
    """(reason, staff, time, by) of every assignment of the case, oldest first."""
    return [(r["reason"], r["staff_id"], r["assigned_at"], r["assigned_by"]) for r in assign.rows(db, case_id)]


def last(db, case_id):
    return moves(db, case_id)[-1]


def rule(db, level):
    return dict(db.execute("SELECT * FROM RESPONSE_RULE WHERE level = ?", (level,)).fetchone())


def high_case(db, user, when):
    """An above-threshold blood pressure report (High) and its case, created at `when`."""
    from mb360.alr import cases, reports
    report = reports.store_report(db, user, {"metric": "Blood pressure", "systolic": "150", "diastolic": "95",
                                             "measured_at": when.strftime("%Y-%m-%dT%H:%M"), "symptoms": ["No symptoms"]}, when)
    case = cases.open_case(db, user, report["report_id"], "Metric report", when)
    db.commit()
    return case


# ---------------------------------------------------------------- FR-044 as amended: the start at the first request (R1)

def test_check_in_writes_one_on_row_until_the_end_of_her_shift(db):
    t = add_nurse(db)
    assert assign.check_in(db, t, at("2026-09-27 08:00")) is True
    assert [tuple(r) for r in presence_rows(db, t)] == [("On", "2026-09-27 08:00", "2026-09-27 19:00")]
    assert assign.check_in(db, t, at("2026-09-27 08:30")) is False
    assert len(presence_rows(db, t)) == 1


def test_check_in_does_nothing_for_a_doctor_off_shift_after_end_shift_or_in_the_replay(db, hai, staff_id):
    hanh = staff_id("Lê Thị Hạnh")
    t = add_nurse(db)
    assert assign.check_in(db, hai, NOW) is False
    assert assign.check_in(db, hanh, NOW) is False                          # not on shift at 10:00
    assert assign.check_in(db, hanh, at("2026-09-27 06:55")) is False       # she ended her night shift at 06:50
    with actions.replaying():
        assert assign.check_in(db, t, NOW) is False
    assert presence_rows(db, t) == []


def test_moves_due_before_her_start_are_written_first(db, mai):
    """L2: her case moved ("Absent") at the grace; when she arrives later she is present at once (L1), and the case that
    waited with nobody reaches the first nurse present — her."""
    t = add_nurse(db)
    case = new_case(db, mai, MONDAY)                                          # nobody present: a nurse on the roster
    assert last(db, case)[:2] == ("New case", t)                              # the least loaded on the roster (B holds 6)
    assign.check_in(db, t, at("2026-09-28 07:30"))
    assert [m[:3] for m in moves(db, case)] == [("New case", t, "2026-09-28 07:05"), ("Absent", None, "2026-09-28 07:10"),
                                                ("Absent", t, "2026-09-28 07:30")]
    assert presence_rows(db, t)[0]["since"] == "2026-09-28 07:30"


def test_a_nurse_who_has_not_started_is_never_refused(db, b, yen, mai):
    t = add_nurse(db)                                                         # 180 min late at NOW: absent
    make_away(db, b, "2026-09-27 09:30")
    make_away(db, yen, "2026-09-27 09:30")
    case = new_case(db, mai, NOW)                                             # nobody present or on the roster
    assert last(db, case)[1] is None
    actions.take(db, case, t, NOW)                                            # her request starts her shift first
    assert last(db, case)[:2] == ("New case", t)
    row = db.execute("SELECT status FROM CARE_CASE WHERE case_id = ?", (case,)).fetchone()
    assert row[0] == "Viewed" and assign.rows(db, case)[-1]["acknowledged_at"] == "2026-09-27 10:00"
    assert presence_rows(db, t)[0]["status"] == "On"
    assign.away(db, t, at("2026-09-27 10:05"))
    assert presence_rows(db, t)[-1]["status"] == "Away"
    u = add_nurse(db, name="Cao Thị Mẫu")
    assign.away(db, u, at("2026-09-27 10:06"))                               # D-168 refused this before a start
    assert sorted(r["status"] for r in presence_rows(db, u)) == ["Away", "On"]


# ---------------------------------------------------------------- BR-026: load in points (R9)

def test_load_counts_the_weight_of_each_open_case(db, b, mai):
    w = {lv: rule(db, lv)["load_weight"] for lv in ("Urgent", "High", "Routine")}
    assert assign.load(db, b) == 2 * w["Urgent"]                              # seed C9 + C10
    case = new_case(db, mai, NOW)
    assign.record(db, case, b, NOW, assign.TAKEN, acknowledged=NOW)
    db.commit()
    assert assign.load(db, b) == 2 * w["Urgent"] + w["Routine"]


def test_a_nurse_at_her_cap_in_points_is_skipped(db, b, lan):
    t = add_nurse(db)
    start_shift(db, t, at("2026-09-27 09:00"))
    db.execute("UPDATE STAFF SET max_load = ? WHERE staff_id = ?", (assign.load(db, b) + 1, b))
    first = new_case(db, lan, NOW)
    assert last(db, first)[1] == b                                            # her nurse, below her cap
    db.execute("UPDATE STAFF SET max_load = ? WHERE staff_id = ?", (assign.load(db, b), b))
    second = new_case(db, lan, NOW)
    assert last(db, second)[1] == t                                           # at her cap: skipped


def test_the_least_loaded_is_counted_in_points_not_cases(db, mai, user_id):
    t, u = add_nurse(db, name="Đỗ Thị Thử"), add_nurse(db, name="Cao Thị Mẫu")
    for n in (t, u):
        start_shift(db, n, at("2026-09-27 09:00"))
    for tci in ("tci-000128", "tci-000133"):                                  # two Routine cases for T: 2 points
        c = new_case(db, user_id(tci), at("2026-09-27 09:10"))
        assign.record(db, c, t, at("2026-09-27 09:10"), assign.TAKEN, acknowledged=at("2026-09-27 09:10"))
    c = new_case(db, user_id("tci-000123"), at("2026-09-27 09:10"), ALARM)  # one Urgent case for U: 3 points
    assign.record(db, c, u, at("2026-09-27 09:10"), assign.TAKEN, acknowledged=at("2026-09-27 09:10"))
    db.commit()
    case = new_case(db, mai, at("2026-09-27 09:20"))
    assert last(db, case)[1] == t


def test_over_the_cap_is_reported_in_points(db, b):
    db.execute("UPDATE STAFF SET max_load = ? WHERE staff_id = ?", (assign.load(db, b) - 1, b))
    over = assign.over_cap(db, NOW)
    assert [(o["staff_id"], o["load"], o["cap"]) for o in over] == [(b, assign.load(db, b), assign.load(db, b) - 1)]


# ---------------------------------------------------------------- BR-023: nobody present (R14, A3)

def test_with_no_nurse_present_a_case_that_is_not_urgent_goes_to_a_nurse_on_the_roster(db, b, mai):
    case = new_case(db, mai, MONDAY)
    assert not assign.nurses_present(db, MONDAY)
    assert moves(db, case) == [("New case", b, "2026-09-28 07:05", None)]    # the head nurse only when she is alone
    assign.check_in(db, b, at("2026-09-28 07:08"))
    assert len(moves(db, case)) == 1                                          # still hers once she is here


def test_past_the_grace_a_nurse_is_no_longer_on_the_roster(db, b, mai):
    case = new_case(db, mai, at("2026-09-28 07:12"))
    assert moves(db, case) == [("New case", None, "2026-09-28 07:12", None)]
    assign.check_in(db, b, at("2026-09-28 07:20"))
    assert last(db, case)[:3] == ("New case", b, "2026-09-28 07:20")


def test_a_nurse_present_comes_before_one_on_the_roster(db, yen, mai):
    start_shift(db, yen, at("2026-09-28 07:01"))
    case = new_case(db, mai, MONDAY)
    assert last(db, case)[1] == yen                                           # the only nurse present


def test_an_urgent_case_with_no_nurse_present_goes_to_the_doctor_on_duty(db, hai, mai):
    case = new_case(db, mai, MONDAY, ALARM)
    assert moves(db, case) == [("Doctor on duty", hai, "2026-09-28 07:05", None)]
    db.execute("UPDATE STAFF SET on_duty = 0 WHERE staff_id = ?", (hai,))
    other = new_case(db, mai, MONDAY, ALARM)
    assert moves(db, other) == [("All doctors", None, "2026-09-28 07:05", None)]


def test_a_case_that_waits_with_nobody_reaches_a_nurse_on_the_roster_at_her_shift_start(db, b, mai):
    case = new_case(db, mai, at("2026-09-28 06:55"))                          # the night nurse is past her grace
    assert last(db, case)[1] is None
    assign.settle(db, case, at("2026-09-28 07:01"))
    assert last(db, case)[:3] == ("New case", b, "2026-09-28 07:00")


# ---------------------------------------------------------------- BR-024: the nurse's windows (R2 – R4, R8, R15)

def test_a_backup_after_the_take_limit_once_then_the_head_nurse(db, b, yen, mai):
    t = add_nurse(db)
    start_shift(db, t, at("2026-09-27 09:00"))
    r = rule(db, "Routine")
    case = new_case(db, mai, NOW)
    assert last(db, case)[1] == t                                             # least loaded (B holds 6 points)
    assign.settle(db, case, at("2026-09-27 11:00"))
    a = NOW.replace(minute=r["take_within_min"])
    b_at = NOW.replace(minute=r["act_within_min"])
    assert [m[:3] for m in moves(db, case)][:3] == [("New case", t, "2026-09-27 10:00"), ("Late", b, a.strftime("%Y-%m-%d %H:%M")),
                                                     ("Late", yen, b_at.strftime("%Y-%m-%d %H:%M"))]


def test_a_lone_present_nurse_has_the_doctor_on_duty_as_backup(db, b, yen, hai, mai):
    make_away(db, yen, "2026-09-27 09:30")
    case = new_case(db, mai, NOW)
    assert last(db, case)[1] == b
    assign.settle(db, case, at("2026-09-27 10:10"))
    assert last(db, case)[:3] == ("Doctor on duty", hai, "2026-09-27 10:10")


def test_an_acknowledged_case_nobody_handles_still_moves(db, b, yen, mai):
    case = new_case(db, mai, NOW)
    actions.acknowledge(db, case, b, at("2026-09-27 10:01"))
    assign.settle(db, case, at("2026-09-27 10:29"))
    assert last(db, case)[1] == b
    assign.settle(db, case, at("2026-09-27 10:30"))
    assert last(db, case)[:3] == ("Late", yen, "2026-09-27 10:30")


def test_a_handled_case_does_not_move(db, b, mai):
    case = new_case(db, mai, NOW)
    actions.send_guidance(db, case, b, at("2026-09-27 10:05"), custom_text="Mẹ nghỉ ngơi và đo lại sau 15 phút.")
    assert assign.settle(db, case, at("2026-09-27 11:00")) == 0
    assert last(db, case)[1] == b


def test_the_head_nurse_window_then_the_system_reassigns(db, b, yen, mai):
    t = add_nurse(db)
    start_shift(db, t, at("2026-09-27 09:00"))
    case = new_case(db, mai, NOW)
    actions.acknowledge(db, case, t, at("2026-09-27 10:01"))                  # no backup: she acknowledged
    assign.settle(db, case, at("2026-09-27 10:39"))
    assert last(db, case)[:3] == ("Late", yen, "2026-09-27 10:30")
    assign.settle(db, case, at("2026-09-27 10:40"))
    assert last(db, case)[:3] == ("Reassigned", b, "2026-09-27 10:40")      # not the head nurse, not T who let it wait


def test_an_urgent_case_the_head_nurse_does_not_give_on_goes_to_the_doctor_on_duty(db, b, yen, hai, mai):
    case = new_case(db, mai, NOW, ALARM)
    actions.acknowledge(db, case, b, at("2026-09-27 10:01"))
    assign.settle(db, case, at("2026-09-27 10:20"))
    assert [m[:3] for m in moves(db, case)][-2:] == [("Late", yen, "2026-09-27 10:15"), ("Doctor on duty", hai, "2026-09-27 10:20")]


def test_with_no_head_nurse_present_the_system_reassigns_at_step_b(db, b, yen, hai, mai):
    make_away(db, yen, "2026-09-27 09:30")
    t = add_nurse(db)
    start_shift(db, t, at("2026-09-27 09:00"))
    case = new_case(db, mai, NOW)
    urgent = new_case(db, mai, NOW, ALARM)                                    # her nurse: T
    actions.acknowledge(db, case, t, at("2026-09-27 10:01"))
    actions.acknowledge(db, urgent, t, at("2026-09-27 10:01"))
    assign.settle(db, case, at("2026-09-27 10:30"))
    assert last(db, case)[:3] == ("Reassigned", b, "2026-09-27 10:30")
    assign.settle(db, urgent, at("2026-09-27 10:15"))
    assert last(db, urgent)[:3] == ("Doctor on duty", hai, "2026-09-27 10:15")


def test_after_the_head_nurse_the_new_holder_has_the_limits_again(db, b, yen, mai):
    t = add_nurse(db)
    start_shift(db, t, at("2026-09-27 09:00"))
    case = new_case(db, mai, NOW)
    actions.acknowledge(db, case, t, at("2026-09-27 10:01"))
    assign.settle(db, case, at("2026-09-27 10:30"))                          # (b): to the head nurse
    actions.assign(db, case, yen, at("2026-09-27 10:35"), b)
    assign.settle(db, case, at("2026-09-27 10:44"))
    assert last(db, case)[:2] == ("Head nurse", b)
    assign.settle(db, case, at("2026-09-27 10:45"))                          # not acknowledged within 10 min
    assert last(db, case)[:3] == ("Late", yen, "2026-09-27 10:45")
    actions.assign(db, case, yen, at("2026-09-27 10:50"), b)                 # "again"
    actions.acknowledge(db, case, b, at("2026-09-27 10:51"))
    assign.settle(db, case, at("2026-09-27 11:19"))
    assert last(db, case)[:2] == ("Head nurse", b)
    assign.settle(db, case, at("2026-09-27 11:20"))                          # not handled within 30 min of the move
    assert last(db, case)[:3] == ("Late", yen, "2026-09-27 11:20")


def test_hand_back_keeps_the_clock_and_taken_starts_it_again(db, b, yen, mai):
    t = add_nurse(db)
    start_shift(db, t, at("2026-09-27 09:00"))
    case = new_case(db, mai, NOW)
    actions.acknowledge(db, case, t, at("2026-09-27 10:01"))
    assign.settle(db, case, at("2026-09-27 10:30"))
    actions.assign(db, case, yen, at("2026-09-27 10:35"), t)                 # the clock starts again at 10:35
    actions.acknowledge(db, case, t, at("2026-09-27 10:36"))
    actions.hand_back(db, case, t, at("2026-09-27 10:40"))                   # to B; the clock of 10:35 goes on
    actions.acknowledge(db, case, b, at("2026-09-27 10:41"))
    assign.settle(db, case, at("2026-09-27 11:05"))
    assert last(db, case)[:3] == ("Late", yen, "2026-09-27 11:05")
    free = new_case(db, mai, NOW)
    assign.record(db, free, b, at("2026-09-27 10:50"), assign.TAKEN, acknowledged=at("2026-09-27 10:50"))
    db.commit()                                                               # "Taken": her own 30 min from 10:50
    assert assign.settle(db, free, at("2026-09-27 11:19")) == 0
    assign.settle(db, free, at("2026-09-27 11:20"))
    assert last(db, free)[:3] == ("Late", yen, "2026-09-27 11:20")


def test_seed_cases_c9_c10_stay_with_b_at_now_then_go_back_to_the_head_nurse(db, b, yen, lan):
    assert assign.settle_all(db, NOW) == 0
    c9, c10 = (r[0] for r in db.execute("SELECT case_id FROM CARE_CASE WHERE user_id = ? AND status = 'Not viewed' "
                                         "ORDER BY created_at", (lan,)))
    assert last(db, c9)[:3] == ("Head nurse", b, "2026-09-27 09:56")
    assign.settle(db, c9, at("2026-09-27 10:01"))
    assign.settle(db, c10, at("2026-09-27 10:02"))
    assert last(db, c9)[:3] == ("Late", yen, "2026-09-27 10:01")
    assert last(db, c10)[:3] == ("Late", yen, "2026-09-27 10:02")


# ---------------------------------------------------------------- BR-024 doctor steps, FR-045, BR-020 (R5, R6, R18)

def test_the_doctor_steps_when_nobody_takes_it_over(db, hai, van_a, mai):
    case = new_case(db, mai, MONDAY, ALARM)
    take = rule(db, "Urgent")["take_within_min"]
    assign.settle(db, case, at("2026-09-28 07:20"))
    assert [m[:3] for m in moves(db, case)][:3] == [
        ("Doctor on duty", hai, "2026-09-28 07:05"),
        ("Responsible doctor", van_a, MONDAY.replace(minute=5 + take).strftime("%Y-%m-%d %H:%M")),
        ("All doctors", None, MONDAY.replace(minute=5 + 2 * take).strftime("%Y-%m-%d %H:%M"))]


def test_an_away_responsible_doctor_is_skipped(db, van_a, mai):
    db.execute("UPDATE STAFF SET availability = 'Away' WHERE staff_id = ?", (van_a,))
    case = new_case(db, mai, MONDAY, ALARM)
    assign.settle(db, case, at("2026-09-28 07:10"))
    assert last(db, case)[:3] == ("All doctors", None, "2026-09-28 07:10")


def test_pass_to_another_doctor(db, hai, van_a, dung, mai):
    case = new_case(db, mai, MONDAY, ALARM)
    with pytest.raises(actions.ActionError) as e:
        actions.pass_on(db, case, van_a, at("2026-09-28 07:06"))              # not given to him
    assert e.value.status == 403
    actions.pass_on(db, case, hai, at("2026-09-28 07:06"))
    assert last(db, case) == ("Responsible doctor", van_a, "2026-09-28 07:06", hai)
    actions.pass_on(db, case, van_a, at("2026-09-28 07:07"))
    assert last(db, case) == ("All doctors", None, "2026-09-28 07:07", van_a)
    with pytest.raises(actions.ActionError):
        actions.pass_on(db, case, van_a, at("2026-09-28 07:08"))              # nobody named any more
    assert "pass_on" not in actions.allowed(db, case, dung)


def test_a_nurse_who_comes_before_a_doctor_took_it_over_gets_it(db, b, mai):
    case = new_case(db, mai, MONDAY, ALARM)
    assign.check_in(db, b, at("2026-09-28 07:08"))
    assert last(db, case)[:3] == ("New case", b, "2026-09-28 07:08")


def test_a_case_the_doctors_got_while_nurses_were_present_stays_with_them(db, b, yen, hai, mai):
    make_away(db, yen, "2026-09-27 09:30")
    case = new_case(db, mai, NOW)
    assign.settle(db, case, at("2026-09-27 10:10"))                          # the lone nurse's backup
    assert last(db, case)[:2] == ("Doctor on duty", hai)
    t = add_nurse(db)
    assign.check_in(db, t, at("2026-09-27 10:12"))
    assert last(db, case)[:2] == ("Doctor on duty", hai)


def test_the_doctor_it_is_given_to_or_any_doctor_at_all_doctors_takes_it_over(db, hai, van_a, dung, mai):
    case = new_case(db, mai, MONDAY, ALARM)
    with pytest.raises(actions.ActionError):
        actions.take_over(db, case, van_a, at("2026-09-28 07:06"))            # not his, not the doctor on duty's path
    actions.pass_on(db, case, hai, at("2026-09-28 07:06"))
    actions.pass_on(db, case, van_a, at("2026-09-28 07:07"))                 # All doctors
    with pytest.raises(actions.ActionError):
        actions.take_over(db, case, dung, at("2026-09-28 07:08"))             # Away
    actions.take_over(db, case, van_a, at("2026-09-28 07:08"))
    row = db.execute("SELECT status, assigned_doctor_id FROM CARE_CASE WHERE case_id = ?", (case,)).fetchone()
    assert tuple(row) == ("Escalated to doctor", van_a)


# ---------------------------------------------------------------- BR-025 End shift (R11), FR-043 roster (R10)

def _only_b_on_the_ward(db, b):
    db.execute("DELETE FROM STAFF_SHIFT WHERE staff_id <> ?", (b,))
    db.commit()


def test_end_shift_is_refused_when_nobody_can_take_her_cases(db, b, lan):
    _only_b_on_the_ward(db, b)
    notes = {c: ("Ổn định", "Đã gọi", "Theo dõi") for c in assign.open_case_ids(db, b)}
    with pytest.raises(actions.ActionError) as e:
        assign.end_shift(db, b, NOW, notes)
    assert (e.value.status, e.value.message) == (409, "Nobody can take over your cases now. Tell the head nurse.")
    assert presence_rows(db, b)[-1]["status"] == "On"                        # nothing written


def test_end_shift_is_allowed_when_a_nurse_works_when_her_shift_ends(db, b, hai, lan):
    _only_b_on_the_ward(db, b)
    t = add_nurse(db, shifts=(("1234567", "19:00", "07:00"),))
    notes = {c: ("Ổn định", "Đã gọi", "Theo dõi") for c in assign.open_case_ids(db, b)}
    held = assign.end_shift(db, b, NOW, notes)
    assign.settle_all(db, NOW)
    for case in held:                                                         # Urgent: the doctor on duty meanwhile
        assert [m[:2] for m in moves(db, case)][-2:] == [("Shift end", None), ("Doctor on duty", hai)]
        note = db.execute("SELECT handover_status FROM CASE_ASSIGNMENT WHERE case_id = ? AND reason = 'Shift end'", (case,)).fetchone()
        assert note[0] == "Ổn định"


def test_end_shift_with_no_open_case_is_allowed_even_alone(db, b):
    _only_b_on_the_ward(db, b)
    for case in assign.open_case_ids(db, b):
        db.execute("UPDATE CARE_CASE SET status = 'Escalated to doctor' WHERE case_id = ?", (case,))
    db.commit()
    assert assign.end_shift(db, b, NOW, {}) == []


def test_the_roster_shows_points_and_how_late_a_nurse_started(db, b):
    t = add_nurse(db)
    start_shift(db, t, at("2026-09-27 07:25"))
    rows = {n["staff_id"]: n for n in roster.now(db, NOW)["nurses"]}
    assert (rows[b]["load"], rows[b]["cap"], rows[b]["late_min"]) == (assign.load(db, b), 16, None)
    assert (rows[t]["state"], rows[t]["late_min"]) == ("Present", 25)
