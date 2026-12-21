"""Nurse screen bug of the 7/12 test round (tab "LỖI MỚI 7/12"). Nurse view only: the doctor's pages are not changed.

Opening mother An Nhiên (tci-000133) from the board sometimes ended on "no longer available" (404): the demo chatbot case
got a random id each time the hosted demo rebuilt its database (sleep, deploy, reset), so an open board kept a dead link.
The demo case now has a fixed id; since D-145 it belongs to Phạm Ngọc Mai (tci-000126). (The placeholder wording in "Responses sent", the other bug of that round, is fixed on
main by D-114.)
"""
from datetime import datetime

from fastapi.testclient import TestClient

from mb360 import clock, db as dbmod, persona
from mb360.main import create_app


def _demo_db(when: datetime, monkeypatch):
    monkeypatch.setattr(persona, "_copy_art", lambda: None)
    clock.set(when)
    conn = dbmod.build()
    persona.install(conn, when)
    return conn


def _demo_chatbot_case(conn) -> str:
    return conn.execute("""SELECT c.case_id FROM CARE_CASE c JOIN USER_ACCOUNT u USING(user_id)
                           WHERE u.tci_account_ref = 'tci-000126' AND c.case_source = 'Chatbot'""").fetchone()[0]


def _staff(conn, name: str) -> str:
    return conn.execute("SELECT staff_id FROM STAFF WHERE full_name = ?", (name,)).fetchone()[0]


def test_demo_chatbot_case_keeps_its_id_when_the_demo_is_rebuilt(monkeypatch):
    """Bug 1: two rebuilds of the demo (e.g. before and after the hosted app slept) give the same case id, so the
    link on a board opened before the rebuild still opens the case for the nurse."""
    first = _demo_db(datetime(2026, 12, 7, 9, 0), monkeypatch)
    second = _demo_db(datetime(2026, 12, 7, 22, 0), monkeypatch)
    try:
        old_link = _demo_chatbot_case(first)
        assert _demo_chatbot_case(second) == old_link
        nurse = _staff(second, "Trần Thị B")
        page = TestClient(create_app(second), follow_redirects=False).get(f"/staff/{nurse}/cases/{old_link}")
        assert page.status_code == 200
        assert "Phạm Ngọc Mai" in page.text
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
