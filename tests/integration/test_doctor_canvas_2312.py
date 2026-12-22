"""The doctor's screens after the team's canvas "Ref UI Bác sĩ" — D-184 (proposed), spec-CLI v1.22.0 §7.8.

NOW = Sunday 27/09/2026 10:00. Lan's responsible doctor is Nguyễn Văn A; Vũ Minh Hải is the doctor on duty. Every number of
minutes is read from RESPONSE_RULE, as the pages do."""
import re
from datetime import timedelta

import pytest

from mb360.cli import actions, assign, doctor_view
from tests.cli_helpers import NOW, assignments, case_row, new_case, set_now
from tests.integration.helpers import vi

ALARM = "Severe abdominal pain"
PASSED = NOW.replace(hour=9, minute=50)


@pytest.fixture(autouse=True)
def fake_llm(monkeypatch):
    monkeypatch.setenv("MB360_LLM", "fake")      # never call the network from tests


@pytest.fixture
def van_a(staff_id):
    return staff_id("Nguyễn Văn A")


@pytest.fixture
def hai(staff_id):
    return staff_id("Vũ Minh Hải")


@pytest.fixture
def lan(user_id):
    return user_id("tci-000123")


def rule(db, level):
    return dict(db.execute("SELECT * FROM RESPONSE_RULE WHERE level = ?", (level,)).fetchone())


def passed(db, user, symptom="Palpitations", at=PASSED):
    """A case its nurse passed to the mother's responsible doctor at `at`."""
    case = new_case(db, user, at - timedelta(minutes=2), symptom)
    actions.escalate(db, case, case_row(db, case)["claimed_by"], at)
    return case


def given(db, user, doctor, at=NOW.replace(hour=9, minute=59), symptom=ALARM):
    """A case the system gave by name to the doctor on duty, not accepted yet (BR-020)."""
    case = new_case(db, user, at, symptom)
    assign.record(db, case, doctor, at, assign.DOCTOR_ON_DUTY)
    db.commit()
    return case


def row(page, case):
    return re.search(rf'<(?:tr|div|li)[^>]*data-(?:row-case|urgent-row|case)="{case}".*?(?=<[a-z]+[^>]*data-(?:row-case|urgent-row|case)="|</section>|</table>|</ul>)', page, re.S)


def main(page):
    return page[page.index("<main>"):page.index("</main>")]


def test_a_doctor_lands_on_my_work_and_the_menu_has_three_pages(client, van_a, lan, db):
    r = client.post("/staff/sign-in", data={"staff_id": van_a})
    assert r.headers["location"] == f"/staff/{van_a}/dashboard"
    page = client.get(r.headers["location"]).text
    nav = page[page.index('<nav class="staff-nav"'):page.index("</nav>")]
    assert re.findall(rf'href="/staff/{van_a}/(\w+)"', nav) == ["dashboard", "cases", "notifications"]
    assert f"<h1>{vi('My work')}</h1>" in page and 'class="staff has-side doctor"' in page
    assert f'href="/staff/{van_a}/mothers"' in main(page)           # FR-048 stays one tap away


def test_my_work_groups_the_cases_and_shows_who_passed_them_on(client, db, lan, van_a):
    urgent, routine = passed(db, lan, ALARM), passed(db, lan)
    set_now(NOW)
    page = client.get(f"/staff/{van_a}/dashboard").text
    frame = page[page.index('class="urgent-banner'):page.index("<main>")]
    assert urgent in frame and routine not in frame
    assert vi("Answer within {n} min. Past it, the case goes to the head nurse.", n=rule(db, "Urgent")["act_within_min"]) in frame
    assert vi("Reply to the mother") in frame and f"/cases/{urgent}#guidance" in frame
    assert f'data-work-now="{len(re.findall("data-urgent-row", frame))}"' in page
    todo = main(page)[main(page).index('data-work-list="todo"'):]
    assert routine in todo and urgent not in todo
    left = rule(db, "Routine")["act_within_min"] - 10
    assert f'data-left="{left}"' in todo


def test_the_answered_case_waits_to_be_closed_and_says_whether_the_mother_saw_it(client, db, lan, van_a):
    case = passed(db, lan)
    set_now(NOW)
    page = client.get(f"/staff/{van_a}/cases/{case}").text
    assert "data-no-reply" in page and "data-close-off" in page and "/close" not in main(page)
    assert "data-template-chips" not in page and 'name="template_id"' not in page          # he writes it himself
    r = client.post(f"/staff/{van_a}/cases/{case}/guidance", data={"custom_text": "Chị đến khám trong hôm nay."})
    page = client.get(r.headers["location"]).text
    assert "data-unseen" in page and 'data-seen="unseen"' in page and f'action="/staff/{van_a}/cases/{case}/close"' in page
    assert 'name="mb360-live"' in page                               # the page updates by itself when she opens it
    work = client.get(f"/staff/{van_a}/dashboard").text
    assert case in work[work.index('data-work-list="close"'):] and vi("View case") in row(work, case).group(0)
    notice = db.execute("SELECT notification_id FROM NOTIFICATION WHERE case_id = ? AND title LIKE 'Doctor % responded%'", (case,)).fetchone()[0]
    client.get(f"/m/{lan}/notices/{notice}")
    page = client.get(f"/staff/{van_a}/cases/{case}").text
    assert "data-unseen" not in page and 'data-seen="seen"' in page
    assert vi("Open and close") in row(client.get(f"/staff/{van_a}/dashboard").text, case).group(0)
    client.post(f"/staff/{van_a}/cases/{case}/close")
    assert case_row(db, case)["status"] == "Resolved"
    assert 'data-work-done="1"' in client.get(f"/staff/{van_a}/dashboard").text


def test_nobody_can_tell_whether_she_saw_it_when_her_notices_are_off(db, lan, van_a):
    case = passed(db, lan)
    actions.send_guidance(db, case, van_a, NOW, custom_text="Chị nghỉ ngơi.")
    db.execute("DELETE FROM NOTIFICATION WHERE case_id = ?", (case,))
    answer = db.execute("SELECT * FROM STAFF_RESPONSE WHERE case_id = ?", (case,)).fetchone()
    assert doctor_view.seen(db, case, answer) == (doctor_view.UNKNOWN, None)


def test_a_nurse_response_is_not_the_doctors_answer(client, db, lan, van_a):
    case = new_case(db, lan, NOW.replace(hour=9, minute=48))
    nurse = case_row(db, case)["claimed_by"]
    actions.send_guidance(db, case, nurse, PASSED, custom_text="Chị nằm nghỉ, bác sĩ sẽ liên hệ.")
    actions.escalate(db, case, nurse, PASSED)
    set_now(NOW)
    assert "close" not in actions.allowed(db, case, van_a)
    with pytest.raises(actions.ActionError) as e:
        actions.close_case(db, case, van_a, NOW)
    assert e.value.status == 409 and case_row(db, case)["status"] == "Escalated to doctor"
    page = client.get(f"/staff/{van_a}/cases/{case}").text
    note = page[page.index("data-nurse-note"):]
    assert "Chị nằm nghỉ, bác sĩ sẽ liên hệ." in note[:1500]


def test_only_an_urgent_case_given_by_name_can_be_passed_on(client, db, lan, hai):
    urgent, routine = given(db, lan, hai), given(db, lan, hai, symptom="Palpitations")
    set_now(NOW)
    assert {"take_over", "pass_on"} <= actions.allowed(db, urgent, hai)
    assert "take_over" in actions.allowed(db, routine, hai) and "pass_on" not in actions.allowed(db, routine, hai)
    page = client.get(f"/staff/{hai}/cases").text
    assert "data-pass-on" in row(page, urgent).group(0) and "data-pass-on" not in row(page, routine).group(0)
    before = len(assignments(db, routine))
    assert client.post(f"/staff/{hai}/cases/{routine}/pass-on").status_code == 403
    assert len(assignments(db, routine)) == before
    assert client.post(f"/staff/{hai}/cases/{urgent}/pass-on").status_code == 303


def test_accepting_moves_the_case_to_waiting_for_a_reply(client, db, lan, hai):
    case = given(db, lan, hai)
    set_now(NOW)
    page = client.get(f"/staff/{hai}/cases/{case}").text
    assert "data-take-over" in page and "data-guidance-form" not in page
    client.post(f"/staff/{hai}/cases/{case}/take-over")
    page = client.get(f"/staff/{hai}/cases").text
    assert 'data-kind="reply"' in row(page, case).group(0)
    assert "data-guidance-form" in client.get(f"/staff/{hai}/cases/{case}").text


def test_the_case_list_tabs_filters_and_limits(client, db, lan, van_a):
    urgent, routine = passed(db, lan, ALARM), passed(db, lan)
    set_now(NOW)
    page = client.get(f"/staff/{van_a}/cases").text
    order = re.findall(r'data-row-case="([^"]+)"', page)
    assert order.index(urgent) < order.index(routine)                # the urgent ones first, then the least time left
    line = vi("Urgent {u} min · High {h} min · Routine {r} min. Past it, the case goes to the head nurse.",
              u=rule(db, "Urgent")["act_within_min"], h=rule(db, "High")["act_within_min"], r=rule(db, "Routine")["act_within_min"])
    assert line in page
    assert re.findall(r'data-tab="([^"]+)"', page) == ["To handle", "Waiting to be closed", "Resolved", "All"]
    only = client.get(f"/staff/{van_a}/cases?level=Urgent").text
    assert urgent in only and routine not in main(only)
    assert client.get(f"/staff/{van_a}/cases?status=nonsense&days=x&show=-3&sort=x&level=x&source=x").status_code == 200


def test_the_time_box_and_the_reminder_on_the_case_page(client, db, lan, van_a):
    case, r = passed(db, lan, ALARM), rule(db, "Urgent")
    set_now(PASSED + timedelta(minutes=1))
    page = client.get(f"/staff/{van_a}/cases/{case}").text
    clock = page[page.index("data-wait-clock"):page.index('id="case-actions"')]
    assert f'data-every="{r["take_within_min"]}"' in clock and f'data-until="{r["act_within_min"]}"' in clock
    assert re.search(r'data-w="wait">', clock) and re.search(r'data-w="remind" role="status" hidden', clock)
    set_now(PASSED + timedelta(minutes=r["take_within_min"]))
    page = client.get(f"/staff/{van_a}/cases/{case}").text
    assert re.search(r'data-w="wait" hidden', page) and re.search(r'data-w="remind" role="status">', page)
    assert f'data-remind-case="{case}"' in client.get(f"/staff/{van_a}/dashboard").text


def test_past_his_time_the_case_is_with_the_head_nurse_and_he_may_still_answer(client, db, lan, van_a):
    case, r = passed(db, lan, ALARM), rule(db, "Urgent")
    set_now(PASSED + timedelta(minutes=r["act_within_min"] + 1))
    page = client.get(f"/staff/{van_a}/dashboard").text
    moved = re.search(rf'<span data-moved-case="{case}".*?</span>', page, re.S).group(0)
    assert "Hoàng Thị Yến" in moved
    page = client.get(f"/staff/{van_a}/cases/{case}").text
    assert "data-late" in page and "data-guidance-form" in page
    client.post(f"/staff/{van_a}/cases/{case}/guidance", data={"custom_text": "Chị đến cấp cứu ngay."})
    assert f'data-moved-case="{case}"' not in client.get(f"/staff/{van_a}/dashboard").text


def test_notifications_are_sentences_with_one_action(client, db, lan, van_a, hai):
    case, theirs = passed(db, lan, ALARM), given(db, lan, hai)
    set_now(NOW)
    page = client.get(f"/staff/{van_a}/notifications").text
    line = re.search(rf'data-event="reply" data-case="{case}".*?</time>.*?</a>', page, re.S).group(0)
    assert "<b>" in line and vi("Reply to the mother") in line
    page = client.get(f"/staff/{hai}/notifications?show=todo").text
    assert theirs in page and vi("you are the doctor on duty") in page


def test_an_edited_instruction_keeps_its_guidance(client, db, lan, van_a):
    case = passed(db, lan)
    flag = db.execute("SELECT * FROM WATCH_FLAG WHERE user_id = ? AND active = 1 ORDER BY rowid LIMIT 1", (lan,)).fetchone()
    db.execute("UPDATE WATCH_FLAG SET custom_text = 'Nằm nghỉ và gọi bệnh viện' WHERE flag_id = ?", (flag["flag_id"],))
    db.commit()
    page = client.get(f"/staff/{van_a}/cases/{case}?edit={flag['flag_id']}").text
    form = page[page.index('id="instruction-form"'):]
    assert 'name="custom_text"' not in form[:form.index("</form>")]
    assert client.post(f"/staff/{van_a}/cases/{case}/instructions", data={"metric": flag["metric"], "note": "Đo mỗi sáng"}).status_code == 303
    new = db.execute("SELECT * FROM WATCH_FLAG WHERE user_id = ? AND metric = ? AND active = 1", (lan, flag["metric"])).fetchone()
    assert (new["note"], new["custom_text"], new["template_id"]) == ("Đo mỗi sáng", "Nằm nghỉ và gọi bệnh viện", flag["template_id"])


def test_a_case_of_another_doctor_is_view_only(client, db, lan, hai):
    case = passed(db, lan)                                            # Nguyễn Văn A's
    set_now(NOW)
    r = client.get(f"/staff/{hai}/cases/{case}")
    if r.status_code == 200:                                          # in his care (BR-010): he sees it, he cannot act
        assert "data-guidance-form" not in r.text and "data-doctor-now" in r.text
    assert case not in main(client.get(f"/staff/{hai}/cases?status=All&days=0").text)


def test_the_roster_starts_with_his_own_duty(client, hai, van_a):
    assert 'data-my-duty="1"' in client.get(f"/staff/{hai}/roster").text
    assert 'data-my-duty="0"' in client.get(f"/staff/{van_a}/roster").text


def test_an_answer_read_in_my_reports_counts_as_opened(client, db, lan, van_a):
    """CLI Q43 (5): the report's own page (S-026) shows the answer, so its notices are read; before the answer nothing is."""
    case = passed(db, lan)
    set_now(NOW)
    report = db.execute("SELECT metric_report_id FROM CARE_CASE WHERE case_id = ?", (case,)).fetchone()[0]
    unread = "SELECT COUNT(*) FROM NOTIFICATION WHERE case_id = ? AND read_at IS NULL"
    before = db.execute(unread, (case,)).fetchone()[0]
    client.get(f"/m/{lan}/reports/{report}")
    assert db.execute(unread, (case,)).fetchone()[0] == before                             # no answer yet: her notices stay new
    client.post(f"/staff/{van_a}/cases/{case}/guidance", data={"custom_text": "Chị đến khám trong hôm nay."})
    client.get(f"/m/{lan}/my-reports")                                                     # the list does not show the answer
    assert 'data-seen="unseen"' in client.get(f"/staff/{van_a}/cases/{case}").text
    client.get(f"/m/{lan}/reports/{report}")
    assert 'data-seen="seen"' in client.get(f"/staff/{van_a}/cases/{case}").text
    assert db.execute(unread, (case,)).fetchone()[0] == 0
