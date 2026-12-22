"""D-141 (proposed, 19/12/2026): clinical-web UI after the reference review (docs/build/cli-flow-ui-handover.md).

Look only — the list fits without a sideways scroll (week and level with the mother, time with the content), the case
head carries the level and the status; since the merge with D-167 (22/12/2026) every case is assigned and reads
"Assigned to …" with "Acknowledge" until its nurse acknowledges it. Seed clock: Sunday 27/09/2026 10:00 (tests/cli_helpers.NOW)."""
from mb360 import ui
from tests.cli_helpers import case_row
from tests.integration.helpers import vi


def test_case_list_has_no_level_week_or_time_column_but_keeps_them_in_the_row(client, staff_id):
    # D-182, D-183 (proposed): the nurses' tables have a level column; the week and the record code stay with the mother
    page = client.get(f"/staff/{staff_id('Hoàng Thị Yến')}/cases", params={"status": "All", "scope": "all"}).text
    for gone in ("Gestational age", "Submitted at"):
        assert f"<th>{ui.t(gone)}</th>" not in page
    assert page.count("<th>") == 7 and 'class="c-what"' in page and " lv-" in page
    doctor = client.get(f"/staff/{staff_id('Nguyễn Văn A')}/cases", params={"status": "All"}).text
    assert doctor.count("<th>") == 7


def test_case_head_shows_level_status_and_a_jump_to_the_actions(client, staff_id, boundary_case):
    nurse = staff_id("Trần Thị B")
    page = client.get(f"/staff/{nurse}/cases/{boundary_case}").text
    head = page[page.index("data-sticky-head"):page.index("</header>", page.index("data-sticky-head"))]
    assert "data-level=" in head and 'class="tag status' in head
    assert vi("Go to actions") in head and 'id="case-actions"' in page


def test_an_assigned_case_reads_assigned_until_its_nurse_acknowledges_it(client, db, staff_id, boundary_case):
    """D-141 (4) as replaced by D-167 (proposed, merge of 22/12/2026): every case is assigned, so the head reads
    "Assigned to you" / "Assigned to: …" with "Acknowledge" until its nurse acknowledges it (BR-024, FR-039)."""
    head, nurse = staff_id("Hoàng Thị Yến"), staff_id("Trần Thị B")
    assert case_row(db, boundary_case)["status"] == "Not viewed"
    client.post(f"/staff/{head}/cases/{boundary_case}/assign", data={"nurse_id": nurse})
    page = client.get(f"/staff/{nurse}/cases/{boundary_case}").text
    assert 'data-acknowledged="0"' in page and vi("Assigned to you") in page
    assert vi("Accept case") in page and vi("Taken by a nurse") not in page
    other = client.get(f"/staff/{head}/cases/{boundary_case}").text
    assert vi("Assigned to: {name}", name="Trần Thị B") in other
    client.post(f"/staff/{nurse}/cases/{boundary_case}/acknowledge")
    page = client.get(f"/staff/{nurse}/cases/{boundary_case}").text
    assert 'data-acknowledged="1"' in page and vi("Taken by a nurse") in page


def test_a_case_she_replied_to_while_not_viewed_keeps_acknowledge(client, db, staff_id, boundary_case):
    """BR-008: guidance keeps the status; her own case still offers "Acknowledge", never "Take case" (D-167)."""
    nurse = staff_id("Trần Thị B")
    client.post(f"/staff/{staff_id('Hoàng Thị Yến')}/cases/{boundary_case}/assign", data={"nurse_id": nurse})
    tpl = db.execute("SELECT template_id FROM GUIDANCE_TEMPLATE ORDER BY title").fetchone()[0]
    client.post(f"/staff/{nurse}/cases/{boundary_case}/guidance", data={"template_id": tpl})
    row = case_row(db, boundary_case)
    assert row["status"] == "Not viewed" and row["claimed_by"] == nurse
    page = client.get(f"/staff/{nurse}/cases/{boundary_case}").text
    assert vi("Assigned to you") in page and "data-take" not in page.split('id="case-actions"', 1)[1].split("</div>", 1)[0]


def test_assign_wording_is_that_of_the_canvas(client, staff_id):
    """D-134 wrote "Phân công ca"; the team's canvas of 22/12/2026 names the page "Giao ca" (D-183, proposed)."""
    page = client.get(f"/staff/{staff_id('Hoàng Thị Yến')}/assign").text
    assert ui.t("Give cases") == "Giao ca" and "Giao ca" in page and "Phân công ca" not in page
