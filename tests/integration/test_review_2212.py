"""Review of 22/12/2026 (D-179, proposed): the fever hint after sending, the banner of a nurse off shift, landmarks."""
import re

from mb360.cli import assign

from .helpers import latest_report, vi
from .test_fever_to_nurse import FEVER, saved, ticked


def send_fever(client, uid):
    form = client.get(f"/m/{uid}/report?metric=Symptom&fever=1").text
    note = re.search(r'<textarea id="note"[^>]*>([^<]*)</textarea>', form).group(1)
    return client.post(f"/m/{uid}/report", data={"metric": "Symptom", "measured_at": "2026-09-27T09:00", "symptoms": ticked(form), "note": note})


def test_a_reading_already_sent_opens_its_report_instead_of_a_second_case(client, db, user_id):
    uid = user_id("tci-000123")
    done = client.post(f"/m/{uid}/self-tracked", data={"temperature": "38,5", "temperature_at": "2026-09-27T09:00"}).headers["location"]
    assert "fever=1" in client.get(done).text
    assert send_fever(client, uid).status_code == 303
    report = latest_report(db, uid)["report_id"]
    assert client.get(f"/m/{uid}/report?metric=Symptom&fever=1").headers["location"] == f"/m/{uid}/reports/{report}"
    page = client.get(done).text
    assert "fever=1" not in page and f'href="/m/{uid}/reports/{report}"' in page and vi("View report") in page


def test_a_new_reading_after_the_report_can_be_sent(client, db, user_id):
    uid = user_id("tci-000123")
    saved(client, uid, temperature="38,5")
    send_fever(client, uid)
    db.execute("UPDATE METRIC_REPORT SET submitted_at = '2026-09-27 09:30' WHERE report_id = ?", (latest_report(db, uid)["report_id"],))
    assert "fever=1" in saved(client, uid, temperature="39,2")


def test_below_38_the_form_does_not_claim_38(client, db, user_id):
    """The limit is a THRESHOLD_RULE row (Pending SME); the symptom's own words say 38."""
    uid = user_id("tci-000123")
    db.execute("UPDATE THRESHOLD_RULE SET threshold_values = '37.5' WHERE metric = 'Temperature' AND purpose = 'Advice' AND operator = '≥'")
    saved(client, uid, temperature="37,6")
    form = client.get(f"/m/{uid}/report?metric=Symptom&fever=1").text
    assert FEVER not in ticked(form) and ticked(form) == ["Other"]
    assert re.search(r'name="other_symptom_text"[^>]*value="[^"]*37[.,]6', form)


def test_a_nurse_sees_that_the_free_cases_are_the_wards(client, db, staff_id, monkeypatch):
    monkeypatch.setattr(assign, "settle_all", lambda *a: 0)            # nobody was there to get them
    db.execute("UPDATE CARE_CASE SET claimed_by = NULL, claimed_at = NULL WHERE status IN ('Not viewed', 'Viewed')")
    page = client.get(f"/staff/{staff_id('Lê Thị Hạnh')}/cases").text
    banner = page.split('class="urgent-banner', 1)[1].split("<main", 1)[0]
    assert vi("Whole ward") in banner and "ub-all" not in banner        # her own list would be empty


def test_each_page_of_the_mothers_app_has_one_main_landmark(client, user_id):
    uid = user_id("tci-000123")
    for path in ("home", "health", "chat", "timeline", "my-reports", "notices", "profile", "report"):
        assert client.get(f"/m/{uid}/{path}").text.count("<main") == 1, path


def test_the_pictures_are_served_as_pictures(client):
    for name in ("prenatal", "tci-reference"):
        assert client.get(f"/static/{name}.webp").headers["content-type"] == "image/webp"
