"""D-197 (proposed): a template's text goes into the guidance box; the response keeps the template and the words sent."""
from mb360.persona import RETIRED_TEMPLATE

from tests.cli_helpers import a_template
from tests.integration.helpers import vi


def _sent(db, case):
    return db.execute("SELECT template_id, custom_text FROM STAFF_RESPONSE WHERE case_id = ? ORDER BY rowid DESC LIMIT 1", (case,)).fetchone()


def test_every_chip_carries_the_text_of_its_template(client, db, staff_id, boundary_case):
    page = client.get(f"/staff/{staff_id('Trần Thị B')}/cases/{boundary_case}").text
    for title, content in db.execute("SELECT title, content FROM GUIDANCE_TEMPLATE"):
        assert content != title and len(content) <= 1000
    assert page.count('data-content="') == db.execute("SELECT COUNT(*) FROM GUIDANCE_TEMPLATE").fetchone()[0]
    assert RETIRED_TEMPLATE not in page


def test_edited_words_replace_the_template_text_and_keep_its_name(client, db, staff_id, user_id, boundary_case):
    nurse, template = staff_id("Trần Thị B"), a_template(db)
    title, content = db.execute("SELECT title, content FROM GUIDANCE_TEMPLATE WHERE template_id = ?", (template,)).fetchone()
    edited = "Mẹ nghỉ 10 phút rồi đo lại."
    client.post(f"/staff/{nurse}/cases/{boundary_case}/guidance", data={"template_id": template, "custom_text": edited})
    assert tuple(_sent(db, boundary_case)) == (template, edited)
    page = client.get(f"/staff/{nurse}/cases/{boundary_case}").text
    sent = page[page.index('class="resp-text"') - 300:page.index('class="resp-text"') + 300]
    assert edited in sent and "data-response-template" in sent and content.splitlines()[0] not in sent


def test_a_template_sent_as_it_is_keeps_a_copy_of_its_words(client, db, staff_id, boundary_case):
    nurse, template = staff_id("Trần Thị B"), a_template(db)
    content = db.execute("SELECT content FROM GUIDANCE_TEMPLATE WHERE template_id = ?", (template,)).fetchone()[0]
    client.post(f"/staff/{nurse}/cases/{boundary_case}/guidance", data={"template_id": template, "custom_text": ""})
    assert tuple(_sent(db, boundary_case)) == (template, content)


def test_empty_guidance_is_said_on_the_page_and_an_error_speaks_to_staff(client, db, staff_id, boundary_case):
    """D-200 (proposed): the page stops it; without JavaScript the server refuses and shows the staff error page."""
    case = f"/staff/{staff_id('Trần Thị B')}/cases/{boundary_case}"
    page = client.get(case).text
    assert "data-needs-text" in page and vi("Nothing is written yet. Write the guidance or pick a template above.") in page
    before = _sent(db, boundary_case)
    r = client.post(f"{case}/guidance", data={"template_id": "", "custom_text": "  "})
    assert r.status_code == 422 and 'data-error="422"' in r.text and _sent(db, boundary_case) == before
    assert vi("Choose a guidance template or write the text") in r.text and '<body class="staff' in r.text and "Mẹ hãy" not in r.text
