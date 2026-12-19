"""T010 — US-1 #5 - #9 (nurse on S-064)."""
from tests.cli_helpers import RPT010, a_template, case_by_code, case_row, mild_case, written
from tests.integration.helpers import vi


def test_nurse_flow_on_rpt006(client, db, staff_id, boundary_case):
    nurse, case = staff_id("Trần Thị B"), boundary_case
    base = f"/staff/{nurse}/cases/{case}"

    r = client.post(f"{base}/view")
    assert r.status_code == 303 and r.headers["location"] == f"{base}?done=view"     # the page says what was done (19/12/2026)
    assert case_row(db, case)["status"] == "Viewed"
    assert 'data-done="view"' in client.get(r.headers["location"]).text

    r = client.post(f"{base}/guidance", data={"template_id": a_template(db), "custom_text": ""})
    assert r.status_code == 303
    assert case_row(db, case)["status"] == "Viewed"
    assert db.execute("SELECT responder_role FROM STAFF_RESPONSE WHERE case_id = ?", (case,)).fetchone()[0] == "Nurse"

    assert client.post(f"{base}/escalate").status_code == 303
    row = case_row(db, case)
    # her responsible doctor is Away in the seed, so BR-011 routes the case to the doctor on duty (D-97)
    assert row["status"] == "Escalated to doctor" and row["assigned_doctor_id"] == staff_id("Vũ Minh Hải")

    page = client.get(base).text
    assert vi("Close case") not in page
    before = written(db)
    stale = client.post(f"{base}/close")     # only a stale screen still shows the button: refused, case shown as it is now
    assert stale.status_code == 303 and stale.headers["location"] == f"{base}?updated=1"
    assert case_row(db, case)["status"] == "Escalated to doctor"
    assert written(db) == before


def test_nurse_closes_a_case_not_escalated(client, db, staff_id):
    nurse, case = staff_id("Trần Thị B"), mild_case(db)      # D-123: RPT010 has an alarm symptom
    client.post(f"/staff/{nurse}/cases/{case}/guidance", data={"template_id": a_template(db), "custom_text": ""})   # D-123
    assert client.post(f"/staff/{nurse}/cases/{case}/close").status_code == 303
    assert case_row(db, case)["status"] == "Resolved"


def test_doctors_instructions_are_view_only_for_the_nurse(client, db, staff_id, boundary_case):
    page = client.get(f"/staff/{staff_id('Trần Thị B')}/cases/{boundary_case}").text
    assert vi("Doctor's instructions") in page
    assert ">" + vi("Edit") + "<" not in page and "data-instruction-form" not in page
