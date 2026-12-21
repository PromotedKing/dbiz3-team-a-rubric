"""D-116 – D-118 (proposed, 09/12/2026): the chatbot as a companion — next steps, talk, danger clusters across messages,
low mood over several days, the weekly check-in and what the nurse reads. Team draft, Pending SME (spec-BOT §10 Q20, Q21)."""
import json
from datetime import timedelta

import pytest

from mb360.bot import chat, classify, guard, llm
from tests.acc_helpers import NOW


def mother(user_id):
    return user_id("tci-000133")


def rows(db, conv):
    return db.execute("SELECT * FROM CHAT_MESSAGE WHERE conversation_id = ? ORDER BY sent_at, rowid", (conv,)).fetchall()


def parsed(row):
    return json.loads(row["parsed_intent"]) if row["parsed_intent"] else {}


@pytest.mark.parametrize("q, expect", [
    ("Hôm nay con đạp ít hơn mọi ngày", "danger"),            # D-116: everyday words for fewer kicks
    ("Từ sáng tới giờ chưa thấy con đạp", "danger"),
    ("Em bị ra dịch màu hồng", "danger"),
    ("Em nhức đầu mấy hôm nay", "needs_nurse"),
    ("Chồng em đánh em", "needs_nurse"),                     # D-117: violence
    ("Em muốn bỏ cái thai này", "needs_nurse"),              # never to the LLM
    ("Em mệt quá không muốn làm gì cả", "needs_nurse"),
    ("Dạo này em hay cáu với chồng, mệt lắm", "talk"),
    ("Chồng em đi làm xa, em tủi thân", "talk"),
    ("Bạn nói chuyện với mình được không", "talk"),
    ("Em thấy cô đơn", "talk"),                               # "em thấy" + a feeling is not a health question
    ("Em thấy đau bụng và lo quá", "needs_nurse"),            # a symptom still goes to the nurse
    ("Đoán giúp em con trai hay con gái", "small_talk"),
    ("Hôm nay trời đẹp quá", "out_of_scope"),
])
def test_routes(q, expect):
    k = classify.classify(q)
    assert ("danger" if k["danger"] else k["category"]) == expect


def test_distress_is_marked_for_the_card():
    assert classify.classify("Chồng em đánh em")["reason"] == "distress"


def test_cluster_across_messages():
    assert classify.classify("Em nhức đầu quá")["danger"] is False
    k = classify.classify("Em nhức đầu quá", ["Mấy hôm nay chân em phù"])
    assert k["danger"] is True and k["cluster"] == "headache_swelling_vision"
    assert classify.classify("Em nhức đầu quá", ["Chân em không phù"])["danger"] is False      # denied (D-91)
    assert classify.classify("Hôm nay ăn gì", ["Mấy hôm nay chân em phù"])["danger"] is False  # this message names no sign


def test_cluster_reads_the_last_48_hours(db, user_id):
    uid = mother(user_id)
    chat.ask(db, uid, None, "Mấy hôm nay chân em bị phù", NOW - timedelta(hours=30), llm.FakeLLM())
    conv = chat.ask(db, uid, None, "Em nhức đầu quá", NOW, llm.FakeLLM())
    q = rows(db, conv)[0]
    assert q["is_risk"] == 1 and parsed(q)["danger"] is True and parsed(q)["cluster"]
    other = user_id("tci-000123")
    chat.ask(db, other, None, "Mấy hôm nay chân em bị phù", NOW - timedelta(hours=60), llm.FakeLLM())
    conv = chat.ask(db, other, None, "Em nhức đầu quá", NOW, llm.FakeLLM())
    assert parsed(rows(db, conv)[0])["danger"] is False                                         # older than 48 hours


def test_talk_uses_the_companion_prompt_and_keeps_the_turns(db, user_id):
    uid, fake = mother(user_id), llm.FakeLLM()
    conv = chat.ask(db, uid, None, "Em buồn quá, cãi nhau với chồng", NOW, fake)
    q, a = rows(db, conv)
    assert parsed(q) == {"intent": "talk", "mood": "low"} and q["is_risk"] == 0
    assert fake.last_input[1]["mode"] == "talk" and llm.prompt_for(fake.last_input[1]) == llm.TALK_PROMPT
    chat.ask(db, uid, conv, "Mình muốn tâm sự thêm chút", NOW + timedelta(minutes=1), fake)
    assert fake.last_input[1]["earlier"][0]["question"] == "Em buồn quá, cãi nhau với chồng"
    assert db.execute("SELECT COUNT(*) FROM AI_RESPONSE_LOG WHERE conversation_id = ?", (conv,)).fetchone()[0] == 2


def test_a_talk_answer_that_sounds_like_a_lover_is_held(db, user_id):
    class Lover(llm.FakeLLM):
        def answer(self, question, context):
            return "Mình yêu mẹ lắm, đừng đi nhé."
    conv = chat.ask(db, mother(user_id), None, "Em thấy cô đơn", NOW, Lover())
    assert rows(db, conv)[1]["text"] == chat.TALK_FALLBACK
    assert guard.check("Mình yêu mẹ lắm") == [] and guard.check("Mình yêu mẹ lắm", talk=True) == ["companion"]


def test_low_on_three_days_gets_the_nurse_offer(db, user_id):
    uid = mother(user_id)
    for days in (6, 3):
        conv = chat.ask(db, uid, None, "Em buồn quá", NOW - timedelta(days=days), llm.FakeLLM())
        assert rows(db, conv)[0]["is_risk"] == 0
    conv = chat.ask(db, uid, None, "Hôm nay em lại buồn quá", NOW, llm.FakeLLM())
    q, a = rows(db, conv)
    assert q["is_risk"] == 1 and parsed(q)["reason"] == "low_mood" and a["text"] == chat.HANDOFF_TEXT


def test_low_days_outside_the_window_do_not_count(db, user_id):
    uid = mother(user_id)
    for days in (20, 16):
        chat.ask(db, uid, None, "Em buồn quá", NOW - timedelta(days=days), llm.FakeLLM())
    conv = chat.ask(db, uid, None, "Hôm nay em lại buồn quá", NOW, llm.FakeLLM())
    assert rows(db, conv)[0]["is_risk"] == 0


def test_daily_check_in(db, user_id):
    uid = mother(user_id)
    assert chat.check_in_due(db, uid, NOW)
    conv = chat.check_in(db, uid, None, "tired", NOW)
    q, a = rows(db, conv)
    assert q["text"] == chat.CHECK_IN["tired"][0] and parsed(q) == {"intent": "check_in", "check_in": "tired"}
    assert a["text"] == chat.CHECK_IN["tired"][1]
    sunday = NOW.replace(hour=23, minute=59)
    assert not chat.check_in_due(db, uid, sunday)
    with pytest.raises(chat.ChatError) as duplicate:
        chat.check_in(db, uid, conv, "good", sunday)
    assert duplicate.value.status == 409
    assert len(rows(db, conv)) == 2
    monday = sunday + timedelta(minutes=1)
    assert chat.check_in_due(db, uid, monday)
    assert chat.check_in_due(db, uid, monday + timedelta(days=3))
    chat.check_in(db, uid, conv, "good", monday + timedelta(days=3))
    assert not chat.check_in_due(db, uid, monday + timedelta(days=3, hours=12))
    assert chat.check_in_due(db, uid, monday + timedelta(days=4))
    with pytest.raises(chat.ChatError):
        chat.check_in(db, uid, None, "angry", NOW)


def test_low_check_ins_on_three_days_get_the_nurse_offer(db, user_id):
    uid = mother(user_id)
    chat.check_in(db, uid, None, "low", NOW - timedelta(days=8))
    chat.ask(db, uid, None, "Em buồn quá", NOW - timedelta(days=2), llm.FakeLLM())
    conv = chat.check_in(db, uid, None, "low", NOW)
    q, a = rows(db, conv)
    assert q["is_risk"] == 1 and parsed(q)["reason"] == "low_mood" and parsed(q)["check_in"] == "low"
    assert a["text"] == chat.HANDOFF_TEXT
    assert chat.handoff(db, uid, q["message_id"], "connect", NOW)         # she can connect as for any nurse offer


def test_she_can_send_only_this_message(db, user_id):
    uid = mother(user_id)
    conv = chat.ask(db, uid, None, "Em nhức đầu mấy hôm nay", NOW, llm.FakeLLM())
    q = rows(db, conv)[0]
    chat.handoff(db, uid, q["message_id"], "connect", NOW, share="question")
    q = rows(db, conv)[0]
    assert parsed(q)["share"] == "question" and q["handoff_choice"] == "Connect to nurse"


def test_local_talk_replies_pass_the_check():
    local = llm.LocalAnswers()
    for _, text in local.TALK:
        assert guard.check(text, talk=True) == [], text
    assert guard.check(local.TALK_DEFAULT, talk=True) == []
    assert local.answer("Em sợ đẻ lắm", {"mode": "talk"}).startswith("Lo lắng trước ngày sinh")
    assert local.answer("Em sợ đẻ lắm", {}) != local.answer("Em sợ đẻ lắm", {"mode": "talk"})


def test_the_companion_prompt_keeps_the_limits():
    p = llm.TALK_PROMPT
    assert p.startswith(llm.SYSTEM_PROMPT)
    for rule in ("never pretend to be a person", "never express love", "never guess the baby's sex", "Connect to nurse"):
        assert rule in p
