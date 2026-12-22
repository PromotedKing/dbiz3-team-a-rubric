"""D-176 (proposed): from the fever hint of the diary the mother sends the reading to a nurse; the app never sends it by itself."""
import re

from mb360.cli import queue

from .helpers import case_of, counts, latest_report, vi

FEVER = "Fever of 38 °C or higher"


def saved(client, uid, **metrics):
    data = {}
    for key, value in metrics.items():
        data |= {key: value, f"{key}_at": "2026-09-27T09:00"}
    return client.get(client.post(f"/m/{uid}/self-tracked", data=data).headers["location"]).text


def ticked(page):
    return re.findall(r'name="symptoms" value="([^"]+)" checked', page)


def test_the_fever_hint_opens_a_report_already_filled_and_sends_nothing(client, db, user_id):
    uid = user_id("tci-000123")
    before = counts(db)
    page = saved(client, uid, temperature="38,5")
    href = f"/m/{uid}/report?metric=Symptom&amp;fever=1"
    assert f'href="{href}"' in page and vi("Send to a nurse") in page
    assert "38" not in href.split("?")[1]                                       # no health value in an address
    form = client.get(href.replace("&amp;", "&")).text
    note = re.search(r'<textarea id="note"[^>]*>([^<]*)</textarea>', form).group(1)
    assert ticked(form) == [FEVER] and "38.5 °C" in note.replace(",", ".") and "27/09/2026 · 09:00" in note
    assert counts(db)["METRIC_REPORT"] == before["METRIC_REPORT"] and counts(db)["CARE_CASE"] == before["CARE_CASE"]   # HLT BR-003


def test_once_sent_a_nurse_sees_an_urgent_case_with_the_temperature(client, db, user_id, staff_id):
    uid = user_id("tci-000123")
    saved(client, uid, temperature="38,5")
    form = client.get(f"/m/{uid}/report?metric=Symptom&fever=1").text
    note = re.search(r'<textarea id="note"[^>]*>([^<]*)</textarea>', form).group(1)
    sent = client.post(f"/m/{uid}/report", data={"metric": "Symptom", "measured_at": "2026-09-27T09:00", "symptoms": ticked(form), "note": note})
    assert sent.status_code == 303 and "38" in note
    case = case_of(db, latest_report(db, uid)["report_id"])
    assert queue.level(db, case["case_id"]) == queue.URGENT
    assert note in client.get(f"/staff/{staff_id('Trần Thị B')}/cases/{case['case_id']}").text


def test_nothing_is_filled_without_a_fever_reading(client, db, user_id):
    uid = user_id("tci-000123")
    saved(client, uid, temperature="37,2")
    assert ticked(client.get(f"/m/{uid}/report?metric=Symptom&fever=1").text) == []
    saved(client, uid, temperature="38,5")
    assert ticked(client.get(f"/m/{uid}/report?metric=Symptom").text) == []      # the ordinary entry stays empty


def test_other_hints_keep_the_ordinary_report(client, user_id):
    page = saved(client, user_id("tci-000123"), heart_rate="130")
    assert 'data-advice="Heart rate"' in page and "fever=1" not in page and vi("Send to a nurse") not in page
