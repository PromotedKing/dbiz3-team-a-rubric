"""T009 — US-1 #1 - #4, US-2 #1, BR-005 (S-061 "Cases to handle")."""
from mb360 import ui
from tests.cli_helpers import case_by_code
from tests.integration.helpers import vi


def test_staff_selector_lists_the_seed_staff(client):
    page = client.get("/staff").text
    for name in ("Trần Thị B", "Hoàng Thị Yến", "Lê Thị Hạnh", "Nguyễn Văn A", "Phạm Quốc Dũng", "Vũ Minh Hải"):
        assert name in page


def test_staff_selector_hides_the_boundary_nurse_on_the_demo_build(client, monkeypatch):
    """T-06: the 100-character boundary nurse (seed S06) stays in the test build and leaves the demo picker, so that a
    tester never reads her padding. The tests build the plain app, where ui.SHOWCASE is False."""
    assert "Nguyễn Thị Minh Châu" in client.get("/staff").text
    monkeypatch.setattr(ui, "SHOWCASE", True)
    demo = client.get("/staff").text
    assert "Nguyễn Thị Minh Châu" not in demo and "sample text" not in demo
    assert "Hoàng Thị Yến" in demo                                        # the ordinary nurses stay


def test_case_page_hides_the_boundary_template_on_the_demo_build(client, monkeypatch, staff_id, boundary_case):
    """Like T-06: the boundary guidance template (seed tpl-G07, title padded with "sample text") stays in the test
    build and leaves the template picker of the case page on the demo build."""
    url = f"/staff/{staff_id('Trần Thị B')}/cases/{boundary_case}"
    assert "sample text" in client.get(url).text
    monkeypatch.setattr(ui, "SHOWCASE", True)
    demo = client.get(url).text
    assert "sample text" not in demo
    assert vi("Follow-up visit") in demo                                  # the ordinary templates stay (their names in Vietnamese)


def test_nurse_queue_header_and_default_filter(client, db, staff_id):
    """D-102 opened the nurse's list on "Not viewed"; D-171 (proposed) on "To handle", the cases still hers (Not viewed
    and Viewed); "All" is one click away. Only the head nurse sees the whole ward (D-125, BR-023)."""
    nurse = staff_id("Trần Thị B")
    page = client.get(f"/staff/{nurse}/cases").text
    assert vi("Nurse: {name}", name="Trần Thị B") in page
    assert 'data-active-filter="To handle"' in page
    assert page.count("data-row-case=") == db.execute(
        "SELECT COUNT(*) FROM CARE_CASE WHERE claimed_by = ? AND status IN ('Not viewed', 'Viewed')", (nurse,)).fetchone()[0]
    head = staff_id("Hoàng Thị Yến")
    page = client.get(f"/staff/{head}/cases", params={"status": "All", "scope": "all"}).text      # D-125: "Whole ward"
    assert page.count("data-row-case=") == db.execute("SELECT COUNT(*) FROM CARE_CASE").fetchone()[0]
    # BR-014 (D-125), D-171: a nurse's list holds the cases assigned to her, whatever "scope" the address asks for
    page = client.get(f"/staff/{nurse}/cases", params={"status": "All", "scope": "all"}).text
    assert page.count("data-row-case=") == db.execute(
        "SELECT COUNT(*) FROM CARE_CASE WHERE claimed_by = ?", (nurse,)).fetchone()[0]


def test_doctor_default_filter_and_notifications(client, staff_id):
    page = client.get(f"/staff/{staff_id('Nguyễn Văn A')}/cases").text
    assert vi("Dr. {name}", name="Nguyễn Văn A") in page
    assert 'data-active-filter="To handle"' in page and page.count("data-row-case=") == 0            # D-184 (proposed)
    page = client.get(f"/staff/{staff_id('Nguyễn Văn A')}/cases", params={"status": "Waiting to be closed"}).text
    assert page.count("data-row-case=") == 1                                                       # he answered it: his to close


def test_filter_and_empty_state(client, db, staff_id):
    nurse = staff_id("Trần Thị B")
    expected = db.execute("SELECT COUNT(*) FROM CARE_CASE WHERE status = 'Not viewed'").fetchone()[0]
    assert client.get(f"/staff/{nurse}/cases", params={"status": "Not viewed"}).text.count("data-row-case=") == expected
    db.execute("UPDATE CARE_CASE SET status = 'Not viewed' WHERE status = 'Viewed'")
    assert vi("No cases to handle.") in client.get(f"/staff/{nurse}/cases", params={"status": "Viewed"}).text


def test_view_report_opens_the_case(client, db, staff_id, boundary_case):
    nurse, case = staff_id("Trần Thị B"), boundary_case
    assert f'href="/staff/{nurse}/cases/{case}"' in client.get(f"/staff/{nurse}/cases").text


def test_nurse_default_view_is_not_viewed_by_priority(client, db, staff_id):
    """D-102 + D-104: "Not viewed" combined with "Sort: Priority" — above threshold first, then the longest wait."""
    from mb360.cli import queue
    nurse = staff_id("Trần Thị B")
    rows = queue.list_cases(db, "Not viewed", viewer=nurse, order=queue.PRIORITY)
    page = client.get(f"/staff/{nurse}/cases").text
    positions = [page.index(f'/cases/{r["case_id"]}') for r in rows]
    assert positions == sorted(positions) and len(rows) >= 2
    assert vi("Sort: Priority") in page
