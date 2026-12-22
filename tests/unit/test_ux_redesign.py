"""D-144 (proposed, 19/12/2026): the clinical-web part of the UI/UX redesign (docs/build/ux-redesign-proposal.md).

A doctor lands on the cases escalated to him; the list and the board are two views of one queue with a strip of the
open cases by level; on a wide screen the case page keeps the queue beside it; the head nurse assigns the suggested
nurse in one tap and can still choose another. No rule or data change. Seed clock: tests/cli_helpers.NOW."""
from tests.integration.helpers import vi


def test_a_doctor_lands_on_his_cases_and_a_nurse_on_her_overview(client, staff_id):
    doctor, nurse = staff_id("Nguyễn Văn A"), staff_id("Trần Thị B")
    r = client.get(f"/staff/{doctor}", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == f"/staff/{doctor}/cases"
    signed_in = client.post("/staff/sign-in", data={"staff_id": doctor}, follow_redirects=False)
    assert signed_in.headers["location"] == f"/staff/{doctor}/cases"
    assert client.get(f"/staff/{nurse}", follow_redirects=False).headers["location"] == f"/staff/{nurse}/dashboard"


def test_list_and_board_are_two_views_with_a_level_strip(client, staff_id):
    """D-144 put a List / Columns switch on both; D-171 (proposed) takes the board out of the menu and the switch off the
    list (the status chips do its work); the board still opens at its address, with its switch back to the list."""
    nurse = staff_id("Hoàng Thị Yến")
    page = client.get(f"/staff/{nurse}/cases", params={"scope": "all"}).text
    assert "view-toggle" not in page and f'href="/staff/{nurse}/board"' not in page
    strip = page[page.index("data-summary"):page.index("</div>\n</div>", page.index("data-summary"))]
    for label in ("Urgent", "High", "Routine", "Past the limit"):
        assert vi(label) in strip
    board = client.get(f"/staff/{nurse}/board").text
    assert 'aria-current="page">' + vi("Columns") in board


def test_the_case_page_keeps_the_queue_beside_it_with_the_open_case_marked(client, staff_id, boundary_case):
    nurse = staff_id("Trần Thị B")
    page = client.get(f"/staff/{nurse}/cases/{boundary_case}").text
    assert "data-side-queue" in page and vi("Your queue") in page
    assert f'data-side-case="{boundary_case}"' in page                    # the open case is listed, never left out
    mark = page[page.index(f'data-side-case="{boundary_case}"') - 200:page.index(f'data-side-case="{boundary_case}"')]
    assert 'aria-current="page"' in mark


def test_the_head_nurse_assigns_the_suggested_nurse_in_one_tap(client, db, staff_id, boundary_case):
    head = staff_id("Hoàng Thị Yến")
    # D-167, D-169 (proposed, merged 22/12/2026): every case is assigned at once. B goes Away without acknowledging the
    # case she was given at 09:55, so it comes back to the head nurse (the only nurse present) and waits on this page;
    # then a third nurse starts her shift and the page suggests her (D-171: as the design). The page is read without
    # the lazy moves (actions.replaying), as it stands the moment she starts.
    from tests.cli_helpers import NOW, add_nurse, make_away, set_now, start_shift
    from datetime import timedelta
    from mb360.cli import actions
    make_away(db, staff_id("Trần Thị B"), since="2026-09-27 09:58")
    at = NOW + timedelta(minutes=25)
    set_now(at)
    client.get(f"/staff/{head}/assign")                       # the case comes back to her
    other = add_nurse(db)                                       # invented, data model §11
    start_shift(db, other, at)
    with actions.replaying():
        page = client.get(f"/staff/{head}/assign").text
    assert f'data-need="{boundary_case}"' in page
    card = page[page.index(f'data-need="{boundary_case}"'):]
    card = card[:card.index("</article>")]
    # the suggestion is the least loaded nurse present, never the head nurse herself ("Handle it myself") nor B
    assert f'data-suggest="{other}"' in card and vi("Assign to {name}", name="Đỗ Thị Thử") in card
    assert vi("Handle it myself") in card
    assert '<select name="nurse_id"' in card                              # she can still choose another (BR-015)


def test_a_case_another_nurse_holds_is_still_marked_in_the_side_queue(client, staff_id, boundary_case):
    head, nurse = staff_id("Hoàng Thị Yến"), staff_id("Trần Thị B")
    client.post(f"/staff/{head}/cases/{boundary_case}/take")             # another nurse holds it: not in "mine"
    page = client.get(f"/staff/{nurse}/cases/{boundary_case}").text
    assert f'data-side-case="{boundary_case}"' in page


def test_the_case_page_puts_the_actions_under_its_head_and_the_value_large(client, staff_id, boundary_case):
    page = client.get(f"/staff/{staff_id('Trần Thị B')}/cases/{boundary_case}").text
    head_end = page.index("</header>", page.index("data-sticky-head"))
    assert head_end < page.index("case-actbar") < page.index('id="case-actions"') < page.index("case-report")
    if "data-case-value" in page:                                          # a metric report: value against its threshold
        assert 'class="big"' in page


def test_guidance_templates_are_chips_and_no_template_is_the_default(client, staff_id, boundary_case):
    page = client.get(f"/staff/{staff_id('Trần Thị B')}/cases/{boundary_case}").text
    if "data-template-chips" not in page:
        return                                                             # no guidance form for this case at this time
    chips = page[page.index("data-template-chips"):page.index("</fieldset>", page.index("data-template-chips"))]
    assert 'name="template_id" value="" checked' in chips and vi("No template") in chips
    assert chips.count('type="radio" name="template_id"') >= 2


# 19/12/2026 refinements (UI only) --------------------------------------------------------------------------------

def _open_in_tab(page: str) -> int:
    return page.count('<span class="tag status ') - page.count('<span class="tag status done')


def test_an_empty_status_filter_says_where_the_open_cases_of_the_tab_are(client, staff_id):
    nurse = staff_id("Trần Thị B")
    whole = client.get(f"/staff/{nurse}/cases", params={"scope": "all", "status": "All"}).text
    assert _open_in_tab(whole) > 0                                         # the ward has open cases
    for status in ("Not viewed", "Viewed", "Escalated to doctor", "Resolved"):
        page = client.get(f"/staff/{nurse}/cases", params={"scope": "all", "status": status}).text
        if vi("No cases to handle.") in page:
            assert "data-other-status" in page and "status=All" in page and vi("Show all statuses") in page
        else:
            assert "data-other-status" not in page                       # a filter that lists cases needs no hint
    page = client.get(f"/staff/{nurse}/cases", params={"scope": "all", "status": "All"}).text
    assert "data-other-status" not in page


def test_past_the_limit_counts_the_response_rule_limits_like_the_banner(client, staff_id, db):
    from mb360 import clock
    from mb360.cli import duty, queue
    nurse = staff_id("Hoàng Thị Yến")
    page = client.get(f"/staff/{nurse}/cases", params={"scope": "all"}).text
    strip = page[page.index('class="qs-late"'):]
    shown = int(strip[strip.index("<b>") + 3:strip.index("</b>")])
    rules, at = duty.rules(db), clock.now()
    rows = [r for r in queue.list_cases(db, None, viewer=nurse, scope=queue.EVERYONE) if r["status"] != "Resolved"]
    assert shown == sum(queue.late(db, r, at, rules) is not None for r in rows)


def test_the_menu_count_is_a_badge_and_template_names_are_vietnamese(client, staff_id, boundary_case):
    nurse = staff_id("Trần Thị B")
    page = client.get(f"/staff/{nurse}/cases/{boundary_case}").text
    assert 'class="nav-count' in page and "data-home-count>(" not in page
    if "data-template-chips" in page:
        chips = page[page.index("data-template-chips"):page.index("</fieldset>", page.index("data-template-chips"))]
        assert "Blood pressure guidance" not in chips and vi("Blood pressure guidance") in chips


def test_the_doctor_s_instruction_form_is_folded_until_he_edits(client, staff_id, boundary_case):
    doctor = staff_id("Nguyễn Văn A")
    page = client.get(f"/staff/{doctor}/cases/{boundary_case}").text
    if "data-instruction-form" not in page:
        return                                                             # this doctor does not look after her
    assert '<details class="instr-details">' in page


def test_the_urgent_banner_gives_each_mother_her_own_card(client, staff_id):
    page = client.get(f"/staff/{staff_id('Hoàng Thị Yến')}/cases").text
    if "urgent-banner level-" not in page:
        return
    banner = page[page.index("urgent-banner level-"):page.index("</ul>", page.index("urgent-banner level-"))]
    assert 'class="ub-case lv-' in banner and 'class="ub-name"' in banner and 'class="ub-level"' in banner
    assert 'class="ub-wait"' in banner


# 19/12/2026: one language per page — the English page shows no Vietnamese stored text, the Vietnamese page no English
import re

VIETNAMESE = re.compile(r"[À-ỹĐđ]")


def test_stored_text_follows_the_page_language_both_ways():
    from mb360 import ui
    token = ui.use_language("en")
    try:
        assert ui.t_known("Khám thai định kỳ tuần 24") == "Routine antenatal visit, week 24"
        assert ui.t_known("Hẹn khám: 22/12/2026 · 08:00") == "Follow-up visit: 22/12/2026 · 08:00"
        assert ui.t_known("- Đo sáng và tối mỗi ngày đến buổi khám.") == "- Measure morning and evening every day until the visit."
        assert ui.t_known("Lời mẹ tự viết") == "Lời mẹ tự viết"                    # unknown text is shown as written
    finally:
        ui._language.reset(token)
    token = ui.use_language("vi")
    try:
        assert ui.t_known("None known") == "Chưa ghi nhận"
        assert ui.t_known("Measure fasting every morning\nNone known") == "Đo lúc đói mỗi sáng\nChưa ghi nhận"
    finally:
        ui._language.reset(token)


def test_the_english_follow_up_line_is_read_like_the_vietnamese_one():
    from mb360.acc import notices
    assert notices.parse_response("Follow-up visit: 22/12/2026 · 08:00")["follow_up"] == "22/12/2026 · 08:00"
    assert notices.parse_response("Hẹn khám: 22/12/2026 · 08:00")["follow_up"] == "22/12/2026 · 08:00"


def test_the_level_counts_follow_the_language_of_each_request(client, staff_id):
    """The counts were written "Urgent" | t: Jinja folds a filter on a constant once, so the first page's language stuck."""
    from mb360 import ui
    nurse = staff_id("Hoàng Thị Yến")
    client.get(f"/staff/{nurse}/cases")                                    # Vietnamese first
    client.cookies.set(ui.LANGUAGE_COOKIE, "en")
    page = client.get(f"/staff/{nurse}/cases").text
    strip = page[page.index("data-summary"):page.index('class="qs-late"')]
    assert ">Urgent<" in strip and ">Routine<" in strip and not VIETNAMESE.search(strip)


def test_the_demo_case_pages_keep_to_one_language(db, client, staff_id):
    from mb360 import clock, persona, ui
    persona.install(db, clock.now())
    nurse = staff_id("Trần Thị B")
    cases = set(re.findall(r"/cases/([0-9a-f-]{36})", client.get(f"/staff/{nurse}/cases", params={"scope": "all", "status": "All"}).text))
    vi_pages = [client.get(f"/staff/{nurse}/cases/{c}").text for c in sorted(cases)]
    client.cookies.set(ui.LANGUAGE_COOKIE, "en")
    en_pages = [client.get(f"/staff/{nurse}/cases/{c}").text for c in sorted(cases)]
    for english in ("None known", "Measure fasting every morning", "I have had a little bleeding since this morning"):
        assert not any(english in p for p in vi_pages)
    for vietnamese in ("Khám thai định kỳ", "Hẹn khám:", "Đo sáng (07:00)", "Huyết áp cao: nghỉ", "Em thấy"):
        assert not any(vietnamese in p for p in en_pages)


def test_numbers_and_units_are_not_reverse_translated():
    from mb360 import ui
    token = ui.use_language("en")
    try:
        assert ui.t_known("146/94") == "146/94" and ui.t_known("140/90 mmHg") == "140/90 mmHg"
    finally:
        ui._language.reset(token)


def test_sizes_and_spacing_keep_bubbles_apart(client, staff_id, boundary_case):
    """20/12 (proposed D-144): each instruction is its own row (text, then the date, Edit on the right); a menu label
    carries its count in one span, so the phone menu fits without scrolling sideways; a tag grows with wrapped text."""
    import pathlib
    import re
    page = client.get(f"/staff/{staff_id('Phạm Quốc Dũng')}/cases/{boundary_case}").text
    assert '<p class="instr-row"><span class="instr-main">' in page
    head = staff_id("Hoàng Thị Yến")
    nav = client.get(f"/staff/{head}/cases").text
    nav = nav[nav.index('<nav class="staff-nav"'):nav.index("</nav>")]
    assert nav.count('<span class="nl">') == 6 and re.search(r'<span class="nl">[^<]*<span class="nav-count', nav)
    css = (pathlib.Path(__file__).parents[2] / "app/mb360/static/staff.css").read_text(encoding="utf-8")
    assert ".tag { height: auto; min-height: 22px;" in css and ".assign-who { display: flex; flex-wrap: wrap;" in css


def test_take_it_sits_beside_view_report_not_over_the_waiting_time(client, db, staff_id, boundary_case):
    """20/12 (proposed D-144): an on-shift nurse's "Take it" is in the row's action cell with "View report", in the flow,
    instead of a button laid over the waiting time; the case page shows the queue beside it only from 1600 px."""
    import pathlib
    nurse = staff_id("Trần Thị B")
    # D-167 (proposed, merged 22/12/2026): every new case is assigned at once to a nurse present, so a case is free
    # only while no nurse is present — here nobody has started her shift yet
    db.execute("DELETE FROM STAFF_PRESENCE")
    db.execute("UPDATE CARE_CASE SET claimed_by = NULL, claimed_at = NULL WHERE case_id = ?", (boundary_case,))
    db.commit()
    from mb360.cli import actions
    head = staff_id("Hoàng Thị Yến")   # D-171: a free case shows on the head nurse's list (a nurse's holds hers only)
    with actions.replaying():          # read the list without her first request starting her shift (FR-044)
        page = client.get(f"/staff/{head}/cases", params={"scope": "all"}).text
    rows = [r for r in page.split("<tr class=")[1:] if "data-row-take" in r]
    assert rows
    for row in rows:
        mother = row[row.index('class="mother-cell"'):row.index("</td>")]
        assert "data-row-take" not in mother
        act = row[row.index('class="act-cell"'):]
        assert act.index("data-row-take") < act.index(vi("View report"))
    css = (pathlib.Path(__file__).parents[2] / "app/mb360/static/staff.css").read_text(encoding="utf-8")
    assert "@media (min-width: 1280px) and (max-width: 1599px)" in css and "td.act-cell { display: flex;" in css
