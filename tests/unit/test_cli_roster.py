"""Roster page content — spec-CLI v1.14.0 FR-043, US-6 (D-161, proposed); research R11, R12. Read only.

NOW = Sunday 27/09/2026 10:00. Seed roster: Trần Thị B, the head nurse Hoàng Thị Yến and the boundary nurse S06 work
07:00 – 19:00 every day, Lê Thị Hạnh 19:00 – 07:00 every day; B, Yến and S06 started at 07:00, S06 is Away from 07:00;
B holds two open cases (C9, C10); every cap is 8; Vũ Minh Hải is the doctor on duty."""
from datetime import date, datetime

import pytest

from mb360.cli import assign, roster
from tests.cli_helpers import NOW, add_nurse, start_shift

S06 = "fadedc75-d27b-5ef7-b51f-d633f8dca42d"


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


def names(cell):
    return [n["staff_id"] for n in cell]


def written(db):
    return {t: db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            for t in ("STAFF_PRESENCE", "CASE_ASSIGNMENT", "CARE_CASE", "CASE_STATUS_HISTORY")}


# ---------------------------------------------------------------- the week grid (US-6 scenario 1)

def test_the_week_runs_monday_to_sunday_with_today_marked(db):
    week = roster.week(db, NOW)
    assert (week["from"], week["to"]) == (date(2026, 9, 21), date(2026, 9, 27))
    assert [d["date"].day for d in week["days"]] == [21, 22, 23, 24, 25, 26, 27]
    assert [d["today"] for d in week["days"]] == [False] * 6 + [True]


def test_one_row_per_shift_with_its_nurses_each_day(db, b, yen, hanh):
    week = roster.week(db, NOW)
    assert [(r["start"], r["end"]) for r in week["rows"]] == [("07:00", "19:00"), ("19:00", "07:00")]
    day, night = week["rows"]
    for cell in day["cells"]:
        assert set(names(cell)) == {b, yen, S06}
        assert [n["is_head_nurse"] for n in cell if n["staff_id"] == yen] == [1]
    for cell in night["cells"]:                                 # a night shift sits under the weekday it starts
        assert names(cell) == [hanh]


def test_a_nurse_appears_only_on_her_weekdays_and_an_empty_cell_is_empty(db):
    nurse = add_nurse(db, (("135", "07:00", "19:00"), ("2", "13:00", "19:00")))
    week = roster.week(db, NOW)
    assert [(r["start"], r["end"]) for r in week["rows"]] == [("07:00", "19:00"), ("13:00", "19:00"), ("19:00", "07:00")]
    day, afternoon, _ = week["rows"]
    assert [nurse in names(c) for c in day["cells"]] == [True, False, True, False, True, False, False]
    assert [names(c) for c in afternoon["cells"]] == [[], [nurse], [], [], [], [], []]


# ---------------------------------------------------------------- working now (US-6 scenario 2)

def state(panel, staff):
    return next(n for n in panel["nurses"] if n["staff_id"] == staff)


def test_working_now_gives_each_nurse_on_shift_her_state_and_open_cases(db, b, yen, hanh):
    panel = roster.now(db, NOW)
    assert {n["staff_id"] for n in panel["nurses"]} == {b, yen, S06}          # Hạnh is off shift
    assert {k: state(panel, b)[k] for k in ("state", "since", "open", "load", "cap")} == {
        "state": "Present", "since": at("2026-09-27 07:00"), "open": 2, "load": 6, "cap": 16}   # D-162: points (R9)
    assert (state(panel, yen)["state"], state(panel, yen)["open"]) == ("Present", 0)
    assert (state(panel, S06)["state"], state(panel, S06)["since"]) == ("Away", at("2026-09-27 07:00"))
    assert panel["doctor"]["full_name"] == "Vũ Minh Hải"


def test_a_nurse_who_has_not_started_then_ended(db):
    nurse = add_nurse(db)
    early = roster.now(db, at("2026-09-27 07:05"))
    assert (state(early, nurse)["state"], state(early, nurse)["late_min"]) == ("Not started", None)
    assert state(roster.now(db, NOW), nurse)["late_min"] == 180               # past the grace (15, STAFF_SHIFT)
    start_shift(db, nurse, at("2026-09-27 10:00"))
    assign.end_shift(db, nurse, at("2026-09-27 10:30"), {c: ("Ổn định", "Đã xem", "Theo dõi tiếp")
                                                          for c in assign.open_case_ids(db, nurse)})
    ended = state(roster.now(db, at("2026-09-27 11:00")), nurse)
    assert (ended["state"], ended["since"], ended["late_min"]) == ("Ended", at("2026-09-27 10:30"), None)


def test_no_doctor_on_duty(db):
    db.execute("UPDATE STAFF SET on_duty = 0 WHERE role = 'Doctor'")
    db.commit()
    assert roster.now(db, NOW)["doctor"] is None


def test_the_roster_writes_nothing(db):
    before = written(db)
    roster.week(db, NOW)
    roster.now(db, NOW)
    assert written(db) == before
