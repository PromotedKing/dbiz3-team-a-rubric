"""T005 — TML US-1 #1 - #6, US-2 #1 - #6 (S-048, S-051 / S-052)."""
import re

import pytest

from mb360.tml import diary
from tests.integration.helpers import vi

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


@pytest.fixture(autouse=True)
def media(tmp_path, monkeypatch):
    monkeypatch.setattr(diary, "MEDIA_DIR", tmp_path)
    return tmp_path


def text(html):
    return re.sub(r"<[^>]+>", " ", html)


def test_home_week_card_opens_the_timeline(client, user_id):
    lan = user_id("tci-000123")
    assert f'href="/m/{lan}/timeline"' in client.get(f"/m/{lan}/home").text


def test_current_week(client, user_id):
    lan = user_id("tci-000123")
    page = client.get(f"/m/{lan}/timeline").text
    for t in (vi("Week {n}", n=28), "27/09/2026 – 03/10/2026", vi("‹ Week {n}", n=27), vi("Week {n} ›", n=29),
              vi("Indicators this week"), "57.0 kg", vi("Self-entered"), vi("Visits this week"), vi("No visit this week."),
              vi("Messages to Baby") + " · " + vi("Week {n}", n=28), vi("From Mom"), vi("From Dad"),
              vi("This week"), vi("Visit day"), vi("Has diary"), "The baby kicked a lot today.", vi("Add diary entry")):
        assert t in page, t
    assert "Size of" not in page and "Tip" not in page                       # D-02, D-04
    assert "alert" not in text(page).lower()


def test_other_weeks(client, user_id):
    lan = user_id("tci-000123")
    w26 = client.get(f"/m/{lan}/timeline", params={"week": 26}).text
    assert vi("Visit day") in w26 and "13/09/2026 – 19/09/2026" in w26 and vi("Visit {date}", date="15/09/2026") in w26
    day = client.get(f"/m/{lan}/timeline/day/2026-08-18").text          # visit details live on Màn 7
    for t in (vi("Fetal length"), "27 cm", vi("Estimated weight"), "480 g", vi("Ultrasound image, {date}", date="18/08/2026")):
        assert t in day, t
    assert vi("‹ Week {n}", n="") not in client.get(f"/m/{lan}/timeline", params={"week": 0}).text


def test_diary_form(client, user_id):
    lan = user_id("tci-000123")
    page = client.get(f"/m/{lan}/diary/new").text
    for t in (vi("Add diary entry"), vi("Week {n} – current week", n=28), vi("Date {date} (automatic)", date="27/09/2026"),
              vi("Happy"), vi("Calm"), vi("Nervous"), vi("Tired"), vi("Worried"), 'type="file"', vi("Cancel"), vi("Save diary entry")):
        assert t in page, t
    assert f'href="/m/{lan}/timeline"' in page                                # Cancel goes back to S-048


def test_save_diary_entry(client, user_id, media):
    lan = user_id("tci-000123")
    r = client.post(f"/m/{lan}/diary", data={"text": "Short walk today", "mood": "Calm"},
                    files=[("photos", ("walk.png", PNG, "image/png"))])
    assert r.status_code == 303 and r.headers["location"] == f"/m/{lan}/timeline?saved=1"
    page = client.get(r.headers["location"]).text
    assert vi("Diary entry saved") in page and "Short walk today" in page
    assert len(list(media.rglob("*.png"))) == 1


def test_the_page_learns_where_to_go_without_leaving(client, user_id):
    """D-222 (proposed): app.js sends the diary while the form stays on the screen; without it the form still redirects."""
    lan = user_id("tci-000123")
    ask = {"accept": "application/json"}
    assert client.post(f"/m/{lan}/diary", data={"text": "Bé đạp"}, headers=ask).json() == {"to": f"/m/{lan}/timeline?saved=1"}
    assert client.post(f"/m/{lan}/diary", data={"weight": "57"}, headers=ask).json() == {"to": f"/m/{lan}/diary/saved"}
    assert client.post(f"/m/{lan}/diary", data={"text": ""}, headers=ask).status_code == 422
    assert "data-diary data-failed=" in client.get(f"/m/{lan}/diary/new").text


def test_empty_content_is_refused(client, user_id):
    r = client.post(f"/m/{user_id('tci-000123')}/diary", data={"text": "", "mood": ""})
    assert r.status_code == 422 and 'data-error-for="text"' in r.text


def test_no_edit_or_delete_controls(client, user_id):
    page = client.get(f"/m/{user_id('tci-000123')}/timeline").text
    assert ">" + vi("Edit") + "<" not in page and ">Edit<" not in page and ">Delete<" not in page


def test_week_strip_links_past_days_and_not_future_days(client, user_id):
    lan = user_id("tci-000123")
    page = client.get(f"/m/{lan}/timeline").text                               # week 28: 27/09/2026 (today, a Sunday) – 03/10/2026
    assert page.count('class="day off"') == 6
    assert f'href="/m/{lan}/timeline/day/2026-09-27"' in page
    assert f'href="/m/{lan}/timeline/day/2026-09-28"' not in page


def test_day_screen_shows_the_days_data_read_only(client, user_id):
    lan = user_id("tci-000123")
    page = client.get(f"/m/{lan}/timeline/day/2026-09-27").text
    assert vi("Sunday") in page and "27/09/2026" in page and "57.0 kg" in page and "The baby kicked a lot today." in page
    assert "<input" not in page and "<textarea" not in page                    # TML BR-001
    visit = client.get(f"/m/{lan}/timeline/day/2026-09-15").text
    assert vi("Visit day") in visit and vi("From visit") in visit


@pytest.mark.parametrize("day", ["not-a-date", "2026-09-28", "2030-01-01"])
def test_day_screen_refuses_bad_and_future_days(client, user_id, day):
    assert client.get(f"/m/{user_id('tci-000123')}/timeline/day/{day}").status_code == 404


def test_saved_entry_shows_the_toast(client, user_id):
    assert 'class="toast"' in client.get(f"/m/{user_id('tci-000123')}/timeline", params={"saved": 1}).text


def test_visit_day_keeps_the_babys_values_apart_with_the_report_date(client, db, user_id):
    """TML BR-003 (D-146): measurements with their report date, the weight against the scan before, no judgement."""
    lan = user_id("tci-000123")
    db.execute("""INSERT INTO VISIT (visit_id, user_id, visit_date, facility, visit_type, fetal_length, estimated_fetal_weight, ultrasound_report_date, gestational_week)
                  VALUES ('11111111-1111-4111-8111-111111111111', ?, '2026-07-10', 'Thu Cuc Hospital', 'Routine antenatal check-up', 14.0, 150, '2026-07-10', 16)""", (lan,))
    db.commit()
    page = client.get(f"/m/{lan}/timeline/day/2026-08-18").text
    baby = page.split("data-baby-values")[1].split("data-mother-values")[0]
    for text in ("27 cm", "480 g", vi("{delta} g since {date}", delta="+330", date="10/07/2026"),
                 vi("Measurements per ultrasound report dated {date}", date="18/08/2026")):
        assert text in baby
    assert vi("Blood pressure") not in baby
    first = client.get(f"/m/{lan}/timeline/day/2026-07-10").text
    assert "150 g" in first and "so với phiếu" not in first
    plain = client.get(f"/m/{lan}/timeline/day/2026-09-15").text
    assert vi("Fetal heart rate") in plain.split("data-baby-values")[1].split("data-mother-values")[0]
    assert vi("Measurements per ultrasound report dated {date}", date="15/09/2026") not in plain


def test_health_links_to_the_babys_values(client, user_id):
    lan = user_id("tci-000123")
    assert f'href="/m/{lan}/timeline/day/2026-08-18"' in client.get(f"/m/{lan}/health").text   # the day of the newest scan (D-148)


def test_the_babys_values_show_on_home_health_and_the_week(client, db, user_id):
    """D-148: no need to open the visit day. The newest scan is used even when the newest visit had none."""
    lan, new = user_id("tci-000123"), user_id("tci-000133")
    scan = db.execute("SELECT * FROM VISIT WHERE user_id = ? AND estimated_fetal_weight IS NOT NULL ORDER BY visit_date DESC", (lan,)).fetchone()
    assert scan["visit_date"] < db.execute("SELECT MAX(visit_date) FROM VISIT WHERE user_id = ?", (lan,)).fetchone()[0]
    report = vi("Measurements per ultrasound report dated {date}", date="18/08/2026")
    for path in ("home", "health", f"timeline?week={scan['gestational_week']}"):
        page = client.get(f"/m/{lan}/{path}").text
        baby = page.split("data-baby-values", 1)[1]
        assert vi("Baby's measurements") in page and "480" in baby and "27" in baby and report in page, path
        assert vi("Estimated weight") in baby and vi("Fetal length") in baby
    assert vi("Estimated weight") not in client.get(f"/m/{new}/home").text
    assert "data-baby-values" not in client.get(f"/m/{new}/health").text


def test_week_arrows(client, user_id):
    path = f"/m/{user_id('tci-000123')}/timeline"
    for week in (0, 24, 42):
        page = client.get(path, params={"week": week}).text
        picker = page.split('class="nt-filter week-picker"', 1)[1].split("</details>", 1)[0]
        assert f'href="{path}?week={week}" aria-current="true"' in picker
        assert picker.count('aria-current="true"') == 1
        assert picker.count(f'href="{path}?week=') == 43
        assert ('data-week-prev' in page) == (week > 0)
        assert ('data-week-next' in page) == (week < 42)


def test_week_illustration(client, user_id):
    from mb360.tml.weeks import illustration
    for n in range(43):
        assert bool(illustration(n)) == (4 <= n <= 40)
    path = "/m/" + user_id("tci-000123") + "/timeline"
    page = client.get(path + "?week=24").text
    assert "growth-halo" in page and "Bé lớn khoảng bằng" not in page and "<figcaption>" not in page
    assert "data-baby=" in page and vi("Touch me, Mum!") in page                    # D-192
    assert "growth-halo" not in client.get(path + "?week=41").text
