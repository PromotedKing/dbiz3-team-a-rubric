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


def test_dashboard_counts_match_the_cases(client, db, staff_id):
    doctor = staff_id("Nguyễn Văn A")                          # D-182, D-183 (proposed): the nurses have their own overviews
    rows = dashboard.cases(db, NOW, viewer=doctor)
    page = client.get(f"/staff/{doctor}/dashboard").text
    for t in (vi("Overview"), vi("Open cases"), vi("Where cases stand"), vi("Needs attention")):
        assert t in page, t
    for label, n in (("Open cases", sum(r["status"] != "Resolved" for r in rows)), ("Not viewed", sum(r["status"] == "Not viewed" for r in rows))):
        assert re.search(rf'{vi(label)}</span><span class="kpi-num">{n}<', page)
    for status in dashboard.STATUSES:
        assert f'data-status="{status}"' in page
    assert "Cảnh báo" not in page                              # the word Alert stays on S-028 (ALR BR-010)


def test_filters_by_source_and_date(client, db, staff_id):
    doctor = staff_id("Nguyễn Văn A")
    chat = sum(r["case_source"] == "Chatbot" for r in dashboard.cases(db, NOW, viewer=doctor))
    page = client.get(f"/staff/{doctor}/dashboard", params={"source": "Chatbot"}).text
    assert vi("{n} cases in this view", n=chat) in page
    assert vi("{n} cases in this view", n=0) in client.get(f"/staff/{doctor}/dashboard", params={"from": "2030-01-01"}).text


def test_doctor_sees_cases_assigned_to_them(client, db, staff_id):
    doctor = staff_id("Nguyễn Văn A")
    mine = db.execute("SELECT COUNT(*) FROM CARE_CASE WHERE status = 'Escalated to doctor' AND assigned_doctor_id = ?", (doctor,)).fetchone()[0]
    assert vi("{n} assigned to me", n=mine) in client.get(f"/staff/{doctor}/dashboard").text


def test_unknown_flag_shows_every_case(client, staff_id):
    nurse = staff_id("Trần Thị B")
    assert client.get(f"/staff/{nurse}/cases?flag=nope").status_code == 200
