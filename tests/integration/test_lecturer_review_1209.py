"""Lecturer review of 09/12/2026 (docs/build/lecturer-review-1209.md): booking from Mẹ & Bé (D-126), feedback after
self-tracked metrics (D-127), UI type scale (D-128), routine visits by week and the weekly check (D-129). All proposed."""
import re
from datetime import date, datetime
from pathlib import Path

from mb360 import tci_booking, visit_plan
from tests.integration.helpers import vi
from tests.integration.test_tci_booking import host, sign_in  # noqa: F401 (fixture)

STATIC = Path(__file__).resolve().parents[2] / "app" / "mb360" / "static"


# ---------------------------------------------------------------- D-126 booking

def test_booking_has_no_specialty_or_mode_step(host, db, user_id):
    sign_in(host, db, user_id("tci-000126"))
    page = host.get("/tci/booking").text
    assert 'name="mode"' not in page and "Theo chuyên khoa" not in page
    assert "data-fixed-specialty" in page and tci_booking.SPECIALTY in page
    assert "Bác sĩ sản khoa bất kỳ" in page


def test_any_obstetrician_books_the_first_doctor(host, db, user_id):
    sign_in(host, db, user_id("tci-000126"))
    r = host.post("/tci/booking", data={"day": "2026-11-16", "time": "10:00", "doctor": "", "facility": tci_booking.FACILITY,
                                        "specialty": tci_booking.SPECIALTY, "reason": "Khám thai"})
    assert r.status_code == 200
    first = db.execute("SELECT full_name FROM STAFF WHERE role='Doctor' ORDER BY full_name").fetchone()[0]
    assert first in r.text and "data-edit-booking" in r.text and 'class="toggle-row"' in r.text


# ---------------------------------------------------------------- D-127 health

def test_after_saving_the_mother_is_told_what_next(client, user_id):
    u = user_id("tci-000126")
    r = client.post(f"/m/{u}/diary", data={"weight": "60"})       # D-136: metrics are saved from the diary
    assert r.status_code == 303 and r.headers["location"] == f"/m/{u}/diary/saved"
    page = client.get(r.headers["location"]).text
    assert "data-next-steps" in page
    for label in ("What next?", "View metric history", "I feel unwell: report a symptom", "Ask the assistant", "Book a visit"):
        assert vi(label) in page, label


def test_weight_change_is_shown_after_an_entry(client, user_id):
    u = user_id("tci-000123")                         # seed: an earlier self-entered weight and a visit weight
    r = client.post(f"/m/{u}/diary", data={"weight": "87"})       # D-136: entered with the diary
    assert r.status_code == 303
    page = client.get(r.headers["location"]).text
    changes = dict(re.findall(r'data-change="(\w+)">([^<]*)<', page))
    assert set(changes) == {"previous", "visit"}
    assert all(text.startswith("+") for text in changes.values())
    assert "data-self-note" in page


def test_visit_rows_carry_the_colour_of_their_label(client, user_id):
    page = client.get(f"/m/{user_id('tci-000123')}/health").text
    assert "data-legend" in page and ("lv-ok" in page or "lv-al" in page)


# ---------------------------------------------------------------- D-128 type scale

def test_mother_app_has_no_text_under_14px():
    sizes = [int(n) for n in re.findall(r"font-size:\s*(\d+)px", (STATIC / "tci.css").read_text(encoding="utf-8"))]
    assert sizes and min(sizes) >= 14
    assert re.search(r"\.t-body\{font-size:17px", (STATIC / "tci.css").read_text(encoding="utf-8"))


def test_clinical_web_has_no_text_under_13px():
    sizes = [int(n) for n in re.findall(r"font-size:\s*(\d+)px", (STATIC / "staff.css").read_text(encoding="utf-8"))]
    assert sizes and min(sizes) >= 13


# ---------------------------------------------------------------- D-129 routine visits, weekly check

def test_next_routine_visit_follows_the_weeks():
    assert visit_plan.next_routine_visit(8, None)["week"] == 12
    assert visit_plan.next_routine_visit(21, None) == {"week": 26, "weeks_left": 5, "first": False, "source": visit_plan.SOURCE}
    assert visit_plan.next_routine_visit(26, None)["weeks_left"] == 0
    assert visit_plan.next_routine_visit(41, None) is None
    assert visit_plan.next_routine_visit(21, 25) is None             # a booked visit already reaches week 26
    assert visit_plan.next_routine_visit(21, 30)["week"] == 26       # booked too late for it


def test_first_visit_is_early_and_visits_already_had_are_skipped():
    """D-160 (proposed): no countdown to week 12 before the first visit; a contact she already had is not suggested."""
    assert visit_plan.next_routine_visit(3, None)["first"] is True
    assert visit_plan.next_routine_visit(3, None, [7])["week"] == 20          # first contact done at week 7
    assert visit_plan.next_routine_visit(12, None, [12])["week"] == 20        # visited this week
    assert visit_plan.next_routine_visit(26, None, [25])["week"] == 30        # within one week of 26
    assert visit_plan.next_routine_visit(24, None, [8, 12, 16, 20, 24])["week"] == 26
    assert visit_plan.next_routine_visit(40, None, [40]) is None


def test_home_words_the_first_visit_as_early(client, db, user_id):
    u = user_id("tci-000126")
    db.execute("UPDATE PREGNANCY_PROFILE SET edd = '2027-06-13' WHERE user_id = ?", (u,))     # week 4 on 27/09/2026
    db.execute("UPDATE VISIT SET visit_date = '2027-01-04' WHERE user_id = ?", (u,))     # no visit yet on 27/09/2026
    db.commit()
    page = client.get(f"/m/{u}/home").text
    assert "data-appointment" not in page
    assert "data-first-visit" in page and "Nên đi sớm, muộn nhất là tuần 12" in page
    assert vi("In {n} weeks", n=8) not in page


def test_weighed_recently(db, user_id):
    u = user_id("tci-000126")
    now = datetime(2026, 9, 27, 10, 0)
    db.execute("DELETE FROM HEALTH_METRIC_RECORD WHERE user_id = ? AND metric = 'Weight' AND source = 'Self-entered'", (u,))
    assert not visit_plan.weighed_recently(db, u, datetime(2030, 1, 1))
    db.execute("""INSERT INTO HEALTH_METRIC_RECORD (record_id, user_id, metric, metric_group, value, unit, measured_at, source, gestational_week, created_at)
                  VALUES ('00000000-0000-4000-8000-00000000wt01', ?, 'Weight', 'Group 1', '60', 'kg', '2026-09-25 08:00', 'Self-entered', 30, '2026-09-25 08:00')""", (u,))
    assert visit_plan.weighed_recently(db, u, now)


def test_home_shows_the_routine_visit_and_the_weekly_check(client, db, user_id):
    u = user_id("tci-000126")
    db.execute("DELETE FROM HEALTH_METRIC_RECORD WHERE user_id = ? AND metric = 'Weight' AND measured_at >= '2026-09-20'", (u,))
    db.commit()
    page = client.get(f"/m/{u}/home").text
    assert "data-daily-mood" in page and vi("Enter my weight") not in page
    assert "data-mood-diary" in page and "data-report-cta" in page          # D-163: mood leads to the diary
    assert page.count('name="mood"') == 5
    assert "Alert" not in page and "Cảnh báo" not in page              # ALR BR-010
    edd = date.fromisoformat(db.execute("SELECT edd FROM PREGNANCY_PROFILE WHERE user_id = ?", (u,)).fetchone()[0])
    from mb360.alr.reports import gestational_week
    expected = visit_plan.next_routine_visit(gestational_week(edd, date(2026, 9, 27)), None)
    if expected and "data-appointment" not in page:
        assert f'data-routine-visit="{expected["week"]}"' in page


def test_a_changed_due_date_moves_the_diary_week(client, db, user_id):
    """D-161 (proposed): after a due date change, today's diary entry is in the new current week of the Timeline."""
    from mb360 import clock
    from mb360.acc import profile
    from mb360.tml import diary, weeks
    u = user_id("tci-000133")                                                    # An Nhiên
    assert not profile.is_linked(db, u)                                          # only a mother not linked may change it
    diary.save(db, u, "Test entry", None, [], clock.now())
    profile.save(db, u, {"edd": "2027-02-14", "height_cm": ""}, clock.now())     # week 20 on 27/09/2026
    week = db.execute("SELECT gestational_week FROM DIARY_ENTRY WHERE user_id = ? AND text = 'Test entry'", (u,)).fetchone()[0]
    assert week == weeks.current_week(date(2027, 2, 14), clock.now().date()) == 20


def test_home_d163_countdown_toast_and_one_visit_card(client, db, user_id):
    """D-163 (proposed): countdown line, a plain notice pops in instead of a card, symptom screen grouped."""
    u = user_id("tci-000126")
    page = client.get(f"/m/{u}/home").text
    assert "data-countdown" in page and "data-mood-diary" in page
    assert vi("Something feels wrong: report a symptom") not in page
    if "data-flagged-report" in page:          # D-166: an above-threshold report is a red card, never the pop-up
        assert 'class="alert-card"' in page and "data-notice-toast" not in page
    form = client.get(f"/m/{u}/report", params={"metric": "Symptom"}).text
    assert "data-urgent-note" in form and form.count('name="symptoms"') == 14 and 'name="note"' in form
    assert form.index(vi("Vaginal bleeding")) < form.index(vi("Palpitations"))


def test_mother_without_instructions_sees_every_metric(client, db, user_id):
    u = user_id("tci-000133")
    form = client.get(f"/m/{u}/report").text
    assert 'value="Blood pressure"' in form and 'value="Urine protein"' in form   # D-164 (proposed)


def test_timeline_shows_the_size_of_the_week():
    """D-202: a fixed comparison for weeks 1 to 40 only, each with a picture."""
    from mb360.cli.routes import TEMPLATES
    from mb360.tml import weeks
    assert [w for w in range(0, 43) if weeks.size_of(w)] == list(range(1, 41))
    assert (weeks.size_of(1)[0], weeks.size_of(24)[0], weeks.size_of(40)[0]) == ("Poppy seed", "Corn", "Pumpkin")
    picture = TEMPLATES.env.get_template("_fruits.html").module.picture
    assert all(weeks.size_of(w)[1] or "<svg" in picture(weeks.size_of(w)) for w in range(1, 41))


def test_timeline_page_has_the_size_line(client, user_id):
    url = f"/m/{user_id('tci-000126')}/timeline"
    assert "data-size-of" in client.get(url).text
    early = client.get(url + "?week=2").text                              # no illustration yet, the comparison only
    assert "data-size-of" in early and "data-stage-row" not in early


def test_baby_history_starts_at_the_first_visit(db):
    """Fetal heart rate is measured at visits about once a month: its history opens on all of them, not 30 days."""
    from datetime import datetime
    from mb360.hlt import history
    u, first = db.execute("""SELECT user_id, MIN(substr(measured_at, 1, 10)) FROM HEALTH_METRIC_RECORD
                             WHERE metric = 'Fetal heart rate' GROUP BY user_id ORDER BY 2 LIMIT 1""").fetchone()
    h = history.load(db, u, "Fetal heart rate", None, None, None, datetime(2027, 1, 30, 9, 0))
    assert h["start"].isoformat() == first and len(h["rows"]) >= 1
