"""D-109 — the "Notifications" page of the clinical web (S-059, S-061 #4)."""
import re
from mb360 import ui
from mb360.cli import actions

from tests.cli_helpers import NOW
from tests.integration.helpers import vi


def test_nurse_has_notifications_and_the_count_of_her_cases_on_the_case_list(client, db, staff_id):
    """D-105 dropped the nurse's bell; D-171 (proposed, FR-047) brings Notifications back for the cases given to her. The
    number next to the case list counts the cases still hers to handle (Not viewed and Viewed, BR-023)."""
    nurse = staff_id("Trần Thị B")
    waiting = db.execute("SELECT COUNT(*) FROM CARE_CASE WHERE claimed_by = ? AND status IN ('Not viewed', 'Viewed')",
                         (nurse,)).fetchone()[0]
    for path in ("dashboard", "board", "cases"):
        page = client.get(f"/staff/{nurse}/{path}").text
        assert f'href="/staff/{nurse}/notifications"' in page
        assert f"data-home-count>{waiting}</span>" in page


def test_doctor_bell_opens_the_notifications_page(client, db, staff_id):
    doctor = staff_id("Nguyễn Văn A")
    page = client.get(f"/staff/{doctor}/dashboard").text
    assert f'href="/staff/{doctor}/notifications"' in page and '<span class="badge zero">0</span>' in page    # D-184: what
    # waits for him; his one seed case has his answer and waits to be closed


def test_nurse_notifications_list_the_cases_given_to_her(client, db, staff_id):
    """D-171 (proposed, FR-047; was D-105's redirect to her case list): the page lists the open cases given to her."""
    nurse = staff_id("Trần Thị B")
    r = client.get(f"/staff/{nurse}/notifications", follow_redirects=False)
    assert r.status_code == 200
    for (case_id,) in db.execute("SELECT case_id FROM CARE_CASE WHERE claimed_by = ? AND status IN ('Not viewed', 'Viewed')", (nurse,)):
        assert f'data-given="{case_id}"' in r.text


def test_doctor_page_names_the_nurse_who_escalated(client, db, staff_id, boundary_case):
    nurse = staff_id("Trần Thị B")
    doctor = actions.escalate(db, boundary_case, nurse, NOW)
    page = client.get(f"/staff/{doctor}/notifications").text
    assert ui.t("Cases passed or given to you, newest first.") in page
    line = re.search(rf'data-case="{boundary_case}".*?</time>', page, re.S).group(0)
    assert ui.t("Nurse {name}", name="Trần Thị B") in line and "10:00" in line


def test_empty_state_for_a_doctor_with_no_escalated_case(client, staff_id):
    page = client.get(f"/staff/{staff_id('Phạm Quốc Dũng')}/notifications").text
    assert ui.t("No notifications.") in page and 'data-event=' not in page


def test_unknown_staff_member_gets_404(client):
    assert client.get("/staff/00000000-0000-0000-0000-000000000000/notifications").status_code == 404


def test_every_label_of_the_page_is_in_the_reference_table(client, db, staff_id, boundary_case):
    """D-79: no English text slips onto the screen (ui.MISSING is what the table does not have)."""
    ui.MISSING.clear()
    actions.escalate(db, boundary_case, staff_id("Trần Thị B"), NOW)
    for sid in [r[0] for r in db.execute("SELECT staff_id FROM STAFF WHERE role = 'Doctor'")]:   # D-105: doctors only
        assert client.get(f"/staff/{sid}/notifications").status_code == 200
    assert ui.MISSING == set()


def test_doctor_on_duty_page_lists_the_urgent_cases_nobody_acknowledged(client, staff_id):
    """BR-020 (D-167, proposed): the seed C9 / C10 (Urgent, not acknowledged past `doctor_after_min`) are in the
    Notifications list of the doctor on duty, marked like his take-over tab, and counted on his bell."""
    doctor = staff_id("Vũ Minh Hải")
    page = client.get(f"/staff/{doctor}/notifications").text
    listed = page.split("<main>", 1)[1]
    for case in ("5558445c-0fc4-5ad7-af53-26fd8ce33d2c", "4782e0dd-fd44-5536-a04d-f24675bb33d3"):
        assert f"/staff/{doctor}/cases/{case}" in listed
    assert listed.count(vi("no nurse accepted it in time")) == 2                    # D-184: why he has them, in the sentence
    assert re.search(r'<span class="badge"[^>]*>2<', page)
