"""T005 — HLT US-1 #1 - #4, US-2 #1 - #3, BR-001 (S-023, S-024 pages)."""
import re

from mb360.acc import entry, setup
from tests.acc_helpers import NOW, new_identity
from tests.integration.helpers import vi


def text(html):
    return re.sub(r"<[^>]+>", " ", html)


def test_health_metrics_page(client, user_id):
    lan = user_id("tci-000123")
    page = client.get(f"/m/{lan}/health").text
    for t in (vi("Health metrics"), vi("Latest visit results"), vi("From visit"), vi("Visit date {date} · not editable", date="15/09/2026"),
              "132/84 mmHg", vi("Normal"), "145 bpm", vi("Reference range {value}", value="110–160 bpm"), "56.5 kg", vi("Negative"),
              vi("{n} metrics: {names}", n=2, names=vi("Blood glucose") + ", " + vi("Blood pressure")),
              vi("{n} reports being handled", n=2), vi("Metrics your doctor asked you to watch"), vi("Send a new value"),
              vi("Weight, temperature, heart rate and sleep"), vi("Write today's diary")):
        assert t in page, t
    assert "36.8 °C" not in page and 'data-watched-metric="Blood pressure"' in page   # D-136: light metrics live in the diary
    assert f'href="/m/{lan}/instructions"' in page and f'href="/m/{lan}/my-reports"' in page
    assert "<input" not in page                                     # visit values are read-only (BR-001)
    assert "alert" not in text(page).lower()


def test_refresh_confirmation(client, user_id):
    assert vi("Data updated.") in client.get(f"/m/{user_id('tci-000123')}/health", params={"refreshed": 1}).text


def test_no_visit_empty_state(client, db):
    uid = entry.agree(db, new_identity(), True, NOW)
    setup.save(db, uid, {"date_type": "EDD", "date": "2026-12-20"}, NOW)
    assert vi("No visit results yet.") in client.get(f"/m/{uid}/health").text


def test_self_tracked_form(client, user_id):
    lan = user_id("tci-000123")
    old = client.get(f"/m/{lan}/self-tracked")                       # D-136: the old form now lands on the diary
    assert old.status_code == 303 and old.headers["location"] == f"/m/{lan}/diary/new"
    page = client.get(old.headers["location"]).text
    for t in map(vi, ("Today's metrics", "Weight", "Temperature", "Heart rate", "Bedtime", "Wake-up time", "Save diary entry")):
        assert t in page, t
    for absent in ('name="blood_pressure"', 'name="systolic"', 'name="glucose"', 'name="urine', 'name="fetal', 'name="height'):
        assert absent not in page
    assert "alert" not in text(page).lower()


def test_save_and_errors(client, user_id):
    lan = user_id("tci-000123")
    r = client.post(f"/m/{lan}/self-tracked", data={"weight": "57.4", "weight_at": "2026-09-27T09:00"})
    assert r.status_code == 303 and r.headers["location"] == f"/m/{lan}/diary/saved"
    page = client.get(r.headers["location"]).text
    assert vi("Today's metrics") in page and "57.4 kg" in page
    bad = client.post(f"/m/{lan}/self-tracked", data={"weight": "abc", "weight_at": "2026-09-27T09:00"})
    assert bad.status_code == 422 and 'data-error-for="weight"' in bad.text


def test_mother_health_refresh_excludes_baby(client, user_id):
    lan = user_id("tci-000123")
    for query in ("mother_only=1", "refreshed=1&mother_only=1"):
        page = client.get(f"/m/{lan}/health?{query}").text
        assert "refreshed=1&amp;mother_only=1" in page
        assert "data-watched-metric" in page and "132/84 mmHg" in page
        assert "data-baby-values" not in page and vi("Fetal heart rate") not in page
