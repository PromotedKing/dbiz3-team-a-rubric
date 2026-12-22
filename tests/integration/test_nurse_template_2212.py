"""D-182 (proposed): the nurse's screens after the team's template of 22/12/2026 — "My work", the Case list, Notifications as
sentences, the Roster grid, "Accept 2 cases" and the words of the reminders (spec-CLI v1.21.0 §7.7). They only show what the
rules already decide: every limit comes from RESPONSE_RULE (BR-017), every move from CASE_ASSIGNMENT (BR-023 – BR-028)."""
import re
from datetime import timedelta

import pytest

from mb360 import ui
from mb360.cli import actions, assign, nurse_view, roster
from tests.cli_helpers import NOW, assignments, case_row, new_case, reply
from tests.integration.helpers import vi

ALARM = "Severe abdominal pain"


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
def lan(user_id):
    return user_id("tci-000123")


@pytest.fixture
def mai(user_id):
    return user_id("tci-000126")


def give(db, case, nurse, at, by=None):
    """The case is this nurse's, given at `at`."""
    assign.record(db, case, nurse, at, assign.HEAD_NURSE if by else assign.NEW_CASE, by=by)
    db.commit()
    return case


def main_of(page):
    return page.split("<main>", 1)[1]


def urgent_of(db, nurse):
    return [r[0] for r in db.execute("SELECT case_id FROM CARE_CASE WHERE claimed_by = ? AND status = 'Not viewed'", (nurse,))]


# ---------------------------------------------------------------- who has which screen

def test_only_a_nurse_who_is_not_the_head_nurse_has_the_new_screens(client, b, yen, hai):
    mine = client.get(f"/staff/{b}/dashboard").text
    assert f"<h1>{vi('My work')}</h1>" in mine and "data-work-now" in mine and vi("My work") in mine.split("</nav>", 1)[0]
    assert vi("Yours to close") in client.get(f"/staff/{hai}/dashboard").text                # D-184: the doctor has his own
    for who in (yen,):
        page = client.get(f"/staff/{who}/dashboard").text
        assert "data-work-now" not in page and "body class=\"staff has-side nurse" not in page
    assert vi("What is new on your cases, newest first.") in client.get(f"/staff/{b}/notifications").text   # D-183: the head nurse has hers
    assert vi("Cases passed or given to you, newest first.") in client.get(f"/staff/{hai}/notifications").text


def test_the_word_alert_and_unknown_labels_stay_off_the_pages(client, b):
    ui.MISSING.clear()
    for language in ("vi", "en"):
        client.cookies.set(ui.LANGUAGE_COOKIE, language)
        for path in ("dashboard", "cases?status=All", "notifications?show=all", "roster"):
            page = main_of(client.get(f"/staff/{b}/{path}").text)
            assert "Cảnh báo" not in page and "Alert" not in page, (language, path)
    assert not ui.MISSING


def test_the_foot_of_the_menu_keeps_the_roster_and_the_shift_buttons(client, b):
    page = client.get(f"/staff/{b}/dashboard").text
    card = page[page.index('<details class="who-menu">'):page.index("</aside>")]
    assert f'href="/staff/{b}/roster"' in card and "data-presence-toggle" in card and "data-end-shift" in card
    assert vi("Sign out") in card and 'href="/staff"' in card
    client.post(f"/staff/{b}/presence", data={"action": "away", "back": f"/staff/{b}/dashboard"})
    page = client.get(f"/staff/{b}/dashboard").text
    assert vi("I'm back") in page.split('<header class="staff-top"', 1)[-1].split("<main>")[0]     # in sight while she is Away


# ---------------------------------------------------------------- My work

def test_my_work_sorts_her_cases_into_what_waits_for_whom(client, db, b, hai, mai):
    now = urgent_of(db, b)                                                             # seed C9, C10: Urgent, both of Lan
    todo = give(db, new_case(db, mai, NOW - timedelta(minutes=12)), b, NOW - timedelta(minutes=12))
    actions.acknowledge(db, todo, b, NOW - timedelta(minutes=8))
    sent = give(db, new_case(db, mai, NOW - timedelta(minutes=20)), b, NOW - timedelta(minutes=20))
    actions.acknowledge(db, sent, b, NOW - timedelta(minutes=18))
    actions.escalate(db, sent, b, NOW - timedelta(minutes=10))
    closed = give(db, new_case(db, mai, NOW - timedelta(minutes=25)), b, NOW - timedelta(minutes=25))
    actions.acknowledge(db, closed, b, NOW - timedelta(minutes=24))
    reply(db, closed, b, NOW - timedelta(minutes=22))
    actions.close_case(db, closed, b, NOW - timedelta(minutes=21))
    w = nurse_view.work(db, b, NOW)
    assert {r["case_id"] for r in w["now"]} == set(now) and len(now) == 2
    assert [r["case_id"] for r in w["todo"]] == [todo] and [r["case_id"] for r in w["done"]] == [closed]
    assert sent in [r["case_id"] for r in w["doctor"]]
    page = client.get(f"/staff/{b}/dashboard").text
    assert f'data-work-now="{len(now)}"' in page and 'data-work-todo="1"' in page and 'data-work-done="1"' in page
    act = db.execute("SELECT act_within_min FROM RESPONSE_RULE WHERE level = 'Routine'").fetchone()[0]
    assert vi("{t} left to handle", t=vi("{m} min", m=act - 12)) in page
    assert vi("closed by you at {time}", time="09:39") in page
    assert vi("Waiting for Dr. {name}", name="Nguyễn Văn A") in page or vi("Waiting for Dr. {name}", name="Vũ Minh Hải") in page


def test_an_accepted_urgent_case_stays_on_top_of_what_she_handles(db, b, mai):
    routine = give(db, new_case(db, mai, NOW - timedelta(minutes=1)), b, NOW - timedelta(minutes=1))
    first = urgent_of(db, b)[0]
    actions.acknowledge(db, first, b, NOW)
    w = nurse_view.work(db, b, NOW)
    assert first not in [r["case_id"] for r in w["now"]] and w["urgent_taken"] == 1
    assert [r["case_id"] for r in w["todo"]][0] == first and routine in [r["case_id"] for r in w["todo"]]


def test_the_limits_follow_response_rule(client, db, b, mai):
    give(db, new_case(db, mai, NOW - timedelta(minutes=2)), b, NOW - timedelta(minutes=2))
    db.execute("UPDATE RESPONSE_RULE SET take_within_min = 9 WHERE level = 'Routine'")
    db.execute("UPDATE RESPONSE_RULE SET take_within_min = 7 WHERE level = 'Urgent'")
    db.commit()
    page = client.get(f"/staff/{b}/dashboard").text
    assert vi("{t} left to accept", t=vi("{m} min", m=7)) in main_of(page)               # Routine: 9 − 2
    assert vi("Accept within {n} min. Past it, the case goes to another nurse.", n=7) in page


# ---------------------------------------------------------------- "Accept 2 cases" (FR-039)

def test_two_urgent_cases_of_one_mother_are_accepted_in_one_tap(client, db, b, lan):
    both = urgent_of(db, b)
    assert {case_row(db, c)["user_id"] for c in both} == {lan} and len(both) == 2
    page = client.get(f"/staff/{b}/cases").text
    assert vi("Accept {n} cases", n=2) in page and vi("{n} cases of one mother", n=2) in page
    r = client.post(f"/staff/{b}/acknowledge", data={"case_id": both}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == f"/staff/{b}/cases/{both[0]}?done=acknowledge"
    for c in both:
        assert case_row(db, c)["status"] == "Viewed" and assignments(db, c)[-1]["acknowledged_at"] == "2026-09-27 10:00"
        assert db.execute("SELECT COUNT(*) FROM CASE_STATUS_HISTORY WHERE case_id = ? AND status = 'Viewed'", (c,)).fetchone()[0] == 1


def test_a_case_that_went_to_someone_else_is_left_out(client, db, b, yen, staff_id):
    first, second = urgent_of(db, b)
    assign.record(db, first, yen, NOW, assign.HEAD_NURSE, by=yen)
    db.commit()
    r = client.post(f"/staff/{b}/acknowledge", data={"case_id": [first, second]}, follow_redirects=False)
    assert r.headers["location"].endswith(f"{second}?done=acknowledge")
    assert assignments(db, first)[-1]["acknowledged_at"] is None and case_row(db, first)["claimed_by"] == yen
    r = client.post(f"/staff/{b}/acknowledge", data={"case_id": [first]}, follow_redirects=False)
    assert r.headers["location"].endswith(f"{first}?updated=1")


def test_a_nurse_off_shift_or_a_doctor_accepts_nothing(client, db, b, hai, staff_id):
    case = urgent_of(db, b)[0]
    for who in (staff_id("Lê Thị Hạnh"), hai):
        client.post(f"/staff/{who}/acknowledge", data={"case_id": [case]}, follow_redirects=False)
        assert assignments(db, case)[-1]["acknowledged_at"] is None and case_row(db, case)["claimed_by"] == b


# ---------------------------------------------------------------- the Case list

def shown(page):
    return set(re.findall(r'data-row-case="([0-9a-f-]{36})"', main_of(page)))


def tab(page, key):
    return int(re.search(rf'data-tab="{key}"[^>]*>[^<]*<span class="n">(\d+)<', page).group(1))


def test_the_tabs_count_and_the_filters_narrow(client, db, b, mai):
    routine = give(db, new_case(db, mai, NOW - timedelta(minutes=2)), b, NOW - timedelta(minutes=2))
    everything = {r[0]: r[1] for r in db.execute("SELECT case_id, status FROM CARE_CASE WHERE claimed_by = ?", (b,))}
    page = client.get(f"/staff/{b}/cases", params={"status": "All"}).text
    assert shown(page) == set(everything) and tab(page, "All") == len(everything)
    assert tab(page, "Resolved") == sum(s == "Resolved" for s in everything.values())
    assert shown(client.get(f"/staff/{b}/cases", params={"level": "Routine"}).text) == {routine}
    page = client.get(f"/staff/{b}/cases", params={"status": "All", "source": "Chatbot"}).text
    assert shown(page) == {r[0] for r in db.execute("SELECT case_id FROM CARE_CASE WHERE claimed_by = ? AND case_source = 'Chatbot'", (b,))}
    today = client.get(f"/staff/{b}/cases", params={"status": "All", "days": "1"}).text
    assert shown(today) == {r["case_id"] for r in nurse_view.hers(db, b, NOW) if r["submitted_at"][:10] == "2026-09-27"}
    assert 'value="1" selected' in today and "days=1" in re.search(r'data-tab="All"', today).string            # kept by the tabs
    for bad in ({"level": "x"}, {"days": "-3"}, {"days": "²"}, {"source": "x"}, {"sort": "x"}, {"status": "x"}):
        assert client.get(f"/staff/{b}/cases", params=bad).status_code == 200, bad


def test_the_case_list_has_no_red_frame_but_keeps_the_count_for_the_title(client, b):
    page = client.get(f"/staff/{b}/cases").text
    assert "nurse-frame" not in page and re.search(r'class="urgent-banner" hidden data-interrupt="[1-9]', page)
    assert "nurse-frame" in client.get(f"/staff/{b}/dashboard").text


def test_done_today_opens_the_cases_closed_today(client, db, b, mai):
    closed = give(db, new_case(db, mai, NOW - timedelta(minutes=25)), b, NOW - timedelta(minutes=25))
    actions.acknowledge(db, closed, b, NOW - timedelta(minutes=24))
    reply(db, closed, b, NOW - timedelta(minutes=22))
    actions.close_case(db, closed, b, NOW - timedelta(minutes=21))
    page = client.get(f"/staff/{b}/cases", params={"done": "today"}).text
    assert shown(page) == {closed} and vi("closed {time}", time="09:39") in page and 'data-flag="today"' in page


# ---------------------------------------------------------------- Notifications

def kinds(db, nurse, case, at=NOW, open_only=False):
    return [e["kind"] for e in nurse_view.events(db, nurse, at, open_only) if e["case_id"] == case]


def test_a_notification_says_who_gave_which_case(client, db, b, yen, mai):
    case = give(db, new_case(db, mai, NOW - timedelta(minutes=2)), b, NOW - timedelta(minutes=1), by=yen)
    page = client.get(f"/staff/{b}/notifications").text
    row = page[page.index(f'data-given="{case}"'):]
    row = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", row[:row.index("</p>")])).split("> ", 1)[-1]
    assert "Điều dưỡng trưởng Hoàng Thị Yến giao cho bạn ca của Phạm Ngọc Mai:" in row
    assert vi("Today") in page and f'data-given="{case}" data-new="1"' in page


def test_answered_closed_and_out_of_time_are_told_once(client, db, b, yen, hai, mai):
    case = give(db, new_case(db, mai, NOW - timedelta(minutes=20)), b, NOW - timedelta(minutes=20))
    actions.acknowledge(db, case, b, NOW - timedelta(minutes=19))
    actions.escalate(db, case, b, NOW - timedelta(minutes=18))
    db.execute("UPDATE CARE_CASE SET assigned_doctor_id = ? WHERE case_id = ?", (hai, case))
    reply(db, case, hai, NOW - timedelta(minutes=10))
    assert kinds(db, b, case) == ["answered", "given"]
    actions.close_case(db, case, hai, NOW - timedelta(minutes=5))
    assert kinds(db, b, case) == ["closed", "answered", "given"]
    assert kinds(db, b, case, open_only=True) == []                                    # "Only open cases"
    assert vi("See the answer") in client.get(f"/staff/{b}/notifications?show=all").text
    late = give(db, new_case(db, mai, NOW - timedelta(minutes=8)), b, NOW - timedelta(minutes=8))
    assign.record(db, late, yen, NOW - timedelta(minutes=1), assign.LATE)
    db.commit()
    assert kinds(db, b, late) == ["overdue", "given"]
    assert "đã <b>quá hạn phản hồi</b> và được báo lên điều dưỡng trưởng" in client.get(f"/staff/{b}/notifications").text


def test_the_days_are_grouped(db, b):
    found = [{"at": t} for t in ("2026-09-27 09:00", "2026-09-26 23:59", "2026-09-20 08:00")]
    assert [(k, len(v)) for k, v in nurse_view.by_day(found, NOW)] == [("Today", 1), ("Yesterday", 1), ("Earlier", 1)]


def test_a_name_with_markup_is_escaped(client, db, b, lan):
    db.execute("UPDATE USER_ACCOUNT SET full_name = ? WHERE user_id = ?", ("<i>Lan</i> {who}", lan))
    db.commit()
    for path in ("dashboard", "cases", "notifications"):
        page = client.get(f"/staff/{b}/{path}")
        assert page.status_code == 200 and "<i>Lan</i>" not in page.text and "&lt;i&gt;Lan" in page.text


# ---------------------------------------------------------------- the roster

def test_the_roster_shows_her_shift_and_other_weeks(client, db, b, hai, staff_id):
    page = client.get(f"/staff/{b}/roster").text
    assert 'data-my-shift="1"' in page and vi("You are on the day shift") in page and vi("Your next shift") in page
    assert vi("Mon") + " 28/09, 07:00" in page and vi("Head nurse") in page
    after = client.get(f"/staff/{b}/roster?week=1").text
    assert vi("Week {from} – {to}", **{"from": "28/09/2026", "to": "04/10/2026"}) in after and "data-week-now" in after
    assert 'aria-current="date"' not in after and set(cell_kinds(after)) == {"next"}          # who is Away is about today
    assert client.get(f"/staff/{b}/roster?week=99999").status_code == 200
    assert "data-my-shift" not in client.get(f"/staff/{hai}/roster").text                # doctors have no shift rows (BR-019)


def cell_kinds(page):
    return re.findall(r'data-shift-cell="[^"]*" data-kind="(\w+)"', page)


def test_the_roster_filters_by_shift_and_keeps_the_week(client, b):
    both, night, day = (client.get(f"/staff/{b}/roster?week=2&shift={x}").text for x in ("", "night", "day"))
    rows = lambda page: re.findall(r'data-shift-row="([^"]+)"', page)
    assert set(rows(both)) == {"07:00-19:00", "19:00-07:00"}
    assert rows(night) == ["19:00-07:00"] and rows(day) == ["07:00-19:00"]
    assert f'href="/staff/{b}/roster?week=3&amp;shift=night"' in night and f'href="/staff/{b}/roster?shift=night"' in night
    assert rows(client.get(f"/staff/{b}/roster?shift=<b>").text) == rows(client.get(f"/staff/{b}/roster").text)


def test_a_shift_of_the_roster_says_who_when_and_the_week(client, db, b, staff_id):
    hanh = staff_id("Lê Thị Hạnh")
    db.execute("UPDATE STAFF_SHIFT SET weekdays = '1357' WHERE staff_id = ?", (hanh,))
    db.commit()
    page = client.get(f"/staff/{b}/roster").text
    cell = re.search(rf'<button[^>]*data-shift-cell="{hanh} 2026-09-25 19:00".*?</button>', page, re.S).group(0)
    assert f'data-day="{vi("Fri")} 25/09/2026"' in cell and f'data-shift="{vi("Night")}, 19:00 – 07:00"' in cell
    assert f'data-week="{vi("Mon")}, {vi("Wed")}, {vi("Fri")}, {vi("Sun")}"' in cell and "data-status" not in cell
    assert f'data-shift-cell="{hanh} 2026-09-24 19:00"' not in page and vi("{n} shifts this week", n=4) in page
    mine = re.search(rf'<button[^>]*data-shift-cell="{b} 2026-09-27 07:00".*?</button>', page, re.S).group(0)
    assert vi("Started on time") in mine and vi("{n}/{max} points", n=6, max=16) in mine
    assert "data-shift-pop" in page and 'content="60"' in page                           # the page refreshes itself


def test_the_red_frame_is_one_line_on_the_roster(client, db, b, mai, user_id):
    for case in urgent_of(db, b):                                                        # the seed's two
        actions.acknowledge(db, case, b, NOW)
    for user in (mai, mai, user_id("tci-000123")):
        give(db, new_case(db, user, NOW, symptom=ALARM), b, NOW)
    page = client.get(f"/staff/{b}/roster").text
    line = page.split('nf-slim')[1].split("</form>")[0]
    assert vi("{n} urgent cases left for you to accept", n=3) in line and vi("and {n} more mothers", n=1) in line
    assert line.count('name="case_id"') == 2 and vi("Accept {n} cases", n=2) in line
    assert "nf-slim" not in client.get(f"/staff/{b}/notifications").text


def test_a_night_shift_runs_into_the_morning(db, staff_id):
    hanh = staff_id("Lê Thị Hạnh")
    at = NOW.replace(hour=2)
    found = roster.mine(db, hanh, at)
    assert found["night"] and found["left"] == 5 * 60 and found["next"] == NOW.replace(hour=19)
    found = roster.mine(db, hanh, NOW)                                                    # 10:00: not on shift
    assert found["current"] is None and found["next"] == NOW.replace(hour=19)


# ---------------------------------------------------------------- the reminders (FR-047, BR-029)

def test_a_reminder_carries_the_words_of_its_box(client, db, b, mai):
    case = give(db, new_case(db, mai, NOW - timedelta(minutes=12)), b, NOW - timedelta(minutes=12))
    actions.acknowledge(db, case, b, NOW - timedelta(minutes=11))
    page = client.get(f"/staff/{b}/dashboard").text
    item = page[page.index(f'data-remind-case="{case}"'):]
    item = item[:item.index("</span>")]
    act = db.execute("SELECT act_within_min FROM RESPONSE_RULE WHERE level = 'Routine'").fetchone()[0]
    assert f'data-until="{act}"' in item and 'data-start="2026-09-27T09:48:00"' in item and 'data-interrupts="0"' in item
    assert f'data-user="{mai}"' in item and vi("Given to you") in item and "{time}" in item and "{t}" in item


# ---------------------------------------------------------------- the ward's free cases (BR-016, D-179)

def test_a_case_nobody_holds_stays_marked_as_the_wards(client, db, b, lan, monkeypatch):
    for c in urgent_of(db, b):
        actions.acknowledge(db, c, b, NOW)
    case = new_case(db, lan, NOW, ALARM)
    db.execute("DELETE FROM CASE_ASSIGNMENT WHERE case_id = ?", (case,))
    db.execute("UPDATE CARE_CASE SET claimed_by = NULL, claimed_at = NULL WHERE case_id = ?", (case,))
    db.commit()
    monkeypatch.setattr(assign, "settle_all", lambda *a: 0)       # nobody present would keep it free; here the page only shows it
    monkeypatch.setattr(assign, "settle", lambda *a: 0)
    page = client.get(f"/staff/{b}/cases").text
    banner = page[page.index("nurse-frame"):page.index("<main>")]
    assert "data-ward" in banner and vi("Whole ward") in banner and f"/cases/{case}" in banner and "nf-bar" not in banner
