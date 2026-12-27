"""Screens of D-171 — spec-CLI v1.17.0 §7.6, FR-033 (amended), FR-047, BR-029; specs/017-cli-canvas-ui/contracts/
http-routes.md.

NOW = Sunday 27/09/2026 10:00. Present: nurse Trần Thị B and the head nurse Hoàng Thị Yến; Vũ Minh Hải is the doctor on
duty, Nguyễn Văn A the backup doctor on duty and the responsible doctor of Lan."""
import re
from datetime import timedelta

import pytest

from mb360.cli import actions
from tests.cli_helpers import NOW, case_row, make_away, new_case, set_now
from tests.integration.helpers import vi


@pytest.fixture(autouse=True)
def fake_llm(monkeypatch):
    monkeypatch.setenv("MB360_LLM", "fake")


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
def routine(db, user_id):
    return new_case(db, user_id("tci-000123"), NOW.replace(hour=9, minute=45))


def menu(html):
    return re.search(r'<nav class="staff-nav".*?</nav>', html, re.S).group(0)


def menu_pages(html):
    return set(re.findall(r'href="/staff/[^/"]+/([a-z-]+)"', menu(html)))


# (1) the menu by role ------------------------------------------------------------------------------------------------

def test_the_nurse_menu_is_overview_case_list_calls_and_notifications(client, b):
    page = client.get(f"/staff/{b}/dashboard").text
    assert menu_pages(page) == {"dashboard", "cases", "calls", "notifications"}                # calls: D-219 (proposed)
    assert f'href="/staff/{b}/roster"' in page                                      # FR-043: linked from the Overview
    assert client.get(f"/staff/{b}/roster").status_code == 200


def test_the_head_nurse_menu_adds_assign_roster_and_measures(client, yen):
    page = client.get(f"/staff/{yen}/dashboard").text
    assert menu_pages(page) == {"assign", "dashboard", "roster", "cases", "metrics", "notifications"}
    assert vi("Coordinate") in menu(page) and vi("Follow-up") in menu(page)


def test_the_doctor_menu_has_his_three_pages(client, hai):
    page = client.get(f"/staff/{hai}/dashboard").text                                                # D-184 (proposed)
    assert menu_pages(page) == {"dashboard", "cases", "notifications"}
    assert f'href="/staff/{hai}/mothers"' in page and f'href="/staff/{hai}/roster"' in page           # FR-048: from "My work"


def test_the_case_board_still_opens_at_its_address(client, b):
    assert client.get(f"/staff/{b}/board").status_code == 200


# (2) – (4) the nurse's list -----------------------------------------------------------------------------------------

def test_a_nurse_sees_only_her_cases_with_no_shared_tabs(client, db, b, yen, user_id, routine):
    other = new_case(db, user_id("tci-000126"), NOW.replace(hour=9, minute=50))
    actions.assign(db, other, yen, NOW.replace(hour=9, minute=51), yen)        # a case of the head nurse
    page = client.get(f"/staff/{b}/cases").text
    assert 'class="case-tabs"' not in page and "data-row-take" not in page
    owners = set(re.findall(r'data-owner="([^"]*)"', page))
    assert owners == {b}
    assert re.search(r'data-active-filter="To handle"', page)
    assert f'data-row-case="{other}"' not in page
    assert client.get(f"/staff/{b}/cases?scope=all").text.count('data-owner="') == page.count('data-owner="')


def test_the_head_nurse_sees_the_whole_ward_by_scope(client, yen):
    page = client.get(f"/staff/{yen}/cases").text                                   # D-183: the tabs became a filter
    assert 'data-scope="all"' in page and vi("Scope: {x}", x=vi("Whole ward")) in page


def test_due_soonest_is_the_default_order_and_rows_show_the_time_left(client, db, b, user_id, routine):
    later = new_case(db, user_id("tci-000123"), NOW.replace(hour=9, minute=58))
    page = client.get(f"/staff/{b}/cases").text
    assert 'data-sort="Due soonest"' in page and vi("Sort: Due soonest") in page
    order = re.findall(r'data-row-case="([^"]+)"', page)
    assert order.index(routine) < order.index(later)
    assert re.search(rf'data-row-case="{later}"[^>]*>.*?data-left="\d+"', page, re.S)


def test_the_list_states_the_act_limits_of_response_rule(client, db, b, yen):
    acts = dict(db.execute("SELECT level, act_within_min FROM RESPONSE_RULE").fetchall())
    limits = {"u": acts["Urgent"], "h": acts["High"], "r": acts["Routine"]}
    # D-182, D-183 (proposed): the nurse and the head nurse read it under the table
    assert vi("Urgent {u} min · High {h} min · Routine {r} min. Past it, the case goes to the head nurse.",
              **limits) in client.get(f"/staff/{yen}/cases").text
    assert vi("Urgent {u} min · High {h} min · Routine {r} min. Past it, the case goes to the head nurse.",
              **limits) in client.get(f"/staff/{b}/cases").text


def test_the_doctor_can_sort_by_due_soonest(client, hai):
    assert 'data-sort="Due soonest"' in client.get(f"/staff/{hai}/cases").text


# (5) in-page reminders ----------------------------------------------------------------------------------------------

def test_every_page_carries_the_reminders_of_the_cases_she_holds(client, db, routine):
    nurse = case_row(db, routine)["claimed_by"]
    actions.acknowledge(db, routine, nurse, NOW.replace(hour=9, minute=47))
    take, act = db.execute("SELECT take_within_min, act_within_min FROM RESPONSE_RULE WHERE level = 'Routine'").fetchone()
    for path in ("dashboard", "cases", f"cases/{routine}"):
        page = client.get(f"/staff/{nurse}/{path}").text
        assert 'data-reminders' in page and 'data-now="2026-09-27T10:00:00"' in page
        tag = re.search(rf'<span data-remind-case="{routine}"[^>]*>', page).group(0)
        for attr in (f'data-start="2026-09-27T09:45:00"', f'data-every="{take}"', f'data-until="{act}"', 'data-interrupts="0"'):
            assert attr in tag
    assert vi("Seen") in page and vi("Open case now") in page


def test_the_case_list_says_how_many_reminders_were_shown(client, db, routine):
    nurse = case_row(db, routine)["claimed_by"]
    actions.acknowledge(db, routine, nurse, NOW.replace(hour=9, minute=47))
    assert vi("reminded {n} times", n=1) in client.get(f"/staff/{nurse}/cases").text


# (6) – (7) the head nurse -------------------------------------------------------------------------------------------

def test_the_assign_page_follows_the_design(client, db, yen, b, routine):
    make_away(db, b, since="2026-09-27 09:30")
    set_now(NOW + timedelta(minutes=25))           # B is away and never acknowledged: the case comes back to Yến
    page = client.get(f"/staff/{yen}/assign").text
    assert re.search(r'data-need-count="(\d+)"', page)
    n = int(re.search(r'data-need-count="(\d+)"', page).group(1))
    assert vi("{n} cases are overdue", n=n) in page                                  # D-183: the words of the canvas
    assert "data-give" in page and ("data-self" in page or "data-row-take" in page)     # give it on, or take it herself
    page = client.get(f"/staff/{yen}/assign?case={routine}").text                   # the box where she chooses
    assert 'data-undo-delay="5"' in page and vi("Undo") in page
    assert vi("Who is free") in page and vi("Cannot be given now") in page
    assert re.search(rf'data-cannot="{b}"', page)
    assert re.search(rf'data-doctor-on-duty>{vi("Dr. {name}", name="Vũ Minh Hải")}', page)


def test_the_head_nurse_overview_says_how_many_cases_wait_for_her(client, db, yen, b, routine):
    make_away(db, b, since="2026-09-27 09:30")
    set_now(NOW + timedelta(minutes=25))
    page = client.get(f"/staff/{yen}/dashboard").text
    n = int(re.search(r'data-need-count="(\d+)"', page).group(1))
    assert n >= 1 and vi("{n} cases need you to assign them", n=n) in page and f'href="/staff/{yen}/assign"' in page


# (8) roster ---------------------------------------------------------------------------------------------------------

def test_the_roster_is_one_column_per_day_with_markers(client, db, yen, b):
    make_away(db, b, since="2026-09-27 09:30")
    page = client.get(f"/staff/{yen}/roster").text
    assert len(re.findall(r'data-roster-day="\d"', page)) == 7
    assert re.search(rf'<tr class="me" data-roster-nurse="{yen}"', page)                 # D-182: one row per nurse
    assert re.search(rf'data-shift-cell="{b} 2026-09-27 07:00" data-kind="away"', page) and vi("from {time}", time="09:30") in page


# (9) the screens of D-170 ------------------------------------------------------------------------------------------

@pytest.fixture
def escalated(db, routine):
    actions.escalate(db, routine, case_row(db, routine)["claimed_by"], NOW.replace(hour=9, minute=50))
    return routine


def test_an_escalated_case_names_its_doctor(client, db, yen, escalated):
    page = client.get(f"/staff/{yen}/cases?status=All").text
    assert f'data-doctor-now>{vi("Dr. {name}", name="Nguyễn Văn A")}' in page
    assert vi("Doctor: {name}", name="Nguyễn Văn A") in client.get(f"/staff/{yen}/cases/{escalated}").text


def test_while_it_waits_for_the_head_nurse_the_list_says_so(client, db, yen, escalated):
    set_now(NOW.replace(hour=10, minute=22))
    assert vi("Waiting for the head nurse") in client.get(f"/staff/{yen}/cases?status=All").text


def test_the_previous_doctor_sees_who_has_the_case_now(client, db, staff_id, user_id):
    case = new_case(db, user_id("tci-000133"), NOW.replace(hour=9, minute=45))    # a mother with no responsible doctor
    actions.escalate(db, case, case_row(db, case)["claimed_by"], NOW.replace(hour=9, minute=50))   # → Hải, on duty
    set_now(NOW.replace(hour=11, minute=15))    # 10:30 the backup doctor A; silent → 11:10 back to Hải (BR-028)
    a = staff_id("Nguyễn Văn A")
    r = client.get(f"/staff/{a}/cases/{case}")
    assert r.status_code == 403
    assert vi("This case is now with another doctor") in r.text and "Vũ Minh Hải" in r.text
    assert f'href="/staff/{a}/cases"' in r.text


# (10) the nurse's notifications ------------------------------------------------------------------------------------

def test_the_nurse_sees_the_cases_given_to_her(client, db, routine):
    nurse = case_row(db, routine)["claimed_by"]
    r = client.get(f"/staff/{nurse}/notifications")
    assert r.status_code == 200
    assert f'data-given="{routine}"' in r.text and vi("New") in r.text
    assert re.search(r'data-notice-count="(\d+)"', menu(r.text))
    actions.acknowledge(db, routine, nurse, NOW.replace(hour=9, minute=47))
    page = client.get(f"/staff/{nurse}/notifications").text
    assert re.search(rf'data-given="{routine}"[^>]*data-new="0"', page)


# (11) – (12) sound prompt and no "Hand back" ----------------------------------------------------------------------

def test_the_sound_prompt_is_on_the_page_of_a_nurse_on_shift(client, b):
    page = client.get(f"/staff/{b}/cases").text
    assert "data-sound-prompt" in page and vi("Turn on") in page and vi("Sound for urgent cases is off") in page


def test_no_hand_back_button(client, db, routine):
    nurse = case_row(db, routine)["claimed_by"]
    actions.acknowledge(db, routine, nurse, NOW.replace(hour=9, minute=47))
    page = client.get(f"/staff/{nurse}/cases/{routine}?done=take").text
    assert "data-hand-back" not in page and "/hand-back" not in page
