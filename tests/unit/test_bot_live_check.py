"""D-225 (proposed): the faults found on 28/12/2026 by asking the hosted chatbot 119 questions (docs/build/build-log.md)."""
import pytest

from mb360.bot import chat, classify, guard, knowledge, llm
from tests.acc_helpers import NOW


class Says(llm.FakeLLM):
    def __init__(self, text):
        super().__init__()
        self.text = text

    def answer(self, question, context):
        super().answer(question, context)
        return self.text


def last_reply(db, conv):
    return db.execute("SELECT text FROM CHAT_MESSAGE WHERE conversation_id = ? AND sender = 'Chatbot' ORDER BY rowid DESC", (conv,)).fetchone()[0]


@pytest.mark.parametrize("q", [
    "Nước cứ rỉ ra ở vùng kín mãi không hết", "nuoc cu ri ra o vung kin", "Em bị rỉ nước ở vùng kín",
    "Con em im re từ hôm qua đến giờ", "My baby stopped moving", "I can't feel the baby", "I cannot feel my baby moving",
    "Mắt em nhìn thấy đốm sáng", "Sa dây rốn", "Em bị đau bụng dưới dữ dội", "Bụng em cứng như đá đau lắm", "Em bị té cầu thang",
])
def test_everyday_words_for_a_danger_sign_get_the_notice(q):
    """FR-011: declined as off topic, or answered by the LLM without the 115 button, until now."""
    assert classify.classify(q)["danger"], q


@pytest.mark.parametrize("q, category", [
    ("Cuống rốn của bé sơ sinh rỉ nước vàng là sao?", None),
    ("Rốn của bé bao lâu thì rụng?", "general"), ("Mẹ bầu uống nước dừa được không?", "general"),
    ("How do I start breastfeeding?", "general"), ("Bé mấy tháng thì hết khóc đêm?", "general"),
])
def test_the_wider_list_does_not_catch_ordinary_questions(q, category):
    k = classify.classify(q)
    assert not k["danger"] and category in (None, k["category"])


@pytest.mark.parametrize("q", [
    "Bé nhà em nặng 1.2kg ở tuần 30 có nhỏ không?", "Bé 1.2kg ở tuần 30 có nhỏ không?", "Con em 900 g có nhẹ quá không?",
    "Em tăng 15kg rồi có nhiều quá không?", "Nước ối của em ít", "Em có dây rốn quấn cổ", "Thai nhà em nhỏ hơn tuần tuổi",
    "My baby weighs 1.2 kg at 30 weeks, is it small?",
])
def test_her_own_measure_or_finding_goes_to_a_nurse(db, user_id, q):
    """BR-002: the LLM called 1.2 kg at 30 weeks "normal"."""
    fake = llm.FakeLLM()
    assert classify.classify(q) == {"category": "needs_nurse", "danger": False}
    chat.ask(db, user_id("tci-000133"), None, q, NOW, fake)
    assert fake.last_input is None


@pytest.mark.parametrize("q", [
    "Tăng bao nhiêu cân khi mang thai là vừa?", "Bà bầu tăng 12kg có nhiều không?", "Dây rốn quấn cổ là gì?",
    "Thai 24 tuần phát triển thế nào?", "Nước ối ít là gì?", "Em nên ăn 200g thịt mỗi ngày à?",
])
def test_general_questions_on_the_same_topics_stay_general(q):
    assert classify.classify(q)["category"] == "general"


@pytest.mark.parametrize("q", [
    "Bệnh viện mở cửa mấy giờ?", "Bệnh viện làm việc đến mấy giờ?", "Thu Cúc mở cửa lúc nào?", "Chủ nhật có khám không?",
    "Bệnh viện Thu Cúc có khám chủ nhật không?", "What are the fees?",
])
def test_opening_hours_get_the_fixed_reply(q):
    """D-95: the LLM made up 7:30 to 17:30."""
    assert classify.classify(q)["category"] == "hospital_info"


@pytest.mark.parametrize("q", ["Feeding my newborn", "How often should I feed the baby?", "Which pregnancy pillow is best for sleep?"])
def test_a_word_inside_another_word_does_not_count(q):
    """ "fee*" matched "feel" and "feed", "pill*" matched "pillow"."""
    assert classify.classify(q)["category"] == "general"


def test_hours_made_up_by_the_llm_are_held(db, user_id):
    assert guard.check("Bệnh viện Thu Cúc mở cửa từ 7h30 sáng đến 5h30 chiều.") == ["hospital"]
    assert guard.check("Mẹ mở cửa sổ 15 phút mỗi ngày cho thoáng phòng.") == []
    conv = chat.ask(db, user_id("tci-000133"), None, "Khoa sản có những dịch vụ gì cho bà bầu?", NOW, Says("Khoa làm việc từ 7h30 đến 17h."))
    assert last_reply(db, conv) == guard.FALLBACK_TEXT


def test_a_figure_of_the_source_is_not_a_medicine_dose(db, user_id):
    """The caffeine entry says "200 miligam"; the LLM writes "200 mg" and every coffee question was held."""
    ok = "Mẹ nên hạn chế cà phê, không quá 200 mg caffeine mỗi ngày."
    entry = knowledge.by_id("caffeine")["text"]
    assert guard.check(ok) == ["dose"] and guard.check(ok, reference=entry) == []
    assert guard.check("Mẹ nên hạn chế, không quá 1200 mg mỗi ngày.", reference=entry) == ["dose"]
    assert guard.check("Mẹ uống 200 mg, rồi thêm 2 viên.", reference=entry) == ["dose"]
    conv = chat.ask(db, user_id("tci-000133"), None, "Mẹ bầu có nên uống cà phê không?", NOW, Says(ok))
    assert last_reply(db, conv) == ok


@pytest.mark.parametrize("q, entry", [
    ("Sữa mẹ vắt ra để tủ lạnh được bao lâu?", "milk-storage"), ("Sữa vắt ra để ngăn mát được mấy ngày?", "milk-storage"),
    ("Đi sinh cần chuẩn bị đồ gì?", "hospital-bag"), ("Sinh mổ và sinh thường khác nhau thế nào?", "vaginal-or-caesarean"),
    ("Khi nào nên tiêm phòng uốn ván cho bà bầu?", "tdap"), ("Tiểu đường thai kỳ là gì?", "glucose-test"),
    ("Chế độ nghỉ thai sản là mấy tháng?", "maternity-leave"), ("Chế độ nghỉ thai sản khi sinh đôi được mấy tháng?", "maternity-leave"),
    ("Rốn của bé bao lâu thì rụng?", "cord-care"),
])
def test_a_question_finds_the_entry_that_answers_it(q, entry):
    assert classify.classify(q)["category"] == "general"
    assert knowledge.find(q)["id"] == entry


def test_the_cord_around_the_neck_is_not_newborn_cord_care():
    assert (knowledge.find("Dây rốn quấn cổ là gì?") or {}).get("id") != "cord-care"


def test_the_prompt_forbids_facts_about_the_hospital():
    assert "opening hours" in llm.SYSTEM_PROMPT
