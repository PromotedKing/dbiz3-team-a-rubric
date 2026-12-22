"""S-034 with the companion (D-116 – D-118, proposed): next steps, talk bubbles, the daily check-in card and what the
nurse reads when the mother sends only one message."""
import re
from datetime import datetime

import pytest

from mb360 import clock
from mb360.bot import chat, routes
from tests.integration.helpers import vi


@pytest.fixture(autouse=True)
def fake_llm(monkeypatch):
    monkeypatch.setenv("MB360_LLM", "fake")      # never call the network from tests


def ask(client, uid, q, conv=None):
    r = client.post(f"/m/{uid}/chat" + (f"/{conv}" if conv else ""), data={"text": q})
    assert r.status_code == 303
    return r.headers["location"], client.get(r.headers["location"]).text


def test_a_symptom_offer_has_next_steps(client, user_id):
    uid = user_id("tci-000133")
    _, page = ask(client, uid, "Em nhức đầu mấy hôm nay")
    assert vi("Report a reading") in page and f'href="/m/{uid}/report"' in page
    assert vi("Book a check-up") in page and f'href="/m/{uid}/appointments"' in page      # S-106, D-88


def test_no_next_steps_under_a_danger_notice(client, user_id):
    _, page = ask(client, user_id("tci-000133"), "Hôm nay con đạp ít hơn mọi ngày")
    assert vi("Signs that need medical attention") in page and "data-actions" not in page


def test_a_cluster_says_why(client, user_id):
    uid = user_id("tci-000133")
    ask(client, uid, "Mấy hôm nay chân em bị phù")
    clock.set(datetime(2026, 9, 27, 11, 0))
    try:
        _, page = ask(client, uid, "Em nhức đầu quá")
    finally:
        clock.reset()
    assert vi("Together with what you told me earlier, these signs need a medical check right away.") in page


def test_talk_bubble(client, user_id):
    _, page = ask(client, user_id("tci-000133"), "Em buồn quá, cãi nhau với chồng")
    assert "data-talk" in page and vi("I am an AI assistant, not a doctor. If it feels like too much, a nurse can listen.") in page
    assert f'data-suggest="{vi(routes.NURSE_CHIP)}"' in page                  # low mood: a way to the nurse
    assert vi("Connect to nurse") not in page


def test_the_nurse_chip_opens_the_nurse_offer(client, user_id):
    uid = user_id("tci-000133")
    url, _ = ask(client, uid, "Em buồn quá")
    _, page = ask(client, uid, vi(routes.NURSE_CHIP), url.rsplit("/", 1)[1])
    assert vi("Connect to nurse") in page


def test_distress_card(client, user_id):
    _, page = ask(client, user_id("tci-000133"), "Chồng em đánh em")
    assert vi("You don't have to carry this alone.") in page and vi("Connect to nurse") in page
    assert "data-actions" not in page


def test_late_night_word(client, user_id):
    clock.set(datetime(2026, 9, 27, 23, 30))
    try:
        _, page = ask(client, user_id("tci-000133"), "Em thấy cô đơn")
    finally:
        clock.reset()
    assert vi("It's late, Mom. Rest is good for you and the baby; we can talk again tomorrow.") in page


def test_fetal_sex_is_never_guessed(client, user_id):
    _, page = ask(client, user_id("tci-000133"), "Đoán giúp em con trai hay con gái")
    assert vi(chat.SMALL_TALK["fetal_sex"]) in page


def test_check_in_card(client, user_id):
    uid = user_id("tci-000133")
    page = client.get(f"/m/{uid}/chat").text
    assert "data-check-in" in page and vi(chat.CHECK_IN_QUESTION) in page
    assert page.count('class="face-') == 5
    r = client.post(f"/m/{uid}/chat/check-in", data={"mood": "good"})
    assert r.status_code == 303
    page = client.get(r.headers["location"]).text
    assert vi(chat.CHECK_IN["good"][0]) in page and vi(chat.CHECK_IN["good"][1]) in page
    assert "data-check-in" not in page
    assert "data-check-in" not in client.get(f"/m/{uid}/chat").text
    assert client.post(f"/m/{uid}/chat/check-in", data={"mood": "angry"}).status_code == 422


def test_nurse_reads_only_the_message_she_sent(client, db, user_id, staff_id):
    uid = user_id("tci-000123")
    url, _ = ask(client, uid, "Bà bầu nên ăn gì để đủ sắt?")
    conv = url.rsplit("/", 1)[1]
    _, page = ask(client, uid, "Em nhức đầu mấy hôm nay", conv)
    q = db.execute("SELECT message_id FROM CHAT_MESSAGE WHERE conversation_id = ? AND is_risk = 1", (conv,)).fetchone()[0]
    assert vi("Send only this message, not the rest of our chat") in page
    client.post(f"/m/{uid}/chat/{conv}/handoff/{q}", data={"choice": "connect", "share": "question"})
    page = client.get(f"/m/{uid}/chat/{conv}").text
    assert vi("with this message only") in page
    case = db.execute("SELECT case_id FROM CARE_CASE WHERE chat_message_id = ?", (q,)).fetchone()[0]
    staff = client.get(f"/staff/{staff_id('Trần Thị B')}/cases/{case}").text
    assert "Em nhức đầu mấy hôm nay" in staff and "đủ sắt" not in staff


def test_by_default_the_nurse_reads_the_whole_chat(client, db, user_id, staff_id):
    uid = user_id("tci-000123")
    url, _ = ask(client, uid, "Bà bầu nên ăn gì để đủ sắt?")
    conv = url.rsplit("/", 1)[1]
    ask(client, uid, "Em nhức đầu mấy hôm nay", conv)
    q = db.execute("SELECT message_id FROM CHAT_MESSAGE WHERE conversation_id = ? AND is_risk = 1", (conv,)).fetchone()[0]
    client.post(f"/m/{uid}/chat/{conv}/handoff/{q}", data={"choice": "connect"})
    case = db.execute("SELECT case_id FROM CARE_CASE WHERE chat_message_id = ?", (q,)).fetchone()[0]
    staff = client.get(f"/staff/{staff_id('Trần Thị B')}/cases/{case}").text
    assert re.search("đủ sắt", staff)


def test_skipped_check_in_only_on_tab_entry(client, user_id):
    uid = user_id("tci-000133")
    url, conversation = ask(client, uid, "/help")
    assert "data-check-in" not in conversation
    entry = client.get(f"/m/{uid}/chat").text
    assert "data-check-in" in entry and "data-help" in entry
    assert f'action="{url}"' in entry
    assert "data-check-in" not in client.get(url).text


def test_diary_mood_hides_daily_prompt_but_keeps_chat(client, user_id):
    uid = user_id("tci-000123")
    entry = client.get(f"/m/{uid}/chat").text
    assert 'class="me"' in entry
    assert "data-check-in" not in entry


def test_nervous_mood_reaches_both_daily_pickers(client, user_id):
    uid = user_id("tci-000133")
    response = client.post(f"/m/{uid}/chat/check-in", data={"mood": "nervous"})
    assert response.status_code == 303
    assert vi(chat.CHECK_IN["nervous"][1]) in client.get(response.headers["location"]).text
    for path in ("home", "diary/new"):
        assert 'data-saved-mood="Nervous"' in client.get(f"/m/{uid}/{path}").text


# D-151 / D-152 (proposed): companion phases 2 and 3

def test_week_note_on_tab_entry_only(client, db, user_id):
    """FR-017: one sourced entry for her gestational week on tab entry; not inside a conversation."""
    from mb360.bot import knowledge
    uid = user_id("tci-000133")
    week = chat._week(db, uid, clock.now())
    note = knowledge.for_week(week)
    assert note is not None
    entry = client.get(f"/m/{uid}/chat").text
    assert "data-week-note" in entry and note["text"] in entry and note["source"]["url"] in entry
    url, conversation = ask(client, uid, "/help")
    assert "data-week-note" not in conversation


def test_happy_talk_suggests_the_diary(client, user_id):
    uid = user_id("tci-000133")
    _, page = ask(client, uid, "Hôm nay em vui lắm")
    assert "data-talk" in page and vi("Write in my diary") in page and f'href="/m/{uid}/diary/new"' in page


def test_low_talk_offers_the_nurse_not_the_diary(client, user_id):
    _, page = ask(client, user_id("tci-000133"), "Em buồn quá")
    assert f'data-suggest="{vi(routes.NURSE_CHIP)}"' in page and vi("Write in my diary") not in page


def test_talk_about_a_reading_suggests_reporting_it(client, user_id):
    uid = user_id("tci-000133")
    _, page = ask(client, uid, "Em lo lắng quá, sợ huyết áp lại cao")
    assert "data-talk" in page and vi("Report a reading") in page


def test_the_case_page_shows_her_mood_of_14_days(client, db, user_id, staff_id):
    """D-151: the mood tags she chose (here the chatbot check-in), never the diary text; not a screening result."""
    uid = user_id("tci-000133")
    client.post(f"/m/{uid}/chat/check-in", data={"mood": "low"})
    url, _ = ask(client, uid, "Em nhức đầu mấy hôm nay")
    conv = url.rsplit("/", 1)[1]
    q = db.execute("SELECT message_id FROM CHAT_MESSAGE WHERE conversation_id = ? AND is_risk = 1", (conv,)).fetchone()[0]
    client.post(f"/m/{uid}/chat/{conv}/handoff/{q}", data={"choice": "connect"})
    case = db.execute("SELECT case_id FROM CARE_CASE WHERE chat_message_id = ?", (q,)).fetchone()[0]
    staff = client.get(f"/staff/{staff_id('Trần Thị B')}/cases/{case}").text
    assert "data-mood-private" in staff and 'class="md-worried"' not in staff        # D-153: not shared yet
    assert client.post(f"/m/{uid}/profile/mood-sharing", data={"value": "1"}).status_code == 303
    other_nurse = client.get(f"/staff/{staff_id('Lê Thị Hạnh')}/cases/{case}").text
    assert "data-mood-others" in other_nurse and 'class="md-worried"' not in other_nurse   # D-154: not her case
    head = client.get(f"/staff/{staff_id('Hoàng Thị Yến')}/cases/{case}").text      # the head nurse
    assert "data-mood" in head and head.count('<li class="md-') == 14 and 'class="md-worried"' in head
    assert vi("Chosen by the mother on Home, in her diary or in the chatbot. Not a screening result.") in head
    # D-160 (proposed): the new case is assigned at once to a nurse present (here Trần Thị B), who answers for it
    assert db.execute("SELECT claimed_by FROM CARE_CASE WHERE case_id = ?", (case,)).fetchone()[0] == staff_id("Trần Thị B")
    assert 'class="md-worried"' in client.get(f"/staff/{staff_id('Trần Thị B')}/cases/{case}").text   # her nurse
    doctor = db.execute("SELECT doctor_id FROM PATIENT_ASSIGNMENT WHERE user_id = ? AND valid_to IS NULL", (uid,)).fetchone()
    if doctor:                                                                           # her responsible doctor
        assert 'class="md-worried"' in client.get(f"/staff/{doctor[0]}/cases/{case}").text
    other = db.execute("SELECT staff_id FROM STAFF WHERE role = 'Doctor' AND staff_id NOT IN (SELECT doctor_id FROM PATIENT_ASSIGNMENT WHERE user_id = ?) LIMIT 1", (uid,)).fetchone()[0]
    assert 'class="md-worried"' not in client.get(f"/staff/{other}/cases/{case}").text


def test_mood_sharing_is_a_consent_she_can_turn_off(client, db, user_id):
    """D-153 (BOT FR-018): off by default; each change adds a consent row; the check-in says who sees the mood."""
    from mb360 import moods
    uid = user_id("tci-000133")
    assert not moods.shared(db, uid)
    page = client.get(f"/m/{uid}/profile").text
    assert "data-mood-sharing" in page and 'aria-checked="false"' in page
    assert vi("Only you see the mood you choose, unless you share it in Profile.") in client.get(f"/m/{uid}/chat").text
    rows = db.execute("SELECT COUNT(*) FROM CONSENT_RECORD WHERE user_id = ?", (uid,)).fetchone()[0]
    clock.set(datetime(2026, 9, 27, 11, 0))
    try:
        client.post(f"/m/{uid}/profile/mood-sharing", data={"value": "1"})
        assert moods.shared(db, uid)
        assert vi("Your nurse and doctor can see the mood you choose. Change this in Profile.") in client.get(f"/m/{uid}/chat").text
        client.post(f"/m/{uid}/profile/mood-sharing", data={"value": "0"})       # same minute: the row is updated
    finally:
        clock.reset()
    assert not moods.shared(db, uid)
    assert db.execute("SELECT COUNT(*) FROM CONSENT_RECORD WHERE user_id = ?", (uid,)).fetchone()[0] == rows + 1
    assert client.post(f"/m/{uid}/profile/mood-sharing", data={"value": "yes"}).status_code == 422
