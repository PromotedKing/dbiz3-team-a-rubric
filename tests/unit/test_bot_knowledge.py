"""BOT FR-016 (D-119 proposed): the knowledge base — every entry names a public medical source, passes the output check
and is used only for general questions; the LLM gets it as a reference and S-034 shows its source."""
import re
from datetime import date

import pytest

from mb360.bot import chat, classify, guard, knowledge, llm
from tests.acc_helpers import NOW

ENTRIES = knowledge.entries()
SOURCES = {"NHS", "CDC", "WHO", "Bộ Y tế", "Thu Cúc"}      # widen only with a named, public medical source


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


@pytest.mark.parametrize("q, entry", [
    ("Mẹ bầu có nên uống cà phê không?", "caffeine"),
    ("Bầu ăn cá ngừ được không?", "fish"),
    ("Bà bầu nên ăn gì?", "healthy-diet"),
    ("Khi mang thai có nên tập yoga không?", "exercise"),
    ("Dấu hiệu chuyển dạ là gì?", "signs-of-labour"),
    ("Cần chuẩn bị đồ đi sinh những gì?", "hospital-bag"),
    ("Làm sao để có sữa non cho con bú?", "breastfeeding-first-days"),
    ("Tập cơ sàn chậu sau sinh thế nào?", "post-pregnancy-body"),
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


def test_reference_is_added_to_the_question():
    e = knowledge.by_id("caffeine")
    text = llm.with_reference("Cà phê?", {"reference": e})
    assert text.startswith("Cà phê?") and "NHS" in text and e["text"] in text
    assert llm.with_reference("Cà phê?", {}) == "Cà phê?"
    assert "knowledge base" in llm.SYSTEM_PROMPT and "do not add numbers" in llm.SYSTEM_PROMPT


def test_local_answers_use_the_entry():
    assert llm.LocalAnswers().answer("Mẹ bầu có nên uống cà phê không?", {}).startswith(knowledge.by_id("caffeine")["text"])
