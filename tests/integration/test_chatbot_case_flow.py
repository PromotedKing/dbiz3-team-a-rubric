"""D-115 (proposed): the whole chatbot path — danger question → nurse → doctor → the mother — read from her side.
FR-018 still writes one notice per status change or response; the mother sees one card per case."""
import re

import pytest
from tests.integration.helpers import vi

from mb360.acc import notices

DANGER = "I have had a little bleeding since this morning, is that okay?"
ANSWER = "Please come to the maternity emergency room now."


@pytest.fixture(autouse=True)
def fake_llm(monkeypatch):
    monkeypatch.setenv("MB360_LLM", "fake")      # never call the network from tests


@pytest.fixture
def flow(client, db, user_id, staff_id):
    """Lan asks a danger question and agrees; a nurse escalates; her responsible doctor answers and closes."""
    uid = user_id("tci-000123")
    before = notices.unread_count(db, uid)
    r = client.post(f"/m/{uid}/chat", data={"text": DANGER})
    chat_url = r.headers["location"]
    form = re.search(r'action="(/m/[^"]+/handoff/[0-9a-f-]{36})"', client.get(chat_url).text).group(1)
    assert client.post(form, data={"choice": "connect"}).status_code == 303
    case = db.execute("""SELECT c.case_id FROM CARE_CASE c JOIN CHAT_MESSAGE m ON m.message_id = c.chat_message_id
                         WHERE c.user_id = ? AND m.text = ?""", (uid, DANGER)).fetchone()[0]
    nurse, doctor = staff_id("Trần Thị B"), staff_id("Nguyễn Văn A")
    assert client.post(f"/staff/{nurse}/cases/{case}/escalate").status_code == 303
    assert client.post(f"/staff/{doctor}/cases/{case}/guidance", data={"custom_text": ANSWER}).status_code == 303
    assert client.post(f"/staff/{doctor}/cases/{case}/close").status_code == 303
    return {"uid": uid, "case": case, "chat_url": chat_url, "before": before, "nurse": nurse}


def test_one_card_per_case(db, flow):
    rows = [n for n in notices.list_for(db, flow["uid"]) if n["case_id"] == flow["case"]]
    assert len(rows) == 4                                           # created, escalated, response, resolved (FR-018)
    cards = [c for c in notices.cards_for(db, flow["uid"]) if c["n"]["case_id"] == flow["case"]]
    assert len(cards) == 1
    card, = cards
    assert card["unread"] and card["preview"] == ANSWER and card["role"] == "Doctor"
    assert card["n"]["title"] == "Your question is Resolved"
    assert notices.unread_count(db, flow["uid"]) == flow["before"] + 1


def test_the_list_shows_the_answer_once(client, flow):
    page = client.get(f"/m/{flow['uid']}/notices").text.split("<template data-answer")[0]
    assert page.count(ANSWER) == 1
    assert vi("Your question is Resolved") == "Câu hỏi của mẹ đã được xử lý xong" and vi("Your question is Resolved") in page
    assert "Doctor " not in page


def test_opening_the_card_reads_the_whole_case(client, db, flow):
    newest = notices.list_for(db, flow["uid"])[0]
    assert newest["case_id"] == flow["case"]
    r = client.get(f"/m/{flow['uid']}/notices/{newest['notification_id']}")
    assert r.status_code in (200, 303)
    assert not db.execute("SELECT 1 FROM NOTIFICATION WHERE case_id = ? AND read_at IS NULL", (flow["case"],)).fetchone()
    assert notices.unread_count(db, flow["uid"]) == flow["before"]


def test_the_chat_card_follows_the_case(client, flow):
    page = client.get(flow["chat_url"]).text
    assert vi("View the answer") in page and f'/m/{flow["uid"]}/cases/{flow["case"]}' in page
    assert vi("Dr. {name} answered", name="Nguyễn Văn A") in page and ANSWER in page
    assert vi("Resolved") in page


def test_status_link_opens_the_case_before_an_answer(client, db, user_id):
    uid = user_id("tci-000133")
    url = client.post(f"/m/{uid}/chat", data={"text": DANGER}).headers["location"]
    form = re.search(r'action="(/m/[^"]+/handoff/[0-9a-f-]{36})"', client.get(url).text).group(1)
    client.post(form, data={"choice": "connect"})
    case = db.execute("""SELECT c.case_id FROM CARE_CASE c JOIN CHAT_MESSAGE m ON m.message_id = c.chat_message_id
                         WHERE c.user_id = ? AND m.text = ?""", (uid, DANGER)).fetchone()[0]
    page = client.get(url).text
    assert vi("Sent to a nurse") in page and f'href="/m/{uid}/cases/{case}"' in page and vi("View the answer") not in page


def test_staff_transcript_is_translated(client, flow):
    page = client.get(f"/staff/{flow['nurse']}/cases/{flow['case']}").text
    from mb360.bot.chat import HANDOFF_TEXT
    assert HANDOFF_TEXT not in page and vi(HANDOFF_TEXT) in page
