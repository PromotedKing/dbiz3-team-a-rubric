"""Nurse screen bugs of the 7/12 test round (tab "LỖI MỚI 7/12"). Nurse view only: the doctor's pages are not changed.

1. Opening mother An Nhiên (tci-000133) from the board sometimes ended on "no longer available" (404): the demo chatbot
   case got a random id each time the hosted demo rebuilt its database (sleep, deploy, reset), so an open board kept a
   dead link. The demo case now has a fixed id.
2. "Responses sent" showed the seed's "[Placeholder — to be supplied by the hospital] …" wording and the 1000-character
   boundary template ("… sample text …"). The nurse now sees the template's name, and the demo leaves the boundary
   template out of her list.
"""
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from mb360 import clock, db as dbmod, persona, ui
from mb360.main import create_app
from tests.integration.helpers import vi

PLACEHOLDER = "[Placeholder"
BOUNDARY = "sample text"


def _demo_db(when: datetime, monkeypatch):
    monkeypatch.setattr(persona, "_copy_art", lambda: None)
    clock.set(when)
    conn = dbmod.build()
    persona.install(conn, when)
    return conn


def _an_nhien_chatbot_case(conn) -> str:
    return conn.execute("""SELECT c.case_id FROM CARE_CASE c JOIN USER_ACCOUNT u USING(user_id)
                           WHERE u.tci_account_ref = 'tci-000133' AND c.case_source = 'Chatbot'""").fetchone()[0]


def _staff(conn, name: str) -> str:
    return conn.execute("SELECT staff_id FROM STAFF WHERE full_name = ?", (name,)).fetchone()[0]


def test_an_nhien_case_keeps_its_id_when_the_demo_is_rebuilt(monkeypatch):
    """Bug 1: two rebuilds of the demo (e.g. before and after the hosted app slept) give the same case id, so the
    link on a board opened before the rebuild still opens the case for the nurse."""
    first = _demo_db(datetime(2026, 12, 7, 9, 0), monkeypatch)
    second = _demo_db(datetime(2026, 12, 7, 22, 0), monkeypatch)
    try:
        old_link = _an_nhien_chatbot_case(first)
        assert _an_nhien_chatbot_case(second) == old_link
        nurse = _staff(second, "Trần Thị B")
        page = TestClient(create_app(second), follow_redirects=False).get(f"/staff/{nurse}/cases/{old_link}")
        assert page.status_code == 200
        assert "Nguyễn Thị An Nhiên" in page.text
    finally:
        first.close()
        second.close()
        clock.reset()


def test_a_real_chatbot_case_still_gets_a_new_random_id(db, user_id):
    """Bug 1 fix is for the demo data only: the app's own "Connect to nurse" cases keep random ids."""
    from mb360.alr import cases
    user = user_id("tci-000133")
    # two messages with no case yet: a message opens at most one case (CARE_CASE.chat_message_id is UNIQUE)
    first, second = [r[0] for r in db.execute("""SELECT message_id FROM CHAT_MESSAGE WHERE message_id NOT IN
                                                 (SELECT chat_message_id FROM CARE_CASE WHERE chat_message_id IS NOT NULL)
                                                 LIMIT 2""")]
    a = cases.open_chatbot_case(db, user, first, datetime(2026, 9, 27, 9, 0))
    b = cases.open_chatbot_case(db, user, second, datetime(2026, 9, 27, 9, 5))
    assert a != b


@pytest.fixture
def open_case(db):
    """A seed case still waiting for the nurse ("Not viewed"), so the guidance form is on her page."""
    return db.execute("SELECT case_id FROM CARE_CASE WHERE status = 'Not viewed' AND metric_report_id IS NOT NULL LIMIT 1").fetchone()[0]


def _template(db, title_like: str) -> str:
    return db.execute("SELECT template_id FROM GUIDANCE_TEMPLATE WHERE title LIKE ?", (title_like,)).fetchone()[0]


def test_nurse_sees_the_template_name_not_the_placeholder(client, db, staff_id, open_case):
    """Bug 2: "Responses sent" on the nurse's case page, after she sends a template still waiting for the hospital's wording."""
    nurse = staff_id("Trần Thị B")
    sent = client.post(f"/staff/{nurse}/cases/{open_case}/guidance", data={"template_id": _template(db, "Follow-up visit"), "custom_text": ""})
    assert sent.status_code == 303
    page = client.get(f"/staff/{nurse}/cases/{open_case}").text
    assert vi("Responses sent") in page
    assert PLACEHOLDER not in page
    assert "data-template-pending" in page
    assert vi("wording to be supplied by the hospital") in page


def test_nurse_never_sees_the_boundary_template_text(client, db, staff_id, open_case):
    """Bug 2: a response sent with the 1000-character boundary template shows its short name, without the filler."""
    nurse = staff_id("Trần Thị B")
    sent = client.post(f"/staff/{nurse}/cases/{open_case}/guidance",
                       data={"template_id": _template(db, "%sample text%"), "custom_text": "Mẹ nghỉ ngơi và đo lại."})
    assert sent.status_code == 303
    page = client.get(f"/staff/{nurse}/cases/{open_case}").text
    responses = page.split(vi("Send guidance to the mother"))[0]       # the "Responses sent" part, not the list
    assert BOUNDARY not in responses
    assert "Please submit the report again" in responses
    assert "Mẹ nghỉ ngơi và đo lại." in responses                # the nurse's own words are still shown


def test_demo_leaves_the_boundary_template_out_of_the_nurse_list(client, staff_id, open_case, monkeypatch):
    """Bug 2: the hosted demo (ui.SHOWCASE) hides the boundary template from the nurse's "Choose a guidance template"."""
    nurse = staff_id("Trần Thị B")
    url = f"/staff/{nurse}/cases/{open_case}"
    assert "Please submit the report again" in client.get(url).text      # test build: the seed row stays reachable
    monkeypatch.setattr(ui, "SHOWCASE", True)
    page = client.get(url).text
    assert BOUNDARY not in page
    assert vi("Choose a guidance template ▾") in page
    assert "Follow-up visit" in page                                     # the ordinary templates stay


def test_doctor_view_is_unchanged(client, db, staff_id, monkeypatch):
    """The fixes are for the nurse only: the doctor's case page still lists every template, also on the demo."""
    from mb360.cli import queue
    doctor = staff_id("Nguyễn Văn A")
    case_id = queue.list_cases(db, "Escalated to doctor", viewer=doctor)[0]["case_id"]
    monkeypatch.setattr(ui, "SHOWCASE", True)
    page = client.get(f"/staff/{doctor}/cases/{case_id}")
    assert page.status_code == 200
    assert "Please submit the report again" in page.text
    assert "data-template-pending" not in page.text
