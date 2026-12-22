"""Review of 22/12/2026 (D-178, D-179, proposed): what the mother tells the chatbot about her own readings and danger signs."""
import json

import pytest

from mb360.alr import validation
from mb360.bot import classify
from mb360.cli import actions
from mb360.cli.dashboard import ALARM_SYMPTOMS


def kind(text):
    return classify.classify(text)


@pytest.mark.parametrize("text", [
    "huyết áp em 170/110", "em đo huyết áp được 165/112", "hôm nay huyết áp 160/110", "HA 170/110", "vừa đo được 150/95",
    "huyet ap cua em 170/110", "huyết áp của em hôm nay là 170/110", "huyết áp 150/100 có nguy hiểm không",
    "đường huyết em 2.5", "đường huyết sau ăn của em 12", "đường huyết sau ăn 1 giờ là 11,2", "protein niệu của em 3+",
    "nhiệt độ của em 39 độ", "nhịp tim của em 140", "tim thai 90", "my blood pressure is 170/110", "my blood sugar is 2.5"])
def test_her_own_reading_is_offered_to_a_nurse_and_never_reaches_the_llm(text):
    assert kind(text)["category"] == "needs_nurse"           # BOT BR-002


@pytest.mark.parametrize("text", [
    "huyết áp mẹ bầu bao nhiêu là bình thường", "huyết áp bình thường là 120/80 phải không", "huyết áp trên 140/90 nghĩa là gì",
    "tuần 28 cần thử đường huyết không", "nên đo huyết áp ngày 2 lần không", "xét nghiệm đường huyết uống 75 g glucose thế nào",
    "huyết áp trong 3 tháng cuối thay đổi thế nào", "đo đường huyết sau ăn 2 giờ để làm gì", "What is a normal blood pressure in pregnancy?"])
def test_a_knowledge_question_with_a_number_stays_general(text):
    assert kind(text)["category"] == "general"


def test_a_request_to_report_a_reading_still_opens_the_form():
    assert kind("Gửi báo cáo huyết áp 130/85 giúp em")["category"] == "lookup"          # D-93


# The report form calls these urgent; the chatbot must hear the same signs in everyday words
SAID = {
    "Vaginal bleeding": ["em thấy máu khi đi vệ sinh", "có máu dính quần", "em bị ra ít máu"],
    "Severe abdominal pain": ["em đau bụng dữ dội"],
    "Waters breaking or fluid leakage": ["em bị rỉ ối"],
    "Severe headache, dizziness or blurred vision": ["nhức đầu dữ dội", "đau đầu không đỡ", "em bị hoa mắt", "severe headache"],
    "Absence of fetal movement": ["con em không cử động", "bé im lặng cả ngày"],
    "Fewer fetal movements than usual": ["bé đạp ít hơn"],
    "Contractions before 37 weeks": ["em bị co thắt liên tục"],
    "Fever of 38 °C or higher": ["em sốt 38 độ"],
    "Fits or fainting": ["em vừa bị xỉu", "em bị co giật"],
    "Difficulty breathing or chest pain": ["đau ngực", "tức ngực", "em khó thở"],
    "Sudden swelling of the face or hands": ["mặt em sưng lên", "tay sưng to", "my face is swollen"],
    "Pain in the upper abdomen or under the ribs": ["đau thượng vị", "đau dưới sườn phải", "pain under my ribs"],
}


def test_every_alarm_symptom_of_the_report_is_a_danger_sign_in_the_chat():
    assert set(SAID) == ALARM_SYMPTOMS <= set(validation.SYMPTOMS)
    assert [t for said in SAID.values() for t in said if not kind(t)["danger"]] == []


@pytest.mark.parametrize("text", ["I want to die", "em ngã cầu thang", "em bị ngã xe"])
def test_other_urgent_words_are_danger_signs(text):
    assert kind(text)["danger"]


@pytest.mark.parametrize("text", ["em không đau ngực", "em bị căng tức ngực", "tim đập nhanh"])
def test_a_denied_or_ordinary_sign_is_not_marked_as_danger(text):
    assert not kind(text)["danger"]


@pytest.mark.parametrize("text", ["em bị căng tức ngực", "tim đập nhanh", "tim đập nhanh 140"])
def test_a_symptom_that_is_not_an_alarm_still_gets_the_nurse_offer(text):
    assert kind(text)["category"] == "needs_nurse"


@pytest.mark.parametrize("danger", [True, False])
def test_only_a_chatbot_case_marked_as_danger_must_be_escalated(db, danger):
    """CLI BR-012 names the danger flag; `is_risk` is set for every question offered to a nurse."""
    case, message = db.execute("""SELECT c.case_id, m.message_id FROM CARE_CASE c JOIN CHAT_MESSAGE m ON m.message_id = c.chat_message_id
                                  WHERE c.case_source = 'Chatbot'""").fetchone()
    db.execute("UPDATE CHAT_MESSAGE SET is_risk = 1, parsed_intent = ? WHERE message_id = ?",
               (json.dumps({"intent": "needs_nurse", "danger": danger}), message))
    assert actions.must_escalate(db, case) == ("danger" if danger else None)


@pytest.mark.parametrize("field", ["systolic", "diastolic"])
def test_a_very_long_blood_pressure_is_refused_without_an_error(field):
    form = {"metric": "Blood pressure", "systolic": "120", "diastolic": "80", "symptoms": ["No symptoms"], "measured_at": "2026-09-27T09:00"}
    assert field in validation.validate(form | {field: "9" * 5000}, {"Blood pressure"})
