"""Team review of 08/12/2026, nurse and doctor alike.

1. "Send guidance to the mother": the line about what the mother does with the text comes before the button, the line
   about where she reads it ("My reports", not the screen code S-026) after it.
2. Case list, "Case source" column: wider, and a case carries at most one red flag that matches its source: the bot's
   danger sign (D-101) for a Chatbot case, "Alarm symptoms" (PRD M3 list, D-73) for a symptom or metric report. The
   table says whose view it is (role-nurse / role-doctor), so the two views can size their columns apart.
"""
import re

from mb360.bot import chat, llm
from mb360.cli import queue
from tests.acc_helpers import NOW
from tests.integration.helpers import vi

WEIGHT = "The mother reads and follows exactly what you write, so check it carefully before sending."
WHERE = "The mother will see this guidance when she opens the report in “My reports” in her app. After sending, the case keeps its current status."


def _rows(page: str) -> list[str]:
    return re.findall(r'<tr class=".*?</tr>', page, flags=re.S)          # the case rows (the header row has no class)


def _danger_case(db, user_id) -> str:
    uid = user_id("tci-000133")
    conv = chat.ask(db, uid, None, "Tôi bị ra máu", NOW, llm.FakeLLM())
    msg = db.execute("SELECT message_id FROM CHAT_MESSAGE WHERE conversation_id = ? AND sender = 'Mother'", (conv,)).fetchone()[0]
    return chat.handoff(db, uid, msg, "connect", NOW)


def _check_guidance_form(page: str):
    assert "S-026" not in page
    assert vi(WEIGHT) in page and vi(WHERE) in page
    assert page.index("data-guidance-weight") < page.index(vi("Send guidance") + "</button>") < page.index("data-guidance-where")


def test_nurse_guidance_form_copy(client, db, staff_id):
    nurse = staff_id("Trần Thị B")
    case_id = db.execute("SELECT case_id FROM CARE_CASE WHERE status = 'Not viewed' LIMIT 1").fetchone()[0]
    _check_guidance_form(client.get(f"/staff/{nurse}/cases/{case_id}").text)


def test_doctor_guidance_form_copy(client, db, staff_id):
    doctor = staff_id("Nguyễn Văn A")
    case_id = queue.list_cases(db, "Escalated to doctor", viewer=doctor)[0]["case_id"]
    page = client.get(f"/staff/{doctor}/cases/{case_id}").text
    assert vi("The mother is notified at once") in page and "S-026" not in page                     # D-184 (proposed)
    assert vi("Say clearly what she should do and when she must come to the hospital.") in page


def test_case_list_source_tags_and_one_flag_per_case(client, db, staff_id, user_id):
    _danger_case(db, user_id)
    nurse = staff_id("Hoàng Thị Yến")
    rows = _rows(client.get(f"/staff/{nurse}/cases?status=All&scope=all").text)   # whole ward (D-125)
    danger = [r for r in rows if "data-danger" in r]
    alarm = [r for r in rows if "data-alarm" in r]
    assert danger and alarm
    assert not any("data-alarm" in r for r in danger)                       # never both flags on one case
    assert all('">“' in r for r in danger) and not any('">“' in r for r in alarm)      # D-183: a chatbot case is the mother's own words
    assert all(vi("Alarm symptoms") in r for r in alarm)


def test_alarm_flag_follows_the_alarm_list_for_every_case_source(client, db, staff_id):
    """A row shows "Alarm symptoms" exactly when the queue marks an alarm symptom, whatever the source (team choice a)."""
    nurse = staff_id("Hoàng Thị Yến")                    # D-171: the whole ward is the head nurse's list
    expected = sum(1 for r in queue.list_cases(db) if r["alarm"] and not r["danger"])
    rows = _rows(client.get(f"/staff/{nurse}/cases?status=All&scope=all").text)   # whole ward (D-125)
    assert sum("data-alarm" in r for r in rows) == expected


def test_case_list_role_views(client, staff_id):
    nurse_page = client.get(f"/staff/{staff_id('Hoàng Thị Yến')}/cases?status=All").text
    doctor_page = client.get(f"/staff/{staff_id('Nguyễn Văn A')}/cases?status=All").text
    assert 'role-nurse"' in nurse_page and 'role-doctor"' in doctor_page
    rows = _rows(doctor_page)
    assert rows and all('class="c-by"' in r for r in rows)
    assert not any("data-danger" in r and "data-alarm" in r for r in rows)
