"""BOT FR-016 (D-119 proposed): the knowledge base — every entry names a public medical source, passes the output check
and is used only for general questions; the LLM gets it as a reference and S-034 shows its source."""
import re
from datetime import date

import pytest

from mb360.bot import chat, classify, guard, knowledge, llm
from tests.acc_helpers import NOW

ENTRIES = knowledge.entries()
VIETNAM = {"Bộ Y tế", "Thu Cúc", "Bệnh viện Từ Dũ", "Bệnh viện Hùng Vương", "Bệnh viện Phụ Sản Hà Nội", "Viện Dinh dưỡng",
           "Cổng Thông tin điện tử Chính phủ"}                # the last one only for maternity leave (D-224)
WORLD = {"NHS", "CDC", "WHO", "RCOG", "ACOG", "FDA", "MedlinePlus", "Office on Women's Health (Mỹ)",
         "Pregnancy, Birth and Baby (Úc)"}
SOURCES = VIETNAM | WORLD                                     # widen only with a named, public medical source


@pytest.mark.parametrize("e", ENTRIES, ids=lambda e: e["id"])
def test_every_entry_is_sourced_and_safe(e):
    src = e["source"]
    assert src["org"] in SOURCES and src["title"] and re.match(r"https://", src["url"])
    assert date.fromisoformat(src["checked"]) <= date(2026, 12, 31)
    assert 0 < len(e["text"]) <= 450                          # one chat bubble (SYSTEM_PROMPT limit)
    assert guard.check(e["text"]) == [], e["id"]              # no dose, no diagnosis, no watch-list food without "avoid"
    assert knowledge.find(e["topic"]) == e                    # its own topic finds it


def test_ids_are_unique():
    assert len({e["id"] for e in ENTRIES}) == len(ENTRIES) >= 20


def test_at_least_100_source_pages_from_vietnam_and_abroad():
    """D-224 (Sang, 28/12/2026)."""
    pages = {e["source"]["url"]: e["source"]["org"] for e in ENTRIES}
    assert len(pages) >= 100
    assert sum(org in VIETNAM for org in pages.values()) >= 40
    assert len(set(pages.values())) >= 10


@pytest.mark.parametrize("q, entry", [
    ("Mẹ bầu có nên uống cà phê không?", "caffeine"),
    ("Bầu ăn cá ngừ được không?", "fish"),
    ("Bà bầu nên ăn gì?", "healthy-diet"),
    ("Khi mang thai có nên tập yoga không?", "exercise"),
    ("Dấu hiệu chuyển dạ là gì?", "signs-of-labour"),
    ("Cần chuẩn bị đồ đi sinh những gì?", "hospital-bag"),
    ("Làm sao để có sữa non cho con bú?", "breastfeeding-first-days"),
    ("Tập cơ sàn chậu sau sinh thế nào?", "post-pregnancy-body"),
    ("Khi nào làm xét nghiệm tiểu đường thai kỳ?", "glucose-test"),          # D-156
    ("Siêu âm hình thái làm vào tuần mấy?", "screening-scans"),
    ("Ngôi mông thì có sinh thường được không?", "baby-position"),
    ("Mẹ bầu đi du lịch được không?", "travel"),                              # D-224, from here on
    ("Bà bầu đi máy bay được đến tuần bao nhiêu?", "flying"),
    ("Nghỉ khám thai được mấy lần?", "antenatal-leave"),
    ("Đo huyết áp tại nhà cho bà bầu thế nào?", "measure-bp"),
    ("Nhau bong non là gì?", "placental-abruption"),
    ("Có nên học lớp tiền sản không?", "antenatal-class"),
    ("Da kề da kiểu Kangaroo là thế nào?", "kangaroo-care"),
    ("Điểm Apgar là gì?", "apgar"),
    ("ba bau bi tao bon nen an gi?", "constipation"),                         # typed without accents
    ("Căng sữa sau sinh phải làm sao?", "engorgement"),                       # not the general "sau sinh" entry
    ("Nứt cổ gà khi cho con bú phải làm sao?", "sore-nipples"),               # not the general "cho con bú" entry
    ("Lấy máu gót chân cho bé sơ sinh để làm gì?", "newborn-heel-test"),
    ("Sau sinh nên chọn biện pháp tránh thai nào?", "contraception"),
    ("Is it safe to be near smoke while pregnant?", "secondhand-smoke"),
])
def test_general_questions_find_their_entry(q, entry):
    assert classify.classify(q)["category"] == "general"
    assert knowledge.find(q)["id"] == entry


def test_nothing_matches_an_unrelated_question():
    assert knowledge.find("an toàn khi đi xe") is None


def test_the_llm_gets_the_entry_and_the_answer_keeps_its_source(db, user_id):
    fake = llm.FakeLLM()
    conv = chat.ask(db, user_id("tci-000133"), None, "Mẹ bầu có nên uống cà phê không?", NOW, fake)
    assert fake.last_input[1]["reference"]["id"] == "caffeine"
    q = db.execute("SELECT parsed_intent FROM CHAT_MESSAGE WHERE conversation_id = ? AND sender = 'Mother'", (conv,)).fetchone()
    assert '"source": "caffeine"' in q[0]


def test_a_nurse_question_never_gets_an_entry(db, user_id):
    fake = llm.FakeLLM()
    chat.ask(db, user_id("tci-000133"), None, "Em bị ợ nóng và đau bụng, có sao không?", NOW, fake)
    assert fake.last_input is None                            # BR-002: no LLM, no knowledge answer


@pytest.mark.parametrize("q", ["Em bị thủy đậu phải làm sao?", "Em bị nứt cổ gà", "Bé nhà em bị vàng da", "Em bị táo bón"])
def test_her_own_problem_still_goes_to_a_nurse(q):
    """D-224 adds entries on these topics; BR-002 keeps her own case away from them."""
    assert classify.classify(q)["category"] == "needs_nurse"


def test_reference_is_added_to_the_question():
    e = knowledge.by_id("caffeine")
    text = llm.with_reference("Cà phê?", {"reference": e})
    assert text.startswith("Cà phê?") and "NHS" in text and e["text"] in text
    assert llm.with_reference("Cà phê?", {}) == "Cà phê?"
    assert "knowledge base" in llm.SYSTEM_PROMPT and "do not add numbers" in llm.SYSTEM_PROMPT


def test_local_answers_use_the_entry():
    assert llm.LocalAnswers().answer("Mẹ bầu có nên uống cà phê không?", {}).startswith(knowledge.by_id("caffeine")["text"])



@pytest.mark.parametrize("week, entry", [(12, "antenatal-care"), (20, "weight-gain"), (24, "glucose-test"), (36, "baby-position")])
def test_the_week_table_follows_the_antenatal_schedule(week, entry):
    """D-156 (BOT owner, §10 Q23): the scans at 11 – 14 and 18 – 21 weeks, the glucose test at 24 – 28, the position from 36."""
    assert knowledge.for_week(week)["id"] == entry
    ids = {i for r in knowledge.json.loads(knowledge.Path(knowledge.KNOWLEDGE_FILE).read_text(encoding="utf-8"))["weekly"]["ranges"] for i in r["ids"]}
    assert ids <= {e["id"] for e in ENTRIES}
