"""D-203 (proposed; spec-CLI BR-023, BR-024 as amended): an Urgent case reaches every nurse present at once and the first
to accept holds it; a High or Routine case still goes to one nurse, then to a backup."""
import re
from datetime import timedelta

import pytest

from mb360.cli import actions, assign, notices, nurse_view, queue
from tests.cli_helpers import NOW, assignments, case_row, make_present, new_case, set_now

ALARM = "Severe abdominal pain"
S06 = "fadedc75-d27b-5ef7-b51f-d633f8dca42d"


@pytest.fixture
def two(db, user_id, staff_id):
    """The two nurses present, and an Urgent case the system gave to `first`."""
    set_now(NOW)
    make_present(db, S06)
    case = new_case(db, user_id("tci-000126"), NOW, ALARM)
    first = case_row(db, case)["claimed_by"]
    other = next(n for n in (S06, staff_id("Trần Thị B")) if n != first)
    return case, first, other


def rings(db, staff):
    return [r["case_id"] for r in (queue.urgent_summary(db, actions.staff_info(db, staff)) or {"popup": []})["popup"]]


def test_both_nurses_get_it_and_the_second_can_accept_it(db, two, staff_id):
    case, first, other = two
    assert case in rings(db, first) and case in rings(db, other)
    assert case in [r["case_id"] for r in nurse_view.work(db, other, NOW)["now"]]
    assert [e["new"] for e in nurse_view.events(db, other, NOW) if e["case_id"] == case] == [True]
    before = notices.new_given(db, other)
    actions.acknowledge(db, case, other, NOW)
    assert notices.new_given(db, other) == before - 1
    assert case_row(db, case)["claimed_by"] == other and case_row(db, case)["status"] == "Viewed"
    assert case not in rings(db, first) and case not in rings(db, other)
    for act in (actions.acknowledge, actions.take):
        with pytest.raises(actions.ActionError):
            act(db, case, first, NOW)
    assert actions.allowed(db, case, first) == set()


def test_once_the_first_accepts_the_other_is_left_alone(db, two):
    case, first, other = two
    actions.acknowledge(db, case, first, NOW)
    assert case not in rings(db, other) and len(assignments(db, case)) == 1
    with pytest.raises(actions.ActionError):
        actions.acknowledge(db, case, other, NOW)


def test_the_clock_still_counts_from_the_mothers_report(db, two):
    case, first, other = two
    later = NOW + timedelta(minutes=4)
    set_now(later)
    actions.acknowledge(db, case, other, later)
    assert assign.limit(db, case, later)["due"] == NOW + timedelta(minutes=15)      # RESPONSE_RULE Urgent act limit of the seed


def test_a_high_case_goes_to_one_nurse(db, user_id, staff_id):
    set_now(NOW)
    make_present(db, S06)
    case = new_case(db, user_id("tci-000126"), NOW, "Palpitations")
    first = case_row(db, case)["claimed_by"]
    other = next(n for n in (S06, staff_id("Trần Thị B")) if n != first)
    assert not assign.offered(db, case_row(db, case), other, NOW)
    with pytest.raises(actions.ActionError):
        actions.acknowledge(db, case, other, NOW)


def test_not_offered_to_the_head_nurse_or_when_she_chose_the_nurse(db, two, staff_id):
    case, first, other = two
    yen = staff_id("Hoàng Thị Yến")
    assert not assign.offered(db, case_row(db, case), yen, NOW)
    actions.assign(db, case, yen, NOW, other)
    assert not assign.offered(db, case_row(db, case), first, NOW) and case not in rings(db, first)


def test_the_second_nurses_pages_show_the_button(client, db, two):
    case, first, other = two
    page = client.get(f"/staff/{other}/cases/{case}").text
    assert re.search(rf'action="/staff/{other}/cases/{case}/acknowledge"', page)
    assert "data-ack-popup" in client.get(f"/staff/{other}/roster").text
    client.post(f"/staff/{other}/cases/{case}/acknowledge")
    late = client.post(f"/staff/{first}/cases/{case}/acknowledge")          # both tapped: the second sees the case, not an error
    assert late.status_code == 303 and late.headers["location"].endswith("?updated=1")
