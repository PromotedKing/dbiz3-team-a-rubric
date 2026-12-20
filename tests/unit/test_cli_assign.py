"""Automatic case assignment — spec-CLI v1.13.0 BR-023 – BR-026, FR-038 – FR-041, amended BR-014, BR-015, BR-019,
BR-020 (D-139, proposed). Feature specs/013-cli-auto-assign; readings R6 – R8 of research.md confirmed 19/12/2026.

Seed at NOW (Sunday 27/09/2026 10:00): Trần Thị B and the head nurse Hoàng Thị Yến are present on the day shift;
the boundary nurse S06 is on the day shift but Away; Lê Thị Hạnh works nights and ended early on 27/09 (Off 06:50 –
07:00). Lan's Urgent cases C9 / C10 were given back to B by the head nurse at 09:56 / 09:57. Limits come from
RESPONSE_RULE (team draft as of D-141, proposed: Urgent 5 / 15, High 10 / 30, Routine 10 / 30 min). D-141 (research R20):
the tests below that encoded the D-139 limits or rules are rewritten to the new ones, each keeping the rule it tests;
the new rules themselves are tested in test_cli_assign_rules.py."""
from datetime import datetime

import pytest

from mb360.cli import actions, assign, duty, queue
from tests.cli_helpers import (NOW, assignments, case_row, history, make_away, make_present, new_case, present_nurses,
                               set_now, start_shift)

ALARM = "Severe abdominal pain"          # an alarm symptom → Urgent (BR-016)
S06 = "fadedc75-d27b-5ef7-b51f-d633f8dca42d"


@pytest.fixture
def mai(user_id):
    """U04: her only case (C4) is escalated, so no nurse holds an open case of hers (R8)."""
    return user_id("tci-000126")


@pytest.fixture
def lan(user_id):
    return user_id("tci-000123")


@pytest.fixture
def b(staff_id):
    return staff_id("Trần Thị B")


@pytest.fixture
def yen(staff_id):
    return staff_id("Hoàng Thị Yến")


@pytest.fixture
def hanh(staff_id):
    return staff_id("Lê Thị Hạnh")


def at(text):
    return datetime.strptime(text, "%Y-%m-%d %H:%M")


# ---------------------------------------------------------------- present (BR-025, R2)

def test_present_means_on_shift_and_not_away_or_off(db, b, yen, hanh, staff_id):
    assert assign.present(db, b, NOW) and assign.present(db, yen, NOW)
    assert not assign.present(db, S06, NOW)                                  # on shift, Away since 07:00
    assert not assign.present(db, hanh, NOW)                                 # not on shift
    assert assign.present(db, hanh, at("2026-09-26 23:00"))                  # night shift, past midnight below
    assert assign.present(db, hanh, at("2026-09-27 06:45"))
    assert not assign.present(db, hanh, at("2026-09-27 06:55"))             # Off: she ended her shift at 06:50
    assert not assign.present(db, b, at("2026-09-26 15:10"))                # her break (Away 15:00 – 15:20)
    assert assign.present(db, b, at("2026-09-26 15:20"))                    # back with "I'm back"
    assert not assign.present(db, staff_id("Vũ Minh Hải"), NOW)             # a doctor is never given a case
    assert present_nurses(db, NOW) == ["Hoàng Thị Yến", "Trần Thị B"]


def test_a_night_shift_crossing_midnight_ends_at_seven(db, hanh):
    start_shift(db, hanh, at("2026-09-28 19:00"))                            # D-140: present once she started
    assert assign.present(db, hanh, at("2026-09-28 23:30"))
    assert assign.present(db, hanh, at("2026-09-29 06:59"))
    assert not assign.present(db, hanh, at("2026-09-29 07:00"))


# ---------------------------------------------------------------- choose (BR-023, BR-026, R3, R8)

def test_the_nurse_with_fewer_open_cases_is_chosen(db, mai, b):
    """US-5 scenario 1: S06 (no open case) is chosen over B (C9, C10); B's escalated C4 does not count (R8)."""
    make_present(db, S06)
    assert assign.open_cases(db, b) == 2
    assert assign.choose(db, mai, NOW) == (S06, False)


def test_her_nurse_comes_first(db, lan, b):
    """US-5 scenario 2: B holds Lan's open cases, so Lan's new case goes to B although S06 has none."""
    make_present(db, S06)
    assert assign.choose(db, lan, NOW) == (b, False)


def test_tie_goes_to_who_last_held_her_case_then_by_name(db, mai, b):
    make_present(db, S06)
    db.execute("UPDATE CARE_CASE SET claimed_by = NULL, claimed_at = NULL WHERE status IN ('Not viewed', 'Viewed')")
    assert assign.choose(db, mai, NOW)[0] == b                               # B took Mai's C4 (her latest assignment)
    db.execute("DELETE FROM CASE_ASSIGNMENT")
    assert assign.choose(db, mai, NOW)[0] == S06                             # then by name: "Nguyễn …" before "Trần …"


def test_the_head_nurse_only_when_she_is_alone(db, mai, b, yen):
    assert assign.choose(db, mai, NOW)[0] == b                               # B and the head nurse present → B
    make_away(db, b, "2026-09-27 09:59")
    assert assign.choose(db, mai, NOW)[0] == yen                             # she is the only one left


def test_the_cap_skips_a_nurse_unless_everyone_is_at_it(db, mai, b):
    make_present(db, S06)
    db.execute("UPDATE STAFF SET max_load = 2 WHERE staff_id = ?", (b,))
    assert assign.choose(db, mai, NOW) == (S06, False)
    make_away(db, S06, "2026-09-27 09:59")
    assert assign.choose(db, mai, NOW) == (b, True)                          # everyone at the cap: least loaded, over the cap


def test_nobody_present_gives_nobody(db, mai):
    assert assign.choose(db, mai, at("2026-09-27 06:55")) == (None, False)   # Hạnh Off, the day shift not started


# ---------------------------------------------------------------- record (N8, R4)

def test_record_writes_the_row_and_the_holder(db, mai, b, yen):
    case = new_case(db, mai, at("2026-09-27 09:58"))
    assign.record(db, case, b, at("2026-09-27 09:59"), assign.HEAD_NURSE, by=yen)
    last = assignments(db, case)[-1]
    assert (last["staff_id"], last["reason"], last["assigned_by"], last["acknowledged_at"]) == (b, "Head nurse", yen, None)
    assert (case_row(db, case)["claimed_by"], case_row(db, case)["claimed_at"]) == (b, "2026-09-27 09:59")
    assign.record(db, case, None, at("2026-09-27 09:59"), assign.SHIFT_END)
    assert (case_row(db, case)["claimed_by"], case_row(db, case)["claimed_at"]) == (None, None)
    import sqlite3
    with pytest.raises(sqlite3.IntegrityError):                              # ck_assignment_nobody
        assign.record(db, case, None, at("2026-09-27 09:59"), assign.LATE)


# ---------------------------------------------------------------- a new case is assigned at once (FR-038)

def test_a_new_case_is_assigned_when_it_is_created(db, mai, b):
    case = new_case(db, mai, at("2026-09-27 09:30"))
    rows = assignments(db, case)
    assert [(r["reason"], r["staff_id"], r["assigned_at"]) for r in rows] == [("New case", b, "2026-09-27 09:30")]
    assert case_row(db, case)["claimed_by"] == b


def test_with_nobody_present_the_case_has_no_holder_then_goes_to_the_first_nurse(db, mai, b):
    case = new_case(db, mai, at("2026-09-27 06:55"))
    assert [(r["reason"], r["staff_id"]) for r in assignments(db, case)] == [("New case", None)]
    set_now(at("2026-09-27 07:05"))                     # D-141 (R15): she has `take_within_min` to acknowledge it
    assign.settle(db, case, at("2026-09-27 07:05"))
    rows = assignments(db, case)
    assert [(r["reason"], r["staff_id"], r["assigned_at"]) for r in rows][-1] == ("New case", b, "2026-09-27 07:00")


# ---------------------------------------------------------------- acknowledge (FR-039, BR-024)

def test_acknowledge_records_viewed_and_the_time(db, mai, b):
    case = new_case(db, mai, at("2026-09-27 09:58"))
    actions.acknowledge(db, case, b, NOW)
    assert case_row(db, case)["status"] == "Viewed"
    assert history(db, case)["Viewed"]["changed_by"] == b
    assert assignments(db, case)[-1]["acknowledged_at"] == "2026-09-27 10:00"


def test_only_the_assigned_nurse_acknowledges(db, mai, yen):
    case = new_case(db, mai, at("2026-09-27 09:58"))
    with pytest.raises(actions.ActionError) as e:
        actions.acknowledge(db, case, yen, NOW)
    assert e.value.status in (403, 409)
    assert assignments(db, case)[-1]["acknowledged_at"] is None


def test_acknowledge_is_refused_on_an_escalated_case(db, user_id, b):
    c4 = db.execute("SELECT case_id FROM CARE_CASE WHERE status = 'Escalated to doctor'").fetchone()[0]
    with pytest.raises(actions.ActionError) as e:
        actions.acknowledge(db, c4, b, NOW)
    assert e.value.status == 409


def test_her_first_action_acknowledges_the_case(db, mai, b):
    case = new_case(db, mai, at("2026-09-27 09:58"))
    actions.send_guidance(db, case, b, NOW, custom_text="Mẹ nghỉ ngơi.")
    assert assignments(db, case)[-1]["acknowledged_at"] == "2026-09-27 10:00"


# ---------------------------------------------------------------- moves (FR-040, BR-024, R5, R7)

def test_an_unacknowledged_urgent_case_moves_to_a_backup_then_to_the_head_nurse(db, mai, b, yen):
    """US-5 scenarios 3 and 4: written at the time each move became due, whenever the page is read."""
    make_present(db, S06)
    case = new_case(db, mai, at("2026-09-27 09:30"), ALARM)
    assert case_row(db, case)["claimed_by"] == S06                           # a lower load than B
    assert assign.settle(db, case, at("2026-09-27 09:45")) == 2
    rows = [(r["reason"], r["staff_id"], r["assigned_at"]) for r in assignments(db, case)]
    assert rows == [("New case", S06, "2026-09-27 09:30"), ("Late", b, "2026-09-27 09:35"), ("Late", yen, "2026-09-27 09:45")]
    assert assign.settle(db, case, at("2026-09-27 09:45")) == 0              # read twice, written once


def test_no_backup_present_skips_step_a(db, mai, b, yen):
    case = new_case(db, mai, at("2026-09-27 09:30"), ALARM)
    assign.settle(db, case, at("2026-09-27 09:45"))
    assert [(r["reason"], r["staff_id"], r["assigned_at"]) for r in assignments(db, case)] == [
        ("New case", b, "2026-09-27 09:30"), ("Late", yen, "2026-09-27 09:45")]


def test_the_limits_come_from_response_rule(db, mai, b):
    db.execute("UPDATE RESPONSE_RULE SET act_within_min = 45 WHERE level = 'Urgent'")
    case = new_case(db, mai, at("2026-09-27 09:30"), ALARM)
    assert assign.settle(db, case, NOW) == 0                                 # 09:30 + 45 min is still ahead


def test_a_case_handled_in_time_does_not_move(db, mai, b):
    """D-141 (proposed, 4b): acknowledging alone no longer stops the clock — a response to the mother does (R4)."""
    case = new_case(db, mai, at("2026-09-27 09:30"), ALARM)
    set_now(at("2026-09-27 09:32"))
    actions.send_guidance(db, case, b, at("2026-09-27 09:32"), custom_text="Mẹ nghỉ ngơi.")
    assert assign.settle(db, case, NOW) == 0
    assert case_row(db, case)["claimed_by"] == b


def test_the_seed_cases_given_by_the_head_nurse_do_not_move_at_now(db):
    """Seed C9 / C10: given back to B by the head nurse at 09:56 / 09:57, not acknowledged — D-141 (R3): the move
    started the clock again, so at NOW they are still inside her 5 minutes (test_cli_assign_rules.py: they move at
    10:01 / 10:02)."""
    open_ids = [r[0] for r in db.execute("SELECT case_id FROM CARE_CASE WHERE status = 'Not viewed'")]
    assert sum(assign.settle(db, c, NOW) for c in open_ids) == 0
    assert assign.settle_all(db, NOW) == 0


def test_at_night_the_doctor_on_duty_is_the_lone_nurses_backup(db, mai, hanh, staff_id):
    """D-141 (proposed, R8): the night nurse is alone, so step (a) gives the case to the doctor on duty with a row of its
    own; he answers for it and may take it over (R5)."""
    night = at("2026-09-26 22:30")
    set_now(at("2026-09-26 22:35"))
    case = new_case(db, mai, night, ALARM)
    assert case_row(db, case)["claimed_by"] == hanh
    assert assign.settle(db, case, at("2026-09-26 22:35")) == 1
    hai = staff_id("Vũ Minh Hải")
    last = assignments(db, case)[-1]
    assert (last["reason"], last["staff_id"], last["assigned_at"]) == ("Doctor on duty", hai, "2026-09-26 22:35")
    assert actions.accountable(db, actions._case(db, case))["staff_id"] == hai
    assert "take_over" in actions.allowed(db, case, hai)


def test_a_shift_that_ends_without_end_shift_moves_her_cases_without_a_note(db, mai, b, hanh):
    start_shift(db, hanh, at("2026-09-27 19:00"))                            # D-140: the night nurse starts on time
    case = new_case(db, mai, at("2026-09-27 18:30"))
    set_now(at("2026-09-27 18:35"))
    actions.acknowledge(db, case, b, at("2026-09-27 18:35"))
    set_now(at("2026-09-27 19:05"))                     # D-141 (R15): the night nurse then has 10 min to acknowledge
    assert assign.settle(db, case, at("2026-09-27 19:05")) == 1
    last = assignments(db, case)[-1]
    assert (last["reason"], last["staff_id"], last["assigned_at"], last["handover_status"]) == ("Shift end", hanh, "2026-09-27 19:00", None)


# ---------------------------------------------------------------- amended actions (BR-014, BR-015, BR-019, BR-020, R6)

def test_take_case_only_when_nobody_holds_it(db, mai, b, yen):
    make_away(db, b, "2026-09-27 09:00")
    make_away(db, yen, "2026-09-27 09:00")
    case = new_case(db, mai, at("2026-09-27 09:30"))
    assert case_row(db, case)["claimed_by"] is None                          # nobody present
    actions.take(db, case, b, NOW)                                           # on shift, so she may take it (BR-014)
    last = assignments(db, case)[-1]
    assert (last["reason"], last["staff_id"], last["acknowledged_at"]) == ("Taken", b, "2026-09-27 10:00")
    with pytest.raises(actions.ActionError):
        actions.take(db, case, yen, NOW)


def test_the_head_nurse_assigns_to_a_nurse_present(db, mai, b, yen):
    case = new_case(db, mai, at("2026-09-27 09:58"))
    with pytest.raises(actions.ActionError) as e:
        actions.assign(db, case, yen, NOW, S06)                              # S06 is Away
    assert e.value.status == 422
    make_present(db, S06)
    actions.assign(db, case, yen, NOW, S06)
    last = assignments(db, case)[-1]
    assert (last["reason"], last["staff_id"], last["assigned_by"]) == ("Head nurse", S06, yen)


def test_hand_back_goes_to_another_nurse_present(db, mai, b, yen):
    case = new_case(db, mai, at("2026-09-27 09:58"))
    actions.hand_back(db, case, b, NOW)
    last = assignments(db, case)[-1]
    assert (last["reason"], last["staff_id"]) == ("Handed back", yen)       # the only other nurse present


def test_hand_back_is_refused_when_no_other_nurse_is_present(db, mai, b, yen):
    """R6 (confirmed): she keeps the case."""
    make_away(db, yen, "2026-09-27 09:00")
    case = new_case(db, mai, at("2026-09-27 09:58"))
    assert "hand_back" not in actions.allowed(db, case, b)
    with pytest.raises(actions.ActionError) as e:
        actions.hand_back(db, case, b, NOW)
    assert e.value.status == 409 and case_row(db, case)["claimed_by"] == b


def test_the_doctor_on_duty_may_take_over_an_urgent_case_not_acknowledged(db, mai, b, staff_id):
    doctor = staff_id("Vũ Minh Hải")
    late = new_case(db, mai, at("2026-09-27 09:40"), ALARM)                  # 20 min ≥ doctor_after_min 15
    fresh = new_case(db, mai, at("2026-09-27 09:50"), ALARM)
    set_now(at("2026-09-27 09:51"))
    actions.acknowledge(db, fresh, b, at("2026-09-27 09:51"))
    set_now(NOW)
    assign.settle_all(db, NOW)
    assert "take_over" in actions.allowed(db, late, doctor)
    assert "take_over" not in actions.allowed(db, fresh, doctor)


# ---------------------------------------------------------------- Away, I'm back, End shift (FR-041, BR-025, R8)

def test_away_gives_her_no_new_case_but_she_keeps_hers(db, mai, b, yen):
    assign.away(db, b, NOW)
    case = new_case(db, mai, at("2026-09-27 10:00"))
    assert case_row(db, case)["claimed_by"] == yen                           # the head nurse, now alone
    assert assign.open_cases(db, b) == 2                                     # C9, C10 stay with B
    with pytest.raises(actions.ActionError) as e:
        assign.away(db, b, NOW)
    assert e.value.status == 409
    assign.back(db, b, at("2026-09-27 10:05"))
    assert assign.present(db, b, at("2026-09-27 10:05"))
    with pytest.raises(actions.ActionError):
        assign.back(db, b, at("2026-09-27 10:06"))


def test_a_doctor_has_no_presence(db, staff_id):
    with pytest.raises(actions.ActionError) as e:
        assign.away(db, staff_id("Vũ Minh Hải"), NOW)
    assert e.value.status == 403


def test_end_shift_needs_a_note_for_each_open_case(db, b):
    c9, c10 = [r[0] for r in db.execute("SELECT case_id FROM CARE_CASE WHERE claimed_by = ? AND status = 'Not viewed' ORDER BY created_at", (b,))]
    before = db.execute("SELECT COUNT(*) FROM CASE_ASSIGNMENT").fetchone()[0]
    with pytest.raises(actions.ActionError) as e:
        assign.end_shift(db, b, NOW, {c9: ("Chưa liên lạc được", "Đã gọi 1 lần", "Gọi lại lúc 10:30")})
    assert e.value.status == 422
    with pytest.raises(actions.ActionError) as e:
        assign.end_shift(db, b, NOW, {c: ("x" * 501, "y", "z") for c in (c9, c10)})
    assert e.value.status == 422
    assert db.execute("SELECT COUNT(*) FROM CASE_ASSIGNMENT").fetchone()[0] == before
    assert assign.present(db, b, NOW)


def test_end_shift_hands_her_cases_over_with_the_note(db, b, yen):
    """US-5 scenario 5."""
    c9, c10 = [r[0] for r in db.execute("SELECT case_id FROM CARE_CASE WHERE claimed_by = ? AND status = 'Not viewed' ORDER BY created_at", (b,))]
    note = ("Đau bụng, chưa liên lạc được", "Đã gọi 1 lần", "Gọi lại lúc 10:30")
    assign.end_shift(db, b, NOW, {c9: note, c10: note})
    assert not assign.present(db, b, NOW)
    off = db.execute("SELECT status, since, until FROM STAFF_PRESENCE WHERE staff_id = ? ORDER BY since DESC", (b,)).fetchone()
    assert tuple(off) == ("Off", "2026-09-27 10:00", "2026-09-27 19:00")
    for c in (c9, c10):
        last = assignments(db, c)[-1]
        assert (last["reason"], last["staff_id"], last["handover_status"], last["handover_done"], last["handover_next"]) == (
            "Shift end", yen, *note)
    assert duty.shift_end(db, b, NOW).strftime("%H:%M") == "19:00"
