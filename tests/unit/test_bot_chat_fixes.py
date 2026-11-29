"""D-112 (proposed), 29/11/2026: three replies the BOT owner found wrong in the demo.
(1) "tôi cần y tá" was declined as out of scope → the nurse offer (D-93 list widened);
(2) "thế cua thì sao" after "ăn thịt gà" asked for the whole question → a general follow-up read with the earlier turns;
(3) "ko chảy máu là tốt hay xấu" got the danger notice → "ko" and other short spellings of "không" deny a sign (D-91)."""
from datetime import timedelta

import pytest

from mb360.bot import chat, classify, llm
from tests.acc_helpers import NOW


@pytest.fixture(autouse=True)
def fake_llm(monkeypatch):
    monkeypatch.setenv("MB360_LLM", "fake")


@pytest.mark.parametrize("q", ["tôi cần y tá", "Tôi cần gặp y tá", "em muốn gặp y tá", "y tá ơi", "toi can y ta",
                               "Mình cần bác sĩ", "I need a nurse", "Can I ask a nurse?"])
def test_asking_for_the_nurse_gets_the_offer(q):
    assert classify.classify(q) == {"category": "needs_nurse", "danger": False}


def test_a_general_question_about_seeing_a_doctor_stays_general():
    assert classify.classify("Khi nào cần gặp bác sĩ?")["category"] == "general"


@pytest.mark.parametrize("q", ["ko chảy máu là tốt hay xấu", "Em k bị ra máu, chỉ hỏi ăn gì cho tốt", "kh chảy máu có sao không"])
def test_short_spellings_of_khong_deny_a_danger_sign(q):
    assert classify.classify(q)["danger"] is False


@pytest.mark.parametrize("q", ["em ko bị ra máu nhưng đau bụng dữ dội", "ko biết có bị ra máu không", "ko đạp", "k còn ra máu"])
def test_uncertain_or_second_signs_stay_danger(q):
    assert classify.classify(q)["danger"] is True


def _last_bot(db, conv):
    return db.execute("SELECT text FROM CHAT_MESSAGE WHERE conversation_id = ? AND sender = 'Chatbot' ORDER BY rowid DESC LIMIT 1",
                      (conv,)).fetchone()[0]


def test_follow_up_after_a_general_answer_goes_to_the_llm_with_the_earlier_turn(db, user_id):
    uid, fake = user_id("tci-000123"), llm.FakeLLM()
    conv = chat.ask(db, uid, None, "ăn thịt gà", NOW, fake)
    chat.ask(db, uid, conv, "thế cua thì sao", NOW + timedelta(minutes=1), fake)
    assert fake.last_input[0] == "thế cua thì sao"
    assert [t["question"] for t in fake.last_input[1]["earlier"]] == ["ăn thịt gà"]
    assert _last_bot(db, conv) not in (chat.SMALL_TALK["unclear"], chat.DECLINE_TEXT)


def test_the_same_words_with_nothing_to_follow_still_ask_for_the_whole_question(db, user_id):
    conv = chat.ask(db, user_id("tci-000123"), None, "thế cua thì sao", NOW, llm.FakeLLM())
    assert _last_bot(db, conv) == chat.SMALL_TALK["unclear"]


def test_small_talk_after_a_general_answer_is_unchanged(db, user_id):
    uid = user_id("tci-000123")
    conv = chat.ask(db, uid, None, "ăn thịt gà", NOW, llm.FakeLLM())
    chat.ask(db, uid, conv, "cảm ơn", NOW + timedelta(minutes=1), llm.FakeLLM())
    assert _last_bot(db, conv) == chat.SMALL_TALK["thanks"]


@pytest.mark.parametrize("q, expected", [("ko đạp", "không đạp"), ("thai ko chay mau", "thai khong chay mau"),
                                         ("Vitamin K có nên uống không", "Vitamin K có nên uống không"), ("ok bạn", "ok bạn")])
def test_short_forms_are_read_as_khong(q, expected):
    assert classify.expand_short_no(q) == expected
