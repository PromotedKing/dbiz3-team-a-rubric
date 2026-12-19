"""D-141 (proposed, 19/12/2026): clinical-web UI after the reference review (docs/build/cli-flow-ui-handover.md).

Look only — the list fits without a sideways scroll (week and level with the mother, time with the content), the case
head carries the level and the status, and a case assigned by the head nurse reads "assigned, not taken yet" until
its nurse takes it. Seed clock: Sunday 27/09/2026 10:00 (tests/cli_helpers.NOW)."""
from mb360 import ui
from tests.cli_helpers import case_row
from tests.integration.helpers import vi


def test_case_list_has_no_level_week_or_time_column_but_keeps_them_in_the_row(client, staff_id):
    page = client.get(f"/staff/{staff_id('Trần Thị B')}/cases", params={"status": "All", "scope": "all"}).text
    for gone in ("Gestational age", "Submitted at", "Level"):
        assert f"<th>{ui.t(gone)}</th>" not in page
    assert page.count("<th>") == 8                                         # nurse: 8 columns (doctor: 7)
    assert 'class="tag level level-' in page and 'class="content-cell"' in page and " lv-" in page
    doctor = client.get(f"/staff/{staff_id('Nguyễn Văn A')}/cases", params={"status": "All"}).text
    assert doctor.count("<th>") == 7


def test_case_head_shows_level_status_and_a_jump_to_the_actions(client, staff_id, boundary_case):
    nurse = staff_id("Trần Thị B")
    page = client.get(f"/staff/{nurse}/cases/{boundary_case}").text
    head = page[page.index("data-sticky-head"):page.index("</header>", page.index("data-sticky-head"))]
    assert "data-level=" in head and 'class="tag status' in head
    assert vi("Go to actions") in head and 'id="case-actions"' in page


def test_an_assigned_case_reads_assigned_until_its_nurse_takes_it(client, db, staff_id, boundary_case):
    head, nurse = staff_id("Hoàng Thị Yến"), staff_id("Trần Thị B")
    assert case_row(db, boundary_case)["status"] == "Not viewed"
    client.post(f"/staff/{head}/cases/{boundary_case}/assign", data={"nurse_id": nurse})
    page = client.get(f"/staff/{nurse}/cases/{boundary_case}").text
    assert "data-assigned" in page and vi("Assigned to you · not taken yet") in page
    assert vi("Assigned to a nurse") in page and vi("Taken by a nurse") not in page
    assert vi("Take case") in page                                          # she accepts it
    other = client.get(f"/staff/{head}/cases/{boundary_case}").text
    assert vi("Assigned to {name} · not taken yet", name="Trần Thị B") in other
    client.post(f"/staff/{nurse}/cases/{boundary_case}/view")
    page = client.get(f"/staff/{nurse}/cases/{boundary_case}").text
    assert "data-assigned" not in page and vi("Your case") in page and vi("Taken by a nurse") in page


def test_a_case_she_replied_to_while_not_viewed_is_only_marked_as_viewed(client, db, staff_id, boundary_case):
    nurse = staff_id("Trần Thị B")
    tpl = db.execute("SELECT template_id FROM GUIDANCE_TEMPLATE ORDER BY title").fetchone()[0]
    client.post(f"/staff/{nurse}/cases/{boundary_case}/guidance", data={"template_id": tpl})
    row = case_row(db, boundary_case)
    assert row["status"] == "Not viewed" and row["claimed_by"] == nurse      # BR-008: guidance keeps the status
    page = client.get(f"/staff/{nurse}/cases/{boundary_case}").text
    assert "data-assigned" not in page and vi("Mark as viewed") in page and vi("Your case") in page


def test_assign_wording_is_phan_cong_not_giao_ca(client, staff_id):
    page = client.get(f"/staff/{staff_id('Hoàng Thị Yến')}/assign").text
    assert ui.t("Assign cases") == "Phân công ca" and "Giao ca" not in page
