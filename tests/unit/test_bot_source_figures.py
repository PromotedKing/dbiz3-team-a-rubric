"""D-226 (proposed): the three points left open by the second check of the hosted chatbot (29/12/2026)."""
import json

import pytest

from mb360.bot import chat, classify, guard, knowledge, llm
from tests.acc_helpers import NOW
from tests.unit.test_bot_live_check import Says, last_reply

TDAP = "Mẹ nên tiêm Tdap trong thai kỳ, thường vào khoảng tuần 27‑36. Mẹ hỏi bác sĩ khi khám nhé."


def held(answer, entry_id, asked=""):
    return guard.check(answer, reference=knowledge.by_id(entry_id)["text"], asked=asked)


@pytest.mark.parametrize("answer, entry", [
    (TDAP, "tdap"),
    ("Mẹ có thể uống khoảng 1‑2 ly cà phê mỗi ngày.", "caffeine"),
    ("Sữa để ngăn mát được 3-4 ngày.", "milk-storage"),
])
def test_a_figure_the_entry_does_not_have_is_held(answer, entry):
    assert "figure" in held(answer, entry)


@pytest.mark.parametrize("answer, entry, asked", [
    ("Mẹ nên hạn chế, không quá 200 mg caffeine mỗi ngày.", "caffeine", ""),
    ("Ngăn mát dưới 4 °C giữ tới 2 ngày, ở phòng trên 26 °C chỉ 2 giờ.", "milk-storage", ""),
    ("Vắc xin phòng 3 bệnh. Mẹ hỏi bác sĩ nhé.", "tdap", ""),                      # the entry writes "ba bệnh"
    ("Ở tuần 24, mẹ hỏi bác sĩ khi khám nhé.", "tdap", "Tiêm uốn ván khi nào? 24"),   # her week, or a figure she asked about
    ("Trong 3 tháng đầu mẹ hỏi bác sĩ trước khi tiêm.", "tdap", ""),               # the name of a trimester
    ("Nếu có dấu hiệu nguy hiểm mẹ gọi 115 ngay.", "tdap", ""),
    ("Mẹ ăn thực phẩm giàu vitamin B12 và omega-3.", "tdap", ""),                  # part of a name
])
def test_figures_of_the_entry_the_question_or_a_name_pass(answer, entry, asked):
    assert held(answer, entry, asked) == []


def test_without_an_entry_no_source_is_shown_so_figures_are_not_compared():
    assert guard.check("Mẹ nên uống khoảng 2 lít nước mỗi ngày.") == []


def test_the_mother_gets_the_entry_itself_with_its_source(db, user_id):
    """The source line stood under "tuần 27 – 36", which the page's entry does not say."""
    conv = chat.ask(db, user_id("tci-000133"), None, "Khi nào nên tiêm phòng uốn ván cho bà bầu?", NOW, Says(TDAP))
    assert last_reply(db, conv) == knowledge.by_id("tdap")["text"]
    raw, entry = db.execute("SELECT ai_response_data, audit_log_entry FROM AI_RESPONSE_LOG WHERE conversation_id = ?", (conv,)).fetchone()
    entry = json.loads(entry)
    assert raw == TDAP and entry["output_check"] == ["figure"] and entry["shown"] == "reference"


def test_how_many_cups_is_answered_from_the_entry(db, user_id):
    """Held with "I can't give a safe answer" on 28 and 29/12/2026."""
    conv = chat.ask(db, user_id("tci-000133"), None, "Một ngày bà bầu uống được mấy ly cà phê?", NOW,
                    Says("Một ly cà phê có khoảng 95 mg caffeine, nên mẹ uống tối đa 2 ly."))
    reply = last_reply(db, conv)
    assert reply == knowledge.by_id("caffeine")["text"] and "100 miligam" in reply and "200 miligam" in reply


def test_a_figure_she_named_earlier_is_not_an_added_one(db, user_id):
    mai = user_id("tci-000133")
    conv = chat.ask(db, mai, None, "Bà bầu uống 3 ly trà mỗi ngày được không?", NOW, llm.FakeLLM())
    says = "Với 3 ly trà, mẹ nên hạn chế và hỏi bác sĩ nhé."
    chat.ask(db, mai, conv, "Còn cà phê thì sao?", NOW, Says(says))
    assert last_reply(db, conv) == says


def test_sex_after_birth_finds_its_own_entry():
    """It matched the entry on the belly muscles, which would now be shown word for word."""
    assert knowledge.find("Sau sinh bao lâu thì quan hệ lại được?")["id"] == "sex-after-birth"


def test_every_entry_passes_its_own_check():
    for e in knowledge.entries():
        assert guard.check(e["text"], reference=e["text"]) == [], e["id"]


def test_the_reference_asks_for_its_own_figures_only():
    assert "không thêm con số" in llm.with_reference("Cà phê?", {"reference": knowledge.by_id("caffeine")})


@pytest.mark.parametrize("q", [
    "Khoa sản Thu Cúc làm việc cuối tuần thế nào?", "Bệnh viện có làm việc thứ bảy không?", "Phòng khám chủ nhật có mở không?",
    "khoa san thu cuc lam viec cuoi tuan the nao", "Ngày lễ bệnh viện có khám không?", "Is the hospital open on Sunday?",
])
def test_the_hospital_on_a_day_off_gets_the_fixed_reply(q):
    """D-95: the first one was declined as off topic."""
    assert classify.classify(q)["category"] == "hospital_info"


@pytest.mark.parametrize("q", [
    "Bà bầu làm việc cuối tuần có mệt quá không?", "Khi nào mẹ bầu nên đến bệnh viện để sinh?", "Cuối tuần bà bầu nên ăn gì?",
])
def test_a_day_off_alone_or_the_hospital_alone_is_not(q):
    assert classify.classify(q)["category"] != "hospital_info"


def test_a_danger_sign_on_a_day_off_still_comes_first():
    assert classify.classify("Chủ nhật em bị ra máu, bệnh viện có khám không?")["danger"]
