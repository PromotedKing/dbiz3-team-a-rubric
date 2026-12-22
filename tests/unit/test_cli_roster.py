"""Roster page content — spec-CLI v1.14.0 FR-043, US-6 (D-168, proposed); research R11, R12. Read only.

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
        "state": "Present", "since": at("2026-09-27 07:00"), "open": 2, "load": 6, "cap": 16}   # D-169: points (R9)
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
    roster.board(db, NOW, roster.now(db, NOW), S06)
    assert written(db) == before


# ---------------------------------------------------------------- one row per nurse (D-182, proposed: frames 9a and 9b)

def board(db, when, me=S06, **more):
    return roster.board(db, when, roster.now(db, when), me, **more)


def row(group, staff):
    return next(p for p in group["people"] if p["staff_id"] == staff)


def kinds(person):
    return [c and c["kind"] for c in person["cells"]]


def test_the_running_shift_comes_first_and_today_shows_who_works(db, b, yen, hanh):
    day, night = board(db, NOW, me=b)["groups"]
    assert (day["running"], night["running"], day["counts"], night["counts"]) == (True, False, [3] * 7, [1] * 7)
    assert [p["staff_id"] for p in day["people"]] == [b, yen, S06]                 # the viewer, the head nurse, then the others
    assert kinds(row(day, b)) == ["past"] * 6 + ["present"] and kinds(row(day, S06))[-1] == "away"
    assert kinds(row(night, hanh)) == ["past"] * 6 + ["next"] and row(night, hanh)["live"] is None
    assert (row(day, b)["live"]["open"], row(day, b)["shifts"]) == (2, 7)


def test_a_night_shift_stays_under_the_day_it_began(db, b, hanh):
    early = at("2026-09-27 02:00")                                                 # Sunday; the shift began on Saturday
    night, day = board(db, early)["groups"]
    assert night["running"] and kinds(row(night, hanh))[5:] == ["present", "next"]
    assert row(night, hanh)["cells"][5]["since"] == at("2026-09-26 19:05")
    db.execute("DELETE FROM STAFF_PRESENCE WHERE staff_id = ?", (hanh,))           # the same night, never started (BR-027)
    absent = row(board(db, early)["groups"][0], hanh)
    assert kinds(absent)[5] == "absent" and absent["cells"][5]["late_min"] == 7 * 60
    assert kinds(row(day, b))[5:] == ["past", "next"]
    late = board(db, at("2026-09-27 20:00"))["groups"]
    assert late[0]["night"] and kinds(row(late[1], b))[-1] == "done"               # over, but still today


def test_not_started_within_the_grace_then_ended(db):
    nurse = add_nurse(db, (("7", "07:00", "19:00"),))
    assert kinds(row(board(db, at("2026-09-27 07:05"))["groups"][0], nurse)) == [None] * 6 + ["waiting"]
    start_shift(db, nurse, at("2026-09-27 07:05"))
    assign.end_shift(db, nurse, at("2026-09-27 09:00"), {})
    found = row(board(db, NOW)["groups"][0], nurse)
    assert kinds(found)[-1] == "ended" and found["cells"][-1]["since"] == at("2026-09-27 09:00")


def test_another_week_and_one_shift_only(db, b, hanh):
    after = board(db, NOW, offset=1)
    assert {k for g in after["groups"] for p in g["people"] for k in kinds(p)} == {"next"}
    assert all(p["live"] is None for g in after["groups"] for p in g["people"])
    assert [g["night"] for g in board(db, NOW, shift="night")["groups"]] == [True]
    assert [g["night"] for g in board(db, NOW, shift="day")["groups"]] == [False]
