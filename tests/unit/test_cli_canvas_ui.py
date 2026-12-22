"""Rules behind the D-171 screens — spec-CLI v1.17.0 BR-029 (reminders from RESPONSE_RULE), FR-047, research R2, R4,
R5, R8 of specs/017-cli-canvas-ui.

NOW = Sunday 27/09/2026 10:00. A Routine case of Lan (her nurse is Trần Thị B, BR-022) created at 09:45; RESPONSE_RULE
team draft: Routine take 10 / act 30 min, Urgent take 5 / act 15 min."""
from datetime import timedelta

import pytest

from mb360.cli import actions, assign, queue
from tests.cli_helpers import NOW, assignments, case_row, new_case, reply, set_now


@pytest.fixture(autouse=True)
def fake_llm(monkeypatch):
    monkeypatch.setenv("MB360_LLM", "fake")


def rule(db, level):
    return db.execute("SELECT * FROM RESPONSE_RULE WHERE level = ?", (level,)).fetchone()


@pytest.fixture
def routine(db, user_id):
    case = new_case(db, user_id("tci-000123"), NOW.replace(minute=0, hour=9) + timedelta(minutes=45))
    return case


def holder(db, case):
    return case_row(db, case)["claimed_by"]


def test_a_case_not_acknowledged_is_not_reminded(db, routine):
    assert [r for r in assign.reminders(db, holder(db, routine), NOW) if r["case_id"] == routine] == []


def test_an_acknowledged_case_is_reminded_every_take_limit_until_the_act_limit(db, routine):
    nurse = holder(db, routine)
    actions.acknowledge(db, routine, nurse, NOW.replace(hour=9, minute=47))
    r = rule(db, "Routine")
    found = [x for x in assign.reminders(db, nurse, NOW) if x["case_id"] == routine]
    assert len(found) == 1
    x = found[0]
    start = NOW.replace(hour=9, minute=45)                     # BR-024: the clock of the creation (R2)
    assert (x["start"], x["every"], x["until"], x["interrupts"]) == (start, r["take_within_min"], r["act_within_min"], 0)
    assert x["shown"] == 15 // r["take_within_min"]            # 09:55 has passed, 10:05 has not
    assert x["next_at"] == start + timedelta(minutes=(x["shown"] + 1) * r["take_within_min"])
    assert x["left"] == r["act_within_min"] - 15


def test_the_last_reminder_comes_before_the_case_moves_on(db, routine):
    nurse = holder(db, routine)
    actions.acknowledge(db, routine, nurse, NOW.replace(hour=9, minute=47))
    r = rule(db, "Routine")
    last = NOW.replace(hour=9, minute=45) + timedelta(minutes=r["act_within_min"] - 1)
    x = next(x for x in assign.reminders(db, nurse, last) if x["case_id"] == routine)
    assert x["shown"] == -(-r["act_within_min"] // r["take_within_min"]) - 1 and x["next_at"] is None


def test_a_case_she_answered_is_not_reminded(db, routine):
    nurse = holder(db, routine)
    actions.acknowledge(db, routine, nurse, NOW.replace(hour=9, minute=47))
    reply(db, routine, nurse, NOW.replace(hour=9, minute=50))
    assert [x for x in assign.reminders(db, nurse, NOW) if x["case_id"] == routine] == []


def test_an_urgent_case_interrupts(db, user_id):
    case = new_case(db, user_id("tci-000123"), NOW.replace(hour=9, minute=58), symptom="Severe abdominal pain")
    nurse = holder(db, case)
    actions.acknowledge(db, case, nurse, NOW.replace(hour=9, minute=59))
    x = next(x for x in assign.reminders(db, nurse, NOW.replace(hour=10, minute=4)) if x["case_id"] == case)
    r = rule(db, "Urgent")
    assert (x["level"], x["every"], x["until"], x["interrupts"]) == ("Urgent", r["take_within_min"], r["act_within_min"], 1)
    assert x["shown"] == 1


def test_the_doctor_holding_an_escalated_case_is_reminded_from_the_escalation(db, routine):
    nurse = holder(db, routine)
    doctor = actions.escalate(db, routine, nurse, NOW.replace(hour=9, minute=50))
    x = next(x for x in assign.reminders(db, doctor, NOW) if x["case_id"] == routine)
    r = rule(db, "Routine")
    assert x["start"] == NOW.replace(hour=9, minute=50) and x["until"] == r["act_within_min"]
    assert x["shown"] == 10 // r["take_within_min"]
    assert [x for x in assign.reminders(db, nurse, NOW) if x["case_id"] == routine] == []   # the doctor's now


def test_the_deadline_is_the_take_limit_then_the_act_limit(db, routine):
    r = rule(db, "Routine")
    nurse = holder(db, routine)
    assigned = assignments(db, routine)[-1]["assigned_at"]
    assert assign.limit(db, routine, NOW)["due"] == queue.parse_time(assigned) + timedelta(minutes=r["take_within_min"])
    actions.acknowledge(db, routine, nurse, NOW.replace(hour=9, minute=47))
    assert assign.limit(db, routine, NOW)["due"] == NOW.replace(hour=9, minute=45) + timedelta(minutes=r["act_within_min"])
    reply(db, routine, nurse, NOW.replace(hour=9, minute=50))
    assert assign.limit(db, routine, NOW) is None              # handled: no limit is running


def test_due_soonest_puts_the_case_closest_to_its_limit_first(db, user_id, routine):
    later = new_case(db, user_id("tci-000123"), NOW.replace(hour=9, minute=58))
    rows = [r for r in queue.list_cases(db, None) if r["case_id"] in (routine, later)]
    rows = queue.with_limits(db, rows, NOW)
    assert [r["case_id"] for r in queue.sort_cases(rows, queue.DUE)] == [routine, later]
    assert all(r["left"] is not None for r in rows)


def test_the_bar_turns_amber_when_at_most_one_take_limit_is_left(db, routine):
    nurse = holder(db, routine)
    actions.acknowledge(db, routine, nurse, NOW.replace(hour=9, minute=47))
    r = rule(db, "Routine")
    at = NOW.replace(hour=9, minute=45) + timedelta(minutes=r["act_within_min"] - r["take_within_min"])
    row = queue.with_limits(db, [queue.find(db, routine)], at)[0]
    assert row["bar"] == "soon"
    row = queue.with_limits(db, [queue.find(db, routine)], at - timedelta(minutes=1))[0]
    assert row["bar"] == "ok"
    row = queue.with_limits(db, [queue.find(db, routine)], at + timedelta(minutes=r["take_within_min"]))[0]
    assert row["bar"] == "late"


def test_the_demo_replay_writes_no_move(db, routine):
    before = len(assignments(db, routine))
    with actions.replaying():
        assert assign.settle(db, routine, NOW.replace(hour=12)) == 0
    assert len(assignments(db, routine)) == before
    set_now(NOW)
