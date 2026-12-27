"""T018 — ALR FR-007, BR-002, BR-010, BR-013, BR-014 (S-028 "Metric alert")."""
import re

from .helpers import bp_form, case_of, latest_report
from .helpers import vi


def _guidance(db, uid, metric):
    row = db.execute("""SELECT t.content FROM WATCH_FLAG w JOIN GUIDANCE_TEMPLATE t ON t.template_id = w.template_id
                        WHERE w.user_id = ? AND w.metric = ? AND w.active = 1""", (uid, metric)).fetchone()
    return row[0] if row else None


def test_metric_alert_shows_value_threshold_and_instruction_guidance(client, db, user_id):
    u01 = user_id("tci-000123")
    r = client.post(f"/m/{u01}/report", data=bp_form(150, 95, ["No symptoms"]))
    page = client.get(r.headers["location"]).text
    assert vi("Metric alert") in page
    assert "150/95 mmHg" in page and "27/09/2026 · 09:00" in page and "140/90 mmHg" in page
    assert vi("Your report has been sent to clinical staff.") in page
    # W01 -> template G02: its own text (D-197)
    assert _guidance(db, u01, "Blood pressure").splitlines()[0] in page and "data-guidance-pending" not in page


def test_title_only_template_shows_the_pending_line(client, db, user_id):
    """QA BUG-07 (D-121): a template with no text of its own never shows its title as guidance."""
    u01 = user_id("tci-000123")
    db.execute("UPDATE GUIDANCE_TEMPLATE SET content = title WHERE title = 'Blood pressure guidance'")
    db.commit()
    page = client.get(client.post(f"/m/{u01}/report", data=bp_form(150, 95, ["No symptoms"])).headers["location"]).text
    assert "Blood pressure guidance" not in page and vi("The hospital has not provided the written guidance for this reading yet. A nurse will review your report; call the hotline if you feel unwell.") in page


def test_real_template_text_is_shown(client, db, user_id):
    """Once the hospital writes the text (D-120 after SME approval), S-028 shows it line by line."""
    u01 = user_id("tci-000123")
    db.execute("UPDATE GUIDANCE_TEMPLATE SET content = ? WHERE title = 'Blood pressure guidance'", ("Dòng một\nDòng hai",))
    db.commit()
    page = client.get(client.post(f"/m/{u01}/report", data=bp_form(150, 95, ["No symptoms"])).headers["location"]).text
    assert "Dòng một" in page and "Dòng hai" in page and "data-guidance-pending" not in page


def test_default_template_when_instruction_has_no_guidance(client, db, user_id):
    u04 = user_id("tci-000126")  # W07: no template, no custom text (BR-013)
    r = client.post(f"/m/{u04}/report", data=bp_form(150, 95, ["No symptoms"]))
    default = db.execute("SELECT content FROM GUIDANCE_TEMPLATE WHERE is_default = 1").fetchone()[0]
    page = client.get(r.headers["location"]).text
    assert default.splitlines()[0] in page and "data-guidance-pending" not in page


def test_word_alert_only_on_the_metric_alert_page(client, user_id):
    u09 = user_id("tci-000126")
    pages = [f"/m/{u09}/instructions", f"/m/{u09}/report?metric=Blood%20pressure", f"/m/{u09}/report?metric=Symptom", "/"]
    r = client.post(f"/m/{u09}/report", data=bp_form(120, 80, ["Palpitations"]))
    pages.append(r.headers["location"])                                  # S-026
    for p in pages:
        assert "alert" not in client.get(p).text.lower(), p


def test_close_returns_home_and_keeps_the_report(client, db, user_id):
    u09 = user_id("tci-000126")
    r = client.post(f"/m/{u09}/report", data=bp_form(160, 100, ["No symptoms"]))
    page = client.get(r.headers["location"]).text
    close = re.search(r'<a[^>]*href="([^"]+)"[^>]*>\s*' + vi("Close") + r'\s*</a>', page)
    assert close and close.group(1) == f"/m/{u09}/home"
    rep = latest_report(db, u09)
    assert client.get(close.group(1)).status_code == 200
    assert case_of(db, rep["report_id"])["status"] == "Not viewed"
