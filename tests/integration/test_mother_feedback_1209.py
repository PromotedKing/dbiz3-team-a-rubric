"""Lecturer review 09/12, mother side (D-135 – D-138, proposed): demo list, metrics in the diary, watched metrics,
three alert levels, four onboarding pages."""
from mb360.alr import my_reports
from tests.integration.helpers import bp_form, latest_report, vi


def _count(db, table, uid):
    return db.execute(f"SELECT COUNT(*) FROM {table} WHERE user_id = ?", (uid,)).fetchone()[0]


# ---------------------------------------------------------------- D-145 demo list

def test_demo_lists_one_mother_per_appointment_case(client):
    page = client.get("/tci/accounts").text
    assert "tci-000133" in page and "tci-000123" in page
    for hidden in ("tci-000126", "tci-000128"):
        assert hidden not in page, hidden


# ---------------------------------------------------------------- D-136 metrics in the diary

def test_diary_saves_text_and_metrics_then_shows_them(client, db, user_id):
    u = user_id("tci-000126")
    diaries, records = _count(db, "DIARY_ENTRY", u), _count(db, "HEALTH_METRIC_RECORD", u)
    r = client.post(f"/m/{u}/diary", data={"text": "Bé đạp nhiều", "weight": "61.2", "temperature": "36.7"})
    assert r.status_code == 303 and r.headers["location"] == f"/m/{u}/diary/saved"
    assert _count(db, "DIARY_ENTRY", u) == diaries + 1 and _count(db, "HEALTH_METRIC_RECORD", u) == records + 2
    page = client.get(r.headers["location"]).text
    assert "61.2 kg" in page and "36.7 °C" in page and 'data-usual="Temperature"' in page
    assert vi("Diary entry saved") in page and "data-next-steps" in page


def test_metrics_alone_need_no_diary_text(client, db, user_id):
    u = user_id("tci-000126")
    diaries = _count(db, "DIARY_ENTRY", u)
    r = client.post(f"/m/{u}/diary", data={"heart_rate": "80"})
    assert r.status_code == 303 and _count(db, "DIARY_ENTRY", u) == diaries


def test_a_bad_metric_saves_nothing(client, db, user_id):
    u = user_id("tci-000126")
    before = (_count(db, "DIARY_ENTRY", u), _count(db, "HEALTH_METRIC_RECORD", u))
    r = client.post(f"/m/{u}/diary", data={"text": "Hôm nay ổn", "weight": "abc"})
    assert r.status_code == 422 and 'data-error-for="weight"' in r.text and "Hôm nay ổn" in r.text
    assert (_count(db, "DIARY_ENTRY", u), _count(db, "HEALTH_METRIC_RECORD", u)) == before


def test_empty_diary_still_asks_for_text(client, user_id):
    r = client.post(f"/m/{user_id('tci-000126')}/diary", data={})
    assert r.status_code == 422 and 'data-error-for="text"' in r.text


def test_diary_form_has_no_doctor_watched_metric(client, user_id):
    page = client.get(f"/m/{user_id('tci-000126')}/diary/new").text
    assert "data-diary-metrics" in page and 'name="weight"' in page
    for absent in ('name="systolic"', 'name="glucose"', 'name="urine'):
        assert absent not in page


# ---------------------------------------------------------------- D-137 three alert levels

def test_level_1_fever_is_an_amber_hint_not_a_report(client, db, user_id):
    u = user_id("tci-000126")
    reports = _count(db, "METRIC_REPORT", u)
    page = client.get(client.post(f"/m/{u}/diary", data={"temperature": "38.5"}).headers["location"]).text
    assert 'data-level="1"' in page and "warn-card" in page and "data-emergency" not in page
    assert _count(db, "METRIC_REPORT", u) == reports                  # HLT BR-003: no report


def test_level_2_bell_and_notice_pin_until_resolved(client, db, user_id):
    u = user_id("tci-000123")
    resolve = """UPDATE CARE_CASE SET status = 'Resolved', closed_at = '2026-09-27 10:30',
                  closed_by = (SELECT staff_id FROM STAFF LIMIT 1) WHERE user_id = ?"""
    db.execute(resolve, (u,))                       # her seeded chatbot danger case (level 3) would win over level 2
    client.post(f"/m/{u}/report", data=bp_form(150, 95, ["No symptoms"]))
    rep = latest_report(db, u)
    alert = my_reports.open_alert(db, u)
    assert alert["report_id"] == rep["report_id"] and alert["level"] == 2
    home = client.get(f"/m/{u}/home").text
    assert "data-flagged-report" in home and f'href="/m/{u}/reports/{rep["report_id"]}"' in home   # D-166: red card
    assert "data-report-pin" not in home
    client.post(f"/m/{u}/notices/read-all")
    assert "data-flagged-report" in client.get(f"/m/{u}/home").text
    page = client.get(f"/m/{u}/notices").text
    assert page.index("data-report-pin") < page.index("/my-reports")
    assert f'/reports/{rep["report_id"]}' in page and "150/95" in page
    db.execute("""UPDATE CARE_CASE SET status = 'Resolved', closed_at = '2026-09-27 10:30',
                  closed_by = (SELECT staff_id FROM STAFF LIMIT 1) WHERE user_id = ?""", (u,))
    assert my_reports.open_alert(db, u) is None
    assert "notice-bang" not in client.get(f"/m/{u}/home").text
    assert "data-report-pin" not in client.get(f"/m/{u}/notices").text


def test_level_3_fills_the_screen_with_the_115_call_first(client, db, user_id):
    u = user_id("tci-000123")
    r = client.post(f"/m/{u}/report", data=bp_form(165, 112, ["No symptoms"]))
    alert_page = client.get(r.headers["location"]).text
    assert "sheet-emergency" in alert_page and 'href="tel:115"' in alert_page
    assert alert_page.index('href="tel:115"') < alert_page.index(vi("Call the emergency hotline"))
    assert alert_page.count("data-hotline-pending=") == 1 and vi("View status") in alert_page       # D-191: 115 and one hotline, no third call
    mild = client.post(f"/m/{u}/report", data=bp_form(142, 88, ["No symptoms"]))
    mild_page = client.get(mild.headers["location"]).text
    assert 'href="tel:115"' not in mild_page and mild_page.count("data-hotline-pending=") == 1
    home = client.get(f"/m/{u}/home").text
    assert '<details class="em-description" open>' in home
    assert 'class="em-status"' in home.split("data-emergency", 1)[1].split("</section>", 1)[0]       # D-192: inside the red block
    content = home.split('class="em-description" open>', 1)[1].split('</details>', 1)[0]
    assert content.index('</summary>') < content.index('class="em-title"') < content.index('href="tel:115"') < content.index('em-hot')
    assert 'data-open-alert="3"' in home and 'href="tel:115"' in home


def test_watched_metric_is_red_when_its_newest_value_is_outside(client, user_id):
    u = user_id("tci-000123")
    client.post(f"/m/{u}/report", data=bp_form(150, 95, ["No symptoms"]))
    page = client.get(f"/m/{u}/health").text
    card = page[page.index('data-watched-metric="Blood pressure"') - 60:]
    assert "watched-al" in card[:200] and "150/95" in card


# ---------------------------------------------------------------- D-138 onboarding

def test_onboarding_guide_has_four_pages_that_work_without_script(client, user_id):
    u = user_id("tci-000126")                          # D-186 (proposed) amends D-180: one service per page
    titles = ("Grow with your baby, week by week", "Visit results come to the app", "Something feels wrong? Tell a nurse", "Any question? Ask the chatbot")
    for n, title in enumerate(titles, start=1):
        page = client.get(f"/m/{u}/guide", params={"page": n}).text
        assert f'<section class="on"><h1>{vi(title)}' in page and f"{n} / 4" in page
        assert f'href="/m/{u}/guide' + (f"?page={n + 1}" if n < 4 else "/done") + '" class="btn"' in page
        assert (f'href="/m/{u}/guide?page={n - 1}" class="btn o"' in page) and ("data-guide-back hidden" in page) == (n == 1)
    assert vi("Get started") in page and vi("Emergency: call 115") in page


def test_guide_follows_the_language_of_each_reader(client, user_id):
    u = user_id("tci-000126")
    vietnamese, english = ("vi", "Thắc mắc gì, hỏi chatbot", "Tuần {n}"), ("en", "Any question? Ask the chatbot", "Week {n}")
    for language, title, week in (vietnamese, english, vietnamese):
        client.cookies.set("mb360_language", language)
        page = client.get(f"/m/{u}/guide").text
        assert title in page and week in page


def test_guide_picture_shows_no_data_of_the_mother(client, db, user_id):
    u = user_id("tci-000123")
    page = client.get(f"/m/{u}/guide").text
    values = [r[0] for r in db.execute("SELECT value FROM HEALTH_METRIC_RECORD WHERE user_id = ? AND metric = 'Blood pressure'", (u,))]
    assert values and not any(v in page for v in values) and "mmHg" not in page


# ---------------------------------------------------------------- D-139, D-140

def test_chatbot_danger_handed_to_a_nurse_is_level_3_on_home(client, db, user_id, monkeypatch):
    monkeypatch.setenv("MB360_LLM", "fake")      # never call the network from tests
    import re
    u = user_id("tci-000133")
    r = client.post(f"/m/{u}/chat", data={"text": "I have had a little bleeding since this morning, is that okay?"})
    chat_page = client.get(r.headers["location"]).text
    assert 'data-chat-115' in chat_page
    assert "data-open-alert" not in client.get(f"/m/{u}/home").text          # not handed over yet: nothing pinned
    client.post(re.search(r'action="(/m/[^"]+/handoff/[0-9a-f-]{36})"', chat_page).group(1), data={"choice": "connect"})
    alert = my_reports.open_alert(db, u)
    assert alert["chat"] and alert["level"] == 3
    home = client.get(f"/m/{u}/home").text
    assert 'data-open-alert="3"' in home and 'href="tel:115"' in home and r.headers["location"] in home


def test_a_report_shows_when_the_latest_visit_did_not_measure_the_metric(db, monkeypatch):
    from datetime import datetime
    from mb360 import persona
    from mb360.hlt import dashboard
    monkeypatch.setattr(persona, "_copy_art", lambda: None)
    now = datetime(2026, 11, 13, 10)
    persona.install(db, now)                         # Mai: glucose reported 8 days ago, last visit 4 days ago without glucose
    rows = {r["metric"]: r for r in dashboard.load(db, persona.USER, now)["visit_rows"]}
    assert rows["Blood glucose"]["value"] is None and rows["Blood glucose"]["reported"]["value"] == "4.8 mmol/L"
    assert rows["Urine protein"]["value"] and not rows["Urine protein"].get("reported")      # older than the visit's value


def test_home_has_one_way_into_the_diary(client, user_id):
    u = user_id("tci-000126")
    home = client.get(f"/m/{u}/home").text
    assert home.count("/diary/new") == 1 and "data-mood-diary" in home      # D-192: the mood card is the only one
