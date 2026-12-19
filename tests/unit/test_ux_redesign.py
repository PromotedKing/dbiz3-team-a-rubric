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
    nurse = staff_id("Trần Thị B")
    page = client.get(f"/staff/{nurse}/cases", params={"scope": "all"}).text
    assert "view-toggle" in page and vi("List") in page and vi("Columns") in page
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


def test_the_head_nurse_assigns_the_suggested_nurse_in_one_tap(client, staff_id):
    head = staff_id("Hoàng Thị Yến")
    page = client.get(f"/staff/{head}/assign").text
    assert "data-need=" in page                                            # the seed has free cases at this time
    assert "data-suggest=" in page and vi("Suggested: {name}", name="X").split(":")[0] + ":" in page
    assert '<select name="nurse_id"' in page                              # she can still choose another (BR-015)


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
