"""T006 — CLI US-3 #1, #2; S-064 #6 - #11; effect on the mother's S-027 / S-025A / S-028."""
from tests.integration.helpers import counts
from tests.integration.helpers import vi


def _template(db, title):
    return db.execute("SELECT template_id, content FROM GUIDANCE_TEMPLATE WHERE title = ?", (title,)).fetchone()


def test_doctor_sees_edit_and_the_form(client, db, staff_id, boundary_case):
    page = client.get(f"/staff/{staff_id('Phạm Quốc Dũng')}/cases/{boundary_case}").text
    assert ">" + vi("Edit") + "<" in page and "data-instruction-form" in page and vi("Add instruction") in page
    for metric in ("Blood pressure", "Blood glucose", "Urine protein"):
        assert f'value="{metric}"' in page
    assert vi("Save instruction") in page and 'name="template_id"' not in page   # D-184: no template on the doctor's page


def test_doctor_adds_an_instruction_and_the_mother_sees_it(client, db, user_id, staff_id, boundary_case):
    doctor, u09 = staff_id("Phạm Quốc Dũng"), user_id("tci-000126")
    case = boundary_case
    tpl = _template(db, "Blood glucose guidance")
    r = client.post(f"/staff/{doctor}/cases/{case}/instructions",
                    data={"metric": "Blood glucose", "note": "Measure fasting every morning", "template_id": tpl["template_id"], "custom_text": ""})
    assert r.status_code == 303 and r.headers["location"] == f"/staff/{doctor}/cases/{case}"
    page = client.get(r.headers["location"]).text
    assert vi("Blood glucose") in page and vi("Assigned {date} · Dr. {name}", date="27/09/2026", name="Phạm Quốc Dũng") in page

    assert vi("Measure fasting every morning") in client.get(f"/m/{u09}/instructions").text
    assert 'value="Blood glucose"' in client.get(f"/m/{u09}/report", params={"metric": "Blood glucose"}).text
    sent = client.post(f"/m/{u09}/report", data={"metric": "Blood glucose", "value": "6.0", "glucose_context": "fasting",
                                                  "measured_at": "2026-09-27T08:00", "symptoms": ["No symptoms"]})
    page = client.get(sent.headers["location"]).text                     # S-028: the chosen template is title-only in the
    assert tpl["content"] not in page and "data-guidance-pending" in page   # seed (D-24) → the pending line (QA BUG-07, D-121)


def test_instruction_without_guidance_uses_the_default_template(client, db, user_id, staff_id, boundary_case):
    doctor, u09 = staff_id("Phạm Quốc Dũng"), user_id("tci-000126")
    client.post(f"/staff/{doctor}/cases/{boundary_case}/instructions", data={"metric": "Urine protein", "note": "", "template_id": "", "custom_text": ""})
    sent = client.post(f"/m/{u09}/report", data={"metric": "Urine protein", "level": "2+", "measured_at": "2026-09-27T08:00",
                                                  "symptoms": ["No symptoms"]})
    default = db.execute("SELECT content FROM GUIDANCE_TEMPLATE WHERE is_default = 1").fetchone()[0]
    page = client.get(sent.headers["location"]).text
    assert default not in page and "data-guidance-pending" in page          # title-only default template (QA BUG-07)


def test_nurse_cannot_edit(client, db, staff_id, boundary_case):
    nurse, case = staff_id("Trần Thị B"), boundary_case
    page = client.get(f"/staff/{nurse}/cases/{case}").text
    assert ">" + vi("Edit") + "<" not in page and "data-instruction-form" not in page
    before = db.execute("SELECT COUNT(*) FROM WATCH_FLAG").fetchone()[0]
    r = client.post(f"/staff/{nurse}/cases/{case}/instructions", data={"metric": "Blood glucose", "note": "x"})
    assert r.status_code == 403
    assert db.execute("SELECT COUNT(*) FROM WATCH_FLAG").fetchone()[0] == before
