"""D-183 (proposed): the head nurse's screens after the canvas "Ref UI Điều dưỡng trưởng (bản ghép)" of 22/12/2026. Look only:
these tests also hold that no rule, right or stored value moves.

NOW = Sunday 27/09/2026 10:00. Present: nurse Trần Thị B and the head nurse Hoàng Thị Yến; Vũ Minh Hải is the doctor on duty."""
import re
from datetime import timedelta

import pytest

from mb360 import audit, clock
from mb360.cli import actions, head_view
from tests.cli_helpers import NOW, assignments, case_row, make_away, new_case, set_now
from tests.integration.helpers import vi

URGENT = "Severe abdominal pain"


@pytest.fixture
def b(staff_id):
    return staff_id("Trần Thị B")


@pytest.fixture
def yen(staff_id):
    return staff_id("Hoàng Thị Yến")


@pytest.fixture
def overdue(db, user_id, b, yen):
    """An urgent case B accepted and did not handle: 15 minutes later it is the head nurse's (BR-024 (b))."""
    case = new_case(db, user_id("tci-000126"), NOW - timedelta(minutes=16), URGENT)
    actions.assign(db, case, yen, NOW - timedelta(minutes=16), b) if case_row(db, case)["claimed_by"] != b else None
    actions.acknowledge(db, case, b, NOW - timedelta(minutes=15))
    return case


def card(page, case):
    part = page[page.index(f'data-need="{case}"'):]
    return part[:part.index("</article>")]


def test_an_overdue_case_stands_in_give_cases_with_who_let_it_run_late(client, db, yen, overdue):
    page = client.get(f"/staff/{yen}/assign").text
    assert case_row(db, overdue)["claimed_by"] == yen and assignments(db, overdue)[-1]["reason"] == "Late"
    c = card(page, overdue)
    assert 'data-why="back"' in c and "Trần Thị B" in c and vi("reminded {n} times", n=2) in c
    assert f"/cases/{overdue}/acknowledge" in c and vi("Accepted") in c and f"/assign?case={overdue}" in c
    assert 'data-group="nurse"' in page and "data-ack-popup" not in page          # the page itself lists it, with the same buttons


def test_the_pop_up_closes_only_by_accepting_or_giving(client, yen, overdue):
    page = client.get(f"/staff/{yen}/dashboard").text
    pop = page[page.index("data-ack-popup"):page.index("</dialog>")]
    assert vi("An urgent case is overdue") in pop and vi("Accepted") in pop and vi("Give to someone else") in pop
    assert pop.count("<button") == 1 and vi("Later") not in pop                   # FR-039: nothing only closes it


def test_accepted_is_the_acknowledge_of_br_024(client, db, yen, overdue):
    client.get(f"/staff/{yen}/assign")
    client.post(f"/staff/{yen}/cases/{overdue}/acknowledge")
    assert assignments(db, overdue)[-1]["acknowledged_at"] and case_row(db, overdue)["claimed_by"] == yen
    assert f'data-need="{overdue}"' not in client.get(f"/staff/{yen}/assign").text


def test_the_box_gives_the_case_and_the_page_waits_for_the_nurse(client, db, yen, b, overdue):
    page = client.get(f"/staff/{yen}/assign?case={overdue}").text
    box = page[page.index("data-pick"):]
    assert f'action="/staff/{yen}/cases/{overdue}/assign"' in box and 'data-undo-delay="5"' in box
    assert vi("just let this case run late") in box and re.search(rf'value="{yen}"[^>]*disabled', box)
    r = client.post(f"/staff/{yen}/cases/{overdue}/assign", data={"nurse_id": b, "back": "assign"})
    page = client.get(r.headers["location"]).text
    assert f'data-waiting-case="{overdue}"' in page and 'data-done="assign"' in page
    assert assignments(db, overdue)[-1]["reason"] == "Head nurse"


def test_reading_the_screens_writes_nothing(client, db, yen, overdue):
    client.get(f"/staff/{yen}/assign")                                            # the moves due are written by the first read
    before = [tuple(r) for r in db.execute("SELECT * FROM CASE_ASSIGNMENT ORDER BY rowid")]
    for path in ("assign", f"assign?case={overdue}", "dashboard", "cases", "notifications", "roster", "metrics"):
        assert client.get(f"/staff/{yen}/{path}").status_code == 200
    assert before == [tuple(r) for r in db.execute("SELECT * FROM CASE_ASSIGNMENT ORDER BY rowid")]


def test_the_box_is_not_for_a_case_a_doctor_has_or_a_closed_one(client, db, yen):
    for status in ("Escalated to doctor", "Resolved"):
        case = db.execute("SELECT case_id FROM CARE_CASE WHERE status = ?", (status,)).fetchone()[0]
        assert "data-pick" not in client.get(f"/staff/{yen}/assign?case={case}").text


def test_the_overview_numbers_open_the_cases_behind_them(client, db, yen, overdue):
    page = client.get(f"/staff/{yen}/dashboard").text
    def shown(key):
        return int(re.search(rf'data-kpi="{key}"><b>(\d+)<', page).group(1))
    for key, query in (("overdue", "status=Overdue"), ("soon", "status=Due%20soon"), ("doctor", "status=Escalated%20to%20doctor"),
                       ("done", "status=Resolved&done=today")):
        assert client.get(f"/staff/{yen}/cases?{query}").text.count("data-row-case=") == shown(key), key
    held = db.execute("SELECT COUNT(*) FROM CARE_CASE WHERE claimed_by = ? AND status IN ('Not viewed', 'Viewed')", (yen,)).fetchone()[0]
    row = page[page.index(f'data-person="{yen}"'):]
    assert vi("{n} cases", n=held) in row[:row.index("</tr>")]


def test_the_tabs_count_and_the_filters_narrow(client, yen, b, overdue):
    page = client.get(f"/staff/{yen}/cases").text
    for key, n in re.findall(r'data-tab="([^"]+)"[^>]*>[^<]*<span class="n">(\d+)<', page):
        assert client.get(f"/staff/{yen}/cases", params={"status": key}).text.count("data-row-case=") == int(n), key
    hers = client.get(f"/staff/{yen}/cases", params={"holder": b}).text
    assert f'data-row-case="{overdue}"' not in hers and set(re.findall(r'data-owner="([^"]*)"', hers)) <= {b}
    urgent = client.get(f"/staff/{yen}/cases", params={"level": "Urgent"}).text
    assert 'data-level="Routine"' not in urgent and f'data-row-case="{overdue}"' in urgent


def test_the_list_shows_twenty_rows_then_more(client, db, yen, user_id):
    for i in range(22):
        new_case(db, user_id("tci-000126"), NOW - timedelta(minutes=i % 5))
    page = client.get(f"/staff/{yen}/cases").text
    assert page.count("data-row-case=") == head_view.PAGE_ROWS and vi("Show more") in page
    more = re.search(rf'href="(/staff/{yen}/cases\?[^"]*show=40)"', page).group(1).replace("&amp;", "&")
    assert client.get(more).text.count("data-row-case=") > head_view.PAGE_ROWS


def test_notifications_say_what_needs_her_and_the_number_agrees(client, db, yen, overdue):
    page = client.get(f"/staff/{yen}/notifications").text
    n = int(re.search(r'data-notice-count="(\d+)"', page).group(1))
    todo = client.get(f"/staff/{yen}/notifications?show=todo").text
    assert n == todo.count('is-new" data-event=') >= 1 and f"/assign#case-{overdue}" in todo
    assert 'data-event="closed"' in page and 'data-event="closed"' not in todo


def test_a_nurse_who_has_not_started_is_named_on_the_roster(client, db, yen, b):
    db.execute("DELETE FROM STAFF_PRESENCE WHERE staff_id = ?", (b,))
    db.commit()
    page = client.get(f"/staff/{yen}/roster").text
    assert f'class="rt-absent" role="status" data-absent="{b}"' in page
    assert "rt-absent" not in client.get(f"/staff/{yen}/roster?week=1").text


def test_a_doctor_who_did_not_answer_stands_in_his_own_group(client, db, yen, b, user_id):
    case = new_case(db, user_id("tci-000126"), NOW - timedelta(minutes=40))
    actions.escalate(db, case, case_row(db, case)["claimed_by"], NOW - timedelta(minutes=35))
    page = client.get(f"/staff/{yen}/assign").text
    c = card(page, case)
    assert 'data-group="doctor"' in page and 'data-why="doctor_late"' in c and f"/cases/{case}/give-doctor" in c and vi("Give to another doctor") in c


def test_opening_the_new_pages_is_recorded(client, db, yen):
    """D-174: who looked at the cases stays recorded on the new templates."""
    assert {"head_overview.html", "head_cases.html", "head_notices.html", "staff_assign.html"} <= audit.PAGES


@pytest.mark.parametrize("days", (7, 30, 0))
def test_the_measures_draw_the_cases_of_the_period(client, db, yen, days):
    m = head_view.measures(db, clock.now(), days)
    total = m["care"]["cases"]                                                     # D-199: every drawing shows the same cases
    assert total == sum(x["n"] for x in m["levels"]) == sum(x["n"] for x in m["columns"]["cols"]) == sum(x["n"] for x in m["where"])
    assert total == sum(c["n"] for r in m["heat"]["rows"] for c in r["cells"])
    assert m["columns"]["unit"] == ("day" if days == 7 else "week" if days == 30 else m["columns"]["unit"])
    page = client.get(f"/staff/{yen}/metrics?days={days}").text
    assert len(re.findall(r"data-hm[ >]", page)) == 7 and "nan" not in page
    for (name,) in db.execute("SELECT full_name FROM USER_ACCOUNT"):               # D-113: no mother is named
        assert name not in page


def test_the_other_roles_keep_their_pages(client, staff_id, b):
    for who in (b, staff_id("Nguyễn Văn A")):
        page = client.get(f"/staff/{who}/dashboard").text
        assert "data-people" not in page and "has-side head" not in page
        assert client.get(f"/staff/{who}/assign").status_code == 403


def test_away_nurse_cannot_be_chosen(client, db, yen, b, overdue):
    make_away(db, b, since="2026-09-27 09:58")
    set_now(NOW)
    page = client.get(f"/staff/{yen}/assign?case={overdue}").text
    assert f'data-cannot="{b}"' in page and f'value="{b}"' not in page[page.index("data-pick"):]
