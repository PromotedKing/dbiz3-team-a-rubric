"""D-85: clinical dashboard and case board. Every number opens the cases behind it; nothing is stored."""
import re

from mb360.cli import dashboard
from tests.cli_helpers import NOW
from tests.integration.helpers import bp_form, vi


def test_staff_page_opens_the_dashboard(client, staff_id):
    nurse = staff_id("Trần Thị B")
    r = client.get(f"/staff/{nurse}")
    assert r.status_code == 303 and r.headers["location"] == f"/staff/{nurse}/dashboard"
    # D-107: one sign-in screen for both roles — the picker is a dropdown posted to /staff/sign-in, not a list of links.
    page = client.get("/staff").text
    assert 'action="/staff/sign-in"' in page and f'value="{nurse}"' in page
    signed_in = client.post("/staff/sign-in", data={"staff_id": nurse}, follow_redirects=False)
    assert signed_in.status_code == 303 and signed_in.headers["location"] == f"/staff/{nurse}/dashboard"
    assert client.post("/staff/sign-in", data={"staff_id": "no-such-staff"}).status_code == 404


def test_a_doctors_overview_counts_the_cases_that_wait_for_him(client, db, staff_id):
    doctor = staff_id("Nguyễn Văn A")                          # D-184 (proposed): "My work" replaces the overview of the team
    mine = {r[0] for r in db.execute("SELECT case_id FROM CARE_CASE WHERE status = 'Escalated to doctor' AND assigned_doctor_id = ?", (doctor,))}
    page = client.get(f"/staff/{doctor}/dashboard").text
    assert f"<h1>{vi('My work')}</h1>" in page
    now, todo, close = (int(re.search(rf'data-work-{k}="(\d+)"', page).group(1)) for k in ("now", "todo", "close"))
    assert now + todo + close == len(mine) == 1
    assert set(re.findall(r'data-(?:urgent-row|row-case)="([^"]+)"', page)) == mine
    assert "Cảnh báo" not in page                              # the word Alert stays on S-028 (ALR BR-010)


def test_a_doctor_filters_his_list_by_source(client, db, staff_id):
    doctor = staff_id("Nguyễn Văn A")
    mine = [r for r in dashboard.cases(db, NOW, viewer=doctor) if r["status"] == "Escalated to doctor"]
    for source in dashboard.SOURCES:
        page = client.get(f"/staff/{doctor}/cases", params={"source": source, "status": "All", "days": 0}).text
        assert page.count("data-row-case=") == sum(r["case_source"] == source for r in mine), source


def test_unknown_flag_shows_every_case(client, staff_id):
    nurse = staff_id("Trần Thị B")
    assert client.get(f"/staff/{nurse}/cases?flag=nope").status_code == 200
