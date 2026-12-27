"""D-219, D-220 (proposed): a phone call summarised for the nurse with AI, the past visits summed up for the doctor by the app.
The AI service is a stub: what it is sent and what the app does with its answer is what these tests hold."""
import json
import time

import pytest
from fastapi.testclient import TestClient

from mb360 import bodyfirst, clock, persona, serial
from mb360.acc import entry
from mb360.bot import llm
from mb360.cli import ai_text, call_notes, visit_summary
from mb360.main import create_app
from tests.integration.helpers import vi
from tests.integration.test_tci_booking import NOW

MAI, NURSE, DOCTOR = persona.USER, persona.NURSE, persona.DOCTOR
CALLS = f"/staff/{NURSE}/calls"
PAGE = f"/staff/{DOCTOR}/mothers/{MAI}"
TALK = ("Alo, chị là Nguyễn Thị Mai, số 0912 000 678 phải không ạ? Dạ vâng em Mai đây, mã TC-00200. "
        "Em bị đau đầu từ sáng, em đo huyết áp 132/84. Em không ra máu. "
        "Chị nằm nghỉ rồi 30 phút nữa đo lại giúp em nhé, có gì gọi lại ngay cho Phạm Thị Lan.")
ANSWER = {"reason": [{"text": "Mẹ báo đau đầu", "quote": "Em bị đau đầu từ sáng"}],
          "told": [{"text": "Đau đầu từ sáng", "quote": "bị đau đầu từ sáng"}],
          "readings": [{"text": "Huyết áp 132/84", "quote": "em đo huyết áp 132/84"}, {"text": "Huyết áp 150/95", "quote": "em đo huyết áp 132/84"}],
          "advised": [{"text": "Uống paracetamol", "quote": "chị uống paracetamol nhé"}],
          "next": [{"text": "Đo lại sau 30 phút", "quote": "30 phút nữa đo lại"}]}
MP3 = b"ID3\x04" + b"\x00" * 200


class Stub:
    name, model = "stub", "stub-1"

    def __init__(self, answer=ANSWER, heard=TALK):
        self.answer_json, self.heard, self.sent, self.files, self.locked = answer, heard, [], [], []

    def complete(self, system, text):
        self.sent.append(text)
        self.locked.append(serial.LOCK.locked())
        if isinstance(self.answer_json, Exception):
            raise self.answer_json
        return self.answer_json if isinstance(self.answer_json, str) else json.dumps(self.answer_json, ensure_ascii=False)

    def transcribe(self, data, kind):
        self.files.append((data, kind))
        return self.heard


@pytest.fixture
def ai(monkeypatch):
    stub = Stub()
    monkeypatch.setattr(llm, "get_client", lambda: stub)
    return stub


@pytest.fixture
def app(db, monkeypatch):
    clock.set(NOW)
    monkeypatch.setattr(persona, "_copy_art", lambda: None)
    persona.install(db, NOW)
    persona.onboard(db, NOW)
    with TestClient(create_app(db), follow_redirects=False) as client:
        yield client


def post_call(app, **data):
    files = {"audio": data.pop("audio")} if "audio" in data else None
    return app.post(CALLS, data={"mother": MAI, "informed": "1", "transcript": TALK} | data, files=files)


def the_call(db):
    return db.execute("SELECT * FROM CALL_NOTE").fetchone()


# ------------------------------------------------------------ the call

def test_a_pasted_call_becomes_a_draft_the_nurse_checks_before_anyone_else_sees_it(app, db, ai):
    sent = post_call(app)
    call = the_call(db)
    assert sent.status_code == 303 and sent.headers["location"] == f"{CALLS}/{call['call_id']}" and call["checked_at"] is None
    draft = app.get(sent.headers["location"]).text
    assert "Đau đầu từ sáng" in draft and "bị đau đầu từ sáng" in draft
    page = f"/staff/{DOCTOR}/mothers/{MAI}"
    assert "Đau đầu từ sáng" not in app.get(page).text                       # a draft is nobody's record

    saved = app.post(sent.headers["location"], data={"action": "save", "told": "Đau đầu từ sáng nay\n\n- Không ra máu", "next": "Gọi lại lúc 15:00"})
    assert saved.status_code == 303
    call = the_call(db)
    assert call["checked_at"] and json.loads(call["note"]) == {"told": ["Đau đầu từ sáng nay", "Không ra máu"], "next": ["Gọi lại lúc 15:00"]}
    assert "Đau đầu từ sáng nay" in app.get(page).text and "Gọi lại lúc 15:00" in app.get(page).text
    assert app.post(sent.headers["location"], data={"action": "save", "told": "khác"}).status_code == 409        # a saved note is locked
    assert app.post(sent.headers["location"], data={"action": "discard"}).status_code == 409
    assert db.execute("SELECT COUNT(*) FROM ACCESS_LOG WHERE action = 'call_note' AND user_id = ?", (MAI,)).fetchone()[0] == 1


def test_no_name_number_or_record_code_is_sent(app, db, ai):
    post_call(app)
    text, = ai.sent
    assert the_call(db)["transcript"] == TALK                                  # inside the app the nurse reads what was said
    for secret in ("Nguyễn Thị Mai", "Mai", "0912", "678", "TC-00200", "Phạm Thị Lan"):
        assert secret not in text, secret
    assert "132/84" in text and "30 phút" in text and "đau đầu" in text


@pytest.mark.parametrize("text,gone,kept", [
    ("Mai em đến khám, chị Mai nhớ nhé", "chị Mai", "Mai em đến khám"),       # "Mai" = tomorrow at the start of a sentence
    ("tên em là mai ạ, ngày mai em đến", "là mai", "ngày mai em đến"),
    ("sinh ngày 12/4/1996, hẹn 12/10", "1996", "12/10"),
    ("sinh ngày 12 tháng 4 năm 1996", "1996", "sinh ngày"),
    ("số không chín một hai không không không sáu bảy tám", "chín một hai", "số"),
    ("+84 912.000.678 gọi lại", "912", "gọi lại"),
    ("căn cước 001 096 012 345", "096", "căn cước"),
    ("đo một trăm bốn mươi trên chín mươi", "xxx", "một trăm bốn mươi trên chín mươi"),
])
def test_masking(app, db, text, gone, kept):
    masked = ai_text.mask(db, MAI, text)
    assert gone not in masked and kept in masked


def test_what_the_ai_wrote_without_the_call_behind_it_is_marked(app, db, ai):
    post_call(app)
    ai_note = json.loads(the_call(db)["draft"])
    assert [i["ok"] for i in ai_note["readings"]] == [True, False]            # 150/95 was never said
    assert ai_note["advised"][0]["ok"] is False                               # an invented quote
    page = app.get(f"{CALLS}/{the_call(db)['call_id']}").text
    assert page.count("data-unsure") == 2 and vi("Not found in the call: check it") in page


def test_danger_words_are_found_by_the_app_and_not_by_the_ai(app, db, ai):
    ai.answer_json = {k: [] for k in ANSWER} | {"reason": [{"text": "Hỏi thăm", "quote": "em không sao"}]}
    post_call(app, transcript="Em không sao. Từ tối qua em bị ra máu nhiều, em không sốt.")
    page = app.get(f"{CALLS}/{the_call(db)['call_id']}").text
    assert "data-danger" in page and "ra máu" in page.split("data-danger", 1)[1].split("</section>", 1)[0]
    assert db.execute("SELECT COUNT(*) FROM CARE_CASE WHERE status = 'Not viewed' AND user_id = ?", (MAI,)).fetchone()[0] == 0


@pytest.mark.parametrize("talk", [
    call_notes.SAMPLE,
    "Em có ra máu không? Dạ không ạ.",
    "Em có thấy ra máu gì không em? Dạ không, bé vẫn đạp tốt.",
    "Em có ra máu không?\nMẹ: Em không bị ra máu ạ, thế có cần đến viện không chị?",
    "Nếu ra máu hoặc nhìn mờ thì em đến viện ngay nhé.",
    "Nếu thấy ra máu, em gọi cho chị ngay."])
def test_a_sign_only_asked_about_and_denied_or_only_in_advice_is_not_a_danger_sign(talk):
    found = call_notes.signs(talk)
    assert not found["open"] and "ra máu" in found["cleared"]                    # the nurse still reads that it was left out


@pytest.mark.parametrize("talk", [
    "Em có ra máu không? Dạ có ạ.",
    "Em có ra máu không? Dạ không biết nữa chị.",
    "Em có ra máu không? Dạ không, chỉ một chút thôi.",
    "Em có ra máu không? Dạ không. Có một ít thôi ạ.",
    "Em có ra máu không? Dạ em đau đầu.",
    "Em có ra máu không? Dạ không đau bụng ạ.",
    "Em có ra máu không? Em có đau bụng không? Dạ không ạ.",
    "Em không ra máu. Em có ra máu không? Dạ có.",
    "Em có ra máu không? Em không ra máu. À sáng nay em có ra máu một ít.",
    "Em có ra máu, có sao không chị? Dạ không sao em.",
    "Em không ra máu đúng không? Dạ có ạ.",
    "Em không còn ra máu nữa.",
    "Nếu ra máu thì sao ạ, em bị từ sáng.",
    "Nếu em đang ra máu thì đến viện ngay.",
    "Nếu có gì thì gọi chị. Em bị ra máu.",
    "em co ra mau khong da khong a"])
def test_a_sign_stays_when_the_denial_is_not_certain(talk):
    found = call_notes.signs(talk)["open"]
    assert found and found[0]["word"] in ("ra máu",) and found[0]["quote"]


def test_a_long_call_without_full_stops_is_read_quickly():
    start = time.perf_counter()
    assert call_notes.signs(("em có ra máu " * 4600)[:call_notes.TEXT_MAX])["open"]
    assert time.perf_counter() - start < 5                                       # it was minutes: every request waits for it


def test_the_page_shows_where_a_sign_was_said_and_what_was_left_out(app, db, ai):
    page = app.get(post_call(app, transcript="Em có nhìn mờ không? Dạ không ạ. Từ tối qua em bị ra máu nhiều.").headers["location"]).text
    card = page.split("data-danger", 1)[1].split("</section>", 1)[0]
    assert "Từ tối qua em bị ra máu nhiều." in card and "nhìn mờ" not in card
    assert "nhìn mờ" in page.split("data-cleared", 1)[1].split("</p>", 1)[0]


# ------------------------------------------------------------ her own consent

def switch(app, value, user=MAI):
    return app.post(f"/m/{user}/profile/call-summary", data={"value": value})


def test_she_decides_on_her_profile_and_every_choice_is_kept(app, db):
    assert call_notes.allowed(db, MAI)                                         # the sample mother of the demo has it on
    assert switch(app, "0").status_code == 303 and not call_notes.allowed(db, MAI)
    page = app.get(f"/m/{MAI}/profile").text.split("data-call-summary", 1)[1].split("</form>", 1)[0]
    assert 'aria-checked="false"' in page and vi("Allow AI to summarise my calls with the nurse") in page
    switch(app, "1")
    assert [r[0] for r in db.execute("SELECT allowed FROM CALL_CONSENT WHERE user_id = ? ORDER BY rowid", (MAI,))] == [1, 0, 1]
    assert switch(app, "yes").status_code == 422


def test_it_is_off_until_she_turns_it_on_and_needs_the_terms_first(app, db):
    agreed = [r[0] for r in db.execute("SELECT DISTINCT user_id FROM CONSENT_RECORD WHERE accepted = 1 AND user_id != ?", (MAI,))]
    assert agreed and not any(call_notes.allowed(db, u) for u in agreed)
    db.execute("DELETE FROM CONSENT_RECORD WHERE user_id = ?", (agreed[0],))
    with pytest.raises(ValueError):
        call_notes.allow(db, agreed[0], True, NOW)


@pytest.mark.parametrize("data", [{}, {"transcript": "", "audio": ("a.mp3", MP3, "audio/mpeg")}])
def test_without_her_consent_nothing_is_sent_or_kept(app, db, ai, data):
    switch(app, "0")
    answer = post_call(app, **data)                                            # the nurse's tick is not enough
    assert answer.status_code == 422 and vi("This mother has not allowed AI summaries of her calls. Write the note yourself.") in answer.text
    assert the_call(db) is None and not ai.sent and not ai.files
    option = answer.text.split(f'<option value="{MAI}"', 1)[1].split(">", 1)[0]
    assert "data-allowed" not in option


def test_the_nurse_can_always_write_the_note_herself(app, db, ai):
    switch(app, "0")
    where = post_call(app, informed="", self="1").headers["location"]
    call = the_call(db)
    assert call["transcript"] == "" and call["agreed_at"] is None and not ai.sent           # what was pasted is not kept
    page = app.get(where).text
    assert vi("The words of the call") not in page and vi("Summarise again") not in page
    assert app.post(where, data={"action": "save", "told": "Hết đau đầu"}).status_code == 303 and "Hết đau đầu" in app.get(PAGE).text


def test_consent_withdrawn_while_the_recording_is_read_stops_everything(app, db, ai):
    heard = ai.transcribe
    ai.transcribe = lambda data, kind: (call_notes.allow(db, MAI, False, NOW), heard(data, kind))[1]
    assert post_call(app, transcript="", audio=("a.mp3", MP3, "audio/mpeg")).status_code == 422
    assert the_call(db) is None and not ai.sent


def test_consent_withdrawn_before_a_second_try_stops_the_ai(app, db, ai):
    ai.answer_json = TimeoutError("slow")
    where = post_call(app).headers["location"]
    switch(app, "0")
    app.post(where, data={"action": "retry"})
    page = app.get(where).text
    assert len(ai.sent) == 1 and vi("Summarise again") not in page
    assert vi("This mother has not allowed AI summaries of her calls. Write the note yourself.") in page


def test_the_note_says_who_confirmed_her_agreement_and_when(app, db, ai):
    where = post_call(app).headers["location"]
    assert the_call(db)["agreed_at"] and vi("She agreed on the phone, confirmed by {name} at {time}").split("{")[0] in app.get(where).text


def test_a_recording_is_turned_into_words_and_never_kept(app, db, ai):
    assert post_call(app, transcript="", audio=("Nguyen Thi Mai 0912000678.mp3", MP3, "audio/mpeg")).status_code == 303
    assert ai.files == [(MP3, "mp3")]                                          # not the file's own name
    call = the_call(db)
    assert "đau đầu từ sáng" in call["transcript"] and call["source"] == "Recording" and "ID3" not in str(tuple(call))


@pytest.mark.parametrize("data,message", [
    ({"informed": ""}, "Tell the mother first, then tick the box"),
    ({"transcript": "  "}, "Choose a recording or paste the words of the call"),
    ({"mother": "nobody"}, "Choose the mother"),
    ({"transcript": "", "audio": ("a.mp3", b"MZ not audio at all", "audio/mpeg")}, "This file is not a recording the app can read (mp3, m4a, wav, ogg, webm, flac)"),
])
def test_what_the_form_refuses(app, db, ai, data, message):
    answer = post_call(app, **data)
    assert answer.status_code == 422 and vi(message) in answer.text and the_call(db) is None and not ai.sent and not ai.files


def test_the_words_are_kept_when_the_ai_fails_and_the_nurse_can_try_again_or_write_it_herself(app, db, ai):
    ai.answer_json = TimeoutError("slow")
    where = post_call(app).headers["location"]
    assert "đau đầu từ sáng" in the_call(db)["transcript"] and the_call(db)["draft"] is None
    assert vi("The AI has not summarised this call. Try again, or write the note yourself.") in app.get(where).text
    ai.answer_json = "not json"
    assert app.post(where, data={"action": "retry"}).status_code == 303 and the_call(db)["draft"] is None
    ai.answer_json = ANSWER
    app.post(where, data={"action": "retry"})
    assert the_call(db)["draft"]
    app.post(where, data={"action": "discard"})
    assert the_call(db) is None


def test_an_empty_note_is_not_saved(app, db, ai):
    where = post_call(app).headers["location"]
    assert app.post(where, data={"action": "save", "told": " \n- "}).status_code == 422 and the_call(db)["checked_at"] is None


def test_a_long_call_is_kept_but_not_sent(app, db, ai):
    post_call(app, transcript="em chào chị. " * 1000)
    assert not ai.sent and len(the_call(db)["transcript"]) > call_notes.AI_MAX


def test_without_an_ai_key_a_recording_is_refused_and_pasted_words_still_work(app, db):
    page = app.get(CALLS).text
    assert 'type="file"' not in page and vi("The AI is not switched on here: paste the words of the call and write the note yourself.") in page
    assert post_call(app).status_code == 303 and the_call(db)["draft"] is None
    assert post_call(app, transcript="", audio=("a.mp3", MP3, "audio/mpeg")).status_code == 422


def test_only_a_nurse_on_shift_records_a_call_and_only_she_opens_her_draft(app, db, ai, staff_id):
    where = post_call(app).headers["location"].rsplit("/", 1)[-1]
    other = staff_id("Trần Thị B")
    assert app.get(f"/staff/{other}/calls/{where}").status_code == 403
    assert app.post(f"/staff/{other}/calls/{where}", data={"action": "save", "told": "x"}).status_code == 403
    assert app.get(f"/staff/{DOCTOR}/calls").status_code == 403
    assert app.post(f"/staff/{DOCTOR}/calls", data={"mother": MAI, "informed": "1", "transcript": TALK}).status_code == 403


def test_the_calls_are_in_the_nurses_menu_and_the_sample_only_in_the_demo(app, db, ai, monkeypatch):
    from mb360 import ui
    assert f'href="{CALLS}"' in app.get(f"/staff/{NURSE}/dashboard").text.split("</nav>", 1)[0]
    assert "sample=1" not in app.get(CALLS).text and "Alo" not in app.get(CALLS + "?sample=1").text
    monkeypatch.setattr(ui, "SHOWCASE", True)
    assert "sample=1" in app.get(CALLS).text and "Alo" in app.get(CALLS + f"?sample=1&mother={MAI}").text


# ------------------------------------------------------------ the past visits

def visits(db):
    return db.execute("SELECT * FROM VISIT WHERE user_id = ? ORDER BY visit_date", (MAI,)).fetchall()


def card(page):
    return page.split("data-visit-summary", 1)[1].split("</section>", 1)[0]


def test_the_doctor_reads_the_visits_on_one_card_and_nothing_is_sent_or_stored(app, db, ai):
    tables = db.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()[0]
    seen = card(app.get(PAGE).text)
    assert vi("Summary of {n} visits", n=5) in seen and "110/70" in seen and "116/74" in seen      # first and latest
    assert "112/70" not in seen and "650 g" in seen and "30 cm" in seen
    assert vi("Week {n}", n=8) in seen and "Đã thấy tim thai" in seen and vi("No visit reading was outside the thresholds.") in seen
    assert not ai.sent and db.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()[0] == tables


def test_every_visit_reading_outside_the_threshold_stays_on_the_card(app, db):
    db.execute("UPDATE HEALTH_METRIC_RECORD SET value = '150/95' WHERE visit_id = ? AND metric = 'Blood pressure'", (visits(db)[1]["visit_id"],))
    seen = card(app.get(PAGE).text)
    assert seen.count("data-outside") == 1 and "150/95" in seen.split("data-outside", 1)[1][:60]
    assert vi("Above threshold") in seen and vi("No visit reading was outside the thresholds.") not in seen


def test_the_doctors_words_stay_as_he_wrote_them(app, db):
    db.execute("UPDATE VISIT SET conclusion = 'Ổn định', doctor_note = 'Chị Mai tái khám tuần 28. Nguyễn Thị Mai uống viên sắt.' WHERE visit_id = ?", (visits(db)[-1]["visit_id"],))
    seen = card(app.get(PAGE).text)
    assert "Chị Mai tái khám tuần 28. Nguyễn Thị Mai uống viên sắt." in seen and "Ổn định" in seen


def test_a_conclusion_the_note_repeats_is_shown_once(app, db):
    assert card(app.get(PAGE).text).count("Thai phát triển phù hợp tuổi thai") == 1


def test_one_visit_needs_no_summary(db):
    lone = db.execute("SELECT user_id FROM VISIT GROUP BY user_id HAVING COUNT(*) = 1").fetchone()
    none = db.execute("SELECT user_id FROM USER_ACCOUNT WHERE user_id NOT IN (SELECT user_id FROM VISIT)").fetchone()
    assert all(visit_summary.build(db, row[0]) is None for row in (lone, none) if row) and (lone or none)


def test_the_doctor_has_it_on_the_case_page_and_the_nurse_a_way_to_note_a_call(app, db, ai):
    case = db.execute("SELECT case_id FROM CARE_CASE WHERE user_id = ? AND assigned_doctor_id = ?", (MAI, DOCTOR)).fetchone()[0]
    his = app.get(f"/staff/{DOCTOR}/cases/{case}").text
    assert "data-visit-summary" in his and vi("Past visits") not in his and "data-call-notes" not in his
    hers = app.get(f"/staff/{NURSE}/cases/{case}").text
    assert "data-visit-summary" not in hers and vi("Visit history") in hers and f"{CALLS}?mother={MAI}" in hers


# ------------------------------------------------------------ the server around them

def test_the_other_users_do_not_wait_for_the_ai():
    for path in (CALLS, f"{CALLS}/abc"):
        assert serial.locks_itself("POST", path) and not serial.locks_itself("GET", path)
    assert not serial.locks_itself("POST", PAGE) and not serial.locks_itself("POST", f"{PAGE}/invite")
    assert bodyfirst.limit_of(CALLS) > 25 * bodyfirst.MB and bodyfirst.limit_of(f"{CALLS}/abc") == bodyfirst.FORM_MAX


def test_the_lock_is_free_while_the_ai_writes(app, db, ai):
    post_call(app)
    assert ai.locked == [False]


def test_groq_gets_the_recording_under_a_name_that_says_nothing(monkeypatch):
    seen = {}

    class Answer:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return json.dumps(seen["reply"]).encode()

    def urlopen(req, timeout):
        seen.update(url=req.full_url, body=req.data, type=req.get_header("Content-type"))
        return Answer()

    monkeypatch.setattr(llm.urllib.request, "urlopen", urlopen)
    groq = llm.GroqLLM("k", "m")
    seen["reply"] = {"text": " alo "}
    assert groq.transcribe(MP3, "mp3") == "alo"
    assert seen["url"].endswith("/audio/transcriptions") and MP3 in seen["body"] and b'filename="call.mp3"' in seen["body"]
    assert b"whisper-large-v3" in seen["body"] and seen["type"].split("boundary=")[1].encode() in seen["body"]
    seen["reply"] = {"choices": [{"message": {"content": "{}"}}]}
    assert groq.complete("trả về JSON", "x") == "{}"
    assert json.loads(seen["body"])["response_format"] == {"type": "json_object"}


def heard(monkeypatch, answer):
    seen = {}
    monkeypatch.setattr(llm.GroqLLM, "_post", lambda self, url, body, kind, timeout: seen.update(body=body) or answer)
    return llm.GroqLLM("k", "m").transcribe(MP3, "mp3"), seen["body"].decode("utf-8", "replace")


def test_each_part_of_a_recording_is_a_line_and_the_doubtful_ones_are_marked(monkeypatch):
    part = lambda text, logprob=-0.1, silence=0.0, ratio=1.5: {"text": text, "avg_logprob": logprob, "no_speech_prob": silence, "compression_ratio": ratio}
    words, body = heard(monkeypatch, {"text": "all", "segments": [
        part(" Em bị đau đầu từ sáng"), part(" Mai báo 150cm mìm.", -0.8), part("ra máu", silence=0.9), part("dạ dạ dạ dạ", ratio=3.0), part(" "), part("Hãy subscribe cho kênh")]})
    assert words == "Em bị đau đầu từ sáng\n[?] Mai báo 150cm mìm.\n[?] ra máu\n[?] dạ dạ dạ dạ\n[?] Hãy subscribe cho kênh"
    assert "verbose_json" in body and "chóng mặt" in body and "huyết áp" in body       # the words it should know
    assert heard(monkeypatch, {"text": " alo "})[0] == "alo"                                   # an answer without parts


def test_the_hint_for_the_listener_fits_its_limit_and_names_nobody(app, db):
    assert len(llm.AUDIO_HINT.split()) <= 75                                    # the service takes 224 tokens
    assert "[" not in ai_text.mask(db, MAI, llm.AUDIO_HINT)


def test_a_denial_the_machine_was_not_sure_of_clears_nothing():
    assert call_notes.signs("[?] Em không ra máu.")["open"][0]["word"] == "ra máu"
    assert call_notes.signs("Em có ra máu không?\n[?] Dạ không ạ.")["open"]
    assert call_notes.signs("[?] Dạ vâng. Em không ra máu.")["open"]
    assert call_notes.signs("[?] Nếu ra máu thì đến viện ngay.")["open"]


def test_a_number_cut_in_two_lines_is_still_masked(app, db):
    words = ai_text.mask(db, MAI, "số 0912\n[?] 000 678 nhé, mã TC\n00200, không chín một hai\n[?] không không không sáu bảy tám")
    assert "678" not in words and "0912" not in words and "00200" not in words and "sáu" not in words


def test_words_that_make_no_sense_are_listed_and_a_misheard_sign_is_shown(app, db, ai):
    ai.answer_json = json.dumps(ANSWER | {"told": [{"text": "Chóng mặt khi đứng lên", "quote": "hơi chóng nữa"}], "unclear": [
        {"text": "150/90", "quote": "Mai báo 150cm mìm"}, {"text": "x", "quote": "không có trong cuộc gọi"}]}, ensure_ascii=False)
    where = post_call(app, transcript="Mai báo 150cm mìm. Em bị đau đầu từ sáng, lúc đứng lên thì hơi chóng nữa.").headers["location"]
    page = app.get(where).text
    card = page.split("data-danger", 1)[1].split("</section>", 1)[0]
    assert "chóng mặt" in card and "hơi chóng nữa" in card and vi("the machine may have misheard it") in card
    listed = page.split("data-unclear", 1)[1].split("</ul>", 1)[0]
    assert listed.count("<li>") == 1 and "Mai báo 150cm mìm" in listed and "150/90" not in page        # its guess is not shown


def test_the_ai_never_clears_a_sign_and_a_repeated_line_is_kept_once(monkeypatch):
    call = {"transcript": "Từ sáng em bị ra máu.", "draft": {"told": [{"text": "không ra máu", "quote": "ra máu"}]}}
    assert [s["word"] for s in call_notes.call_signs(call)["open"]] == ["ra máu"]
    assert heard(monkeypatch, {"segments": [{"text": " Chị giữ gìn sức khỏe."}, {"text": " Chị giữ gìn sức khỏe."}, {"text": "Vâng."}]})[0] == "[?] Chị giữ gìn sức khỏe.\nVâng."


def test_a_sign_only_the_ai_understood_is_shown_but_not_one_the_words_clear():
    words = "Lúc đứng lên thì hơi chóng nữa chị ạ. Em có nhìn mờ hay ra máu không? Dạ không ạ."
    told = [{"text": "Chóng mặt khi đứng lên", "quote": "hơi chóng nữa", "ok": True}, {"text": "Không nhìn mờ hay ra máu", "quote": "Dạ không ạ", "ok": True}]
    found = call_notes.call_signs({"transcript": words, "draft": {"told": told}})
    assert found["open"] == [{"word": "chóng mặt", "quote": "hơi chóng nữa", "guess": True}] and "ra máu" in found["cleared"]
