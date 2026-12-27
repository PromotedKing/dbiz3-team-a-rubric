"""27/12/2026 (Hải Anh, D-210 proposed): an answer from clinical staff opens by itself on the mother's screen, and the demo
has only the doctors a mother's case can reach."""
import re
from datetime import timedelta

from mb360 import clock, db, persona, visit_invite
from mb360.acc import notices
from mb360.cli import actions
from tests.acc_helpers import tci_home
from tests.integration.test_server_restart import start  # noqa: F401 (fixture)
from tests.integration.test_urgent_nurse_first_2712 import report

M = f"/m/{persona.USER}"


def popup(client, path):
    """The words of the dialog the page holds, or "" when there is none."""
    found = re.search(r'<template data-answer="([^"]*)">(.*?)</template>', client.get(path).text, re.S)
    return found and (found[1] and re.sub(r"<[^>]+>|\s+", " ", found[2]))


def test_an_answer_after_an_unread_status_notice_is_shown_on_every_screen_until_opened(start):
    server, client = start()
    conn = server.conn
    case = report(server, client)["case_id"]
    actions.escalate(conn, case, persona.NURSE, clock.now())
    before = notices.unread_count(conn, persona.USER)
    assert before and popup(client, f"{M}/timeline") == ""                       # a status notice is no answer
    actions.send_guidance(conn, case, persona.DOCTOR, clock.now(), custom_text="Chị <b>đến viện</b> nhé.\n- Mang sổ khám\nHẹn khám: Đến viện ngay")
    assert notices.unread_count(conn, persona.USER) == before                    # the count did not tell her
    for path in (f"{M}/home", f"{M}/timeline", f"{M}/chat"):
        text = popup(client, path)
        assert "Bác sĩ mời mẹ đến khám ngay" in text and "Trần Thu Hà" in text and "- Mang sổ khám" in text
        assert "&lt;b&gt;đến viện&lt;/b&gt;" in text
    answer = notices.new_answer(conn, persona.USER)
    assert client.get(f"{M}/notices/{answer['id']}").status_code == 200
    assert popup(client, f"{M}/timeline") == ""                                  # opened: never again
    actions.close_case(conn, case, persona.DOCTOR, clock.now())
    assert popup(client, f"{M}/timeline") == ""


def test_an_invitation_opens_too_and_the_tci_home_waits_for_the_first_opening(start):
    server, client = start()
    tci_home(client)
    client.get(f"{M}/home")                                  # the session is opened again from the TCI app (D-100)
    visit_invite.send(server.conn, persona.USER, persona.DOCTOR, visit_invite.AT_ONCE, "Chị vào viện nhé.", clock.now() + timedelta(minutes=1))
    assert "Chị vào viện nhé." in popup(client, f"{M}/timeline")
    assert "data-answer" not in client.get("/tci").text
    client.cookies.delete("mb360_first_opening")
    assert "Chị vào viện nhé." in popup(client, "/tci")


def test_only_the_doctors_a_case_can_reach_are_in_the_demo(start):
    server, client = start()

    def check():
        conn = server.conn
        assert [r[0] for r in conn.execute("SELECT full_name FROM STAFF WHERE role = 'Doctor' ORDER BY full_name")] == ["Nguyễn Văn A", "Trần Thu Hà"]
        assert conn.execute("SELECT COUNT(*) FROM GUIDANCE_TEMPLATE").fetchone()[0] == templates
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
        page = client.get("/staff").text + client.get("/tci/booking").text
        assert "Vũ Minh Hải" not in page and "Phạm Quốc Dũng" not in page
    templates = db.build().execute("SELECT COUNT(*) FROM GUIDANCE_TEMPLATE").fetchone()[0]
    check()
    client.post("/showcase/reset")
    check()


def test_a_nurses_guidance_opens_the_same_way(start):
    server, client = start()
    case = report(server, client)["case_id"]
    actions.send_guidance(server.conn, case, persona.NURSE, clock.now(), custom_text="Chị nằm nghỉ, tôi báo bác sĩ ngay.")
    text = popup(client, f"{M}/timeline")
    assert "Mẹ có lời nhắn mới" in text and "Y tá Phạm Thị Lan" in text and "Chị nằm nghỉ, tôi báo bác sĩ ngay." in text
