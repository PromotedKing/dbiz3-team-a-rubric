"""T006 — ACC US-2 #1 - #6 (S-007 / S-046 pregnancy setup)."""
import re

from mb360.acc import entry
from tests.acc_helpers import NOW, count, new_identity
from tests.integration.helpers import vi


def _new_mother(db):
    return entry.agree(db, new_identity(), True, NOW)


def test_card_from_edd(client, db):
    uid = _new_mother(db)
    page = client.get(f"/m/{uid}/setup", params={"date_type": "EDD", "date": "2026-12-20"}).text
    for text in (vi("Pregnancy setup"), vi("Calculated by the system"), vi("Week {n} + {d} days", n=28, d=0),
                 vi("Today {today} · Due {edd}", today="27/09/2026", edd="20/12/2026"), vi("Date of first antenatal check-up")):
        assert text in page, text


def test_card_from_lmp(client, db):
    uid = _new_mother(db)
    page = client.get(f"/m/{uid}/setup", params={"date_type": "LMP", "date": "2026-04-01"}).text
    assert vi("Week {n} + {d} days", n=25, d=4) in page and vi("Today {today} · Due {edd}", today="27/09/2026", edd="06/01/2027") in page


def test_invalid_post_saves_nothing(client, db):
    uid = _new_mother(db)
    r = client.post(f"/m/{uid}/setup", data={"date_type": "EDD", "date": "2026-09-01"})
    assert r.status_code == 422 and 'data-error-for="date"' in r.text
    assert count(db, "PREGNANCY_PROFILE", "user_id = ?", (uid,)) == 0


def test_valid_post_goes_home(client, db):
    uid = _new_mother(db)
    r = client.post(f"/m/{uid}/setup", data={"date_type": "EDD", "date": "2026-12-20", "height_cm": "", "weight_kg": ""})
    assert r.status_code == 303 and r.headers["location"] == f"/m/{uid}/home"
    assert count(db, "PREGNANCY_PROFILE", "user_id = ?", (uid,)) == 1


def test_setup_is_skipped_when_a_due_date_exists(client, user_id):
    lan = user_id("tci-000123")
    r = client.get(f"/m/{lan}/setup")
    assert r.status_code == 303 and r.headers["location"] == f"/m/{lan}/home"


def test_working_out_the_week_again_keeps_what_she_typed_and_saves_nothing(client, db):
    """D-180 (proposed): changing the date used to reload the page by GET: height and weight were lost and in the address."""
    uid = _new_mother(db)
    form = {"date_type": "EDD", "date": "2026-12-20", "height_cm": "158", "weight_kg": "52.5"}
    r = client.post(f"/m/{uid}/setup", data={**form, "preview": "week"})
    assert r.status_code == 200 and vi("Week {n} + {d} days", n=28, d=0) in r.text
    assert 'value="158"' in r.text and 'value="52.5"' in r.text
    lmp = client.post(f"/m/{uid}/setup", data={**form, "preview": "LMP"}).text
    assert vi("First day of last period *") in lmp and 'name="date" value=""' in lmp and 'value="158"' in lmp
    assert count(db, "PREGNANCY_PROFILE", "user_id = ?", (uid,)) == 0


def test_optional_fields_are_folded_until_one_has_a_value_or_an_error(client, db):
    uid = _new_mother(db)
    assert '<details class="setup-group">' in client.get(f"/m/{uid}/setup").text
    r = client.post(f"/m/{uid}/setup", data={"date_type": "EDD", "date": "2026-12-20", "height_cm": "abc"})
    assert r.status_code == 422 and '<details class="setup-group" open>' in r.text and 'data-error-for="height_cm"' in r.text


def test_both_kinds_of_date_are_tabs_and_only_the_chosen_one_is_sent(client, db):
    """D-187 (proposed)."""
    uid = _new_mother(db)
    page = client.get(f"/m/{uid}/setup", params={"date_type": "LMP", "date": "2026-04-01"}).text
    assert page.count('role="tab"') == 2 and vi("Last period") in page
    assert re.search(r'id="tab-LMP"[^>]*aria-selected="true"', page) and re.search(r'id="way-EDD"[^>]* hidden>', page)
    assert re.search(r'id="date-EDD"[^>]* disabled>', page) and not re.search(r'id="date-LMP"[^>]* disabled>', page)


def test_a_wrong_date_is_named_at_once_and_an_empty_one_is_not(client, db):
    uid = _new_mother(db)
    post = lambda day: client.post(f"/m/{uid}/setup", data={"date_type": "LMP", "date": day, "height_cm": "abc", "preview": "week"})
    wrong = post("2026-09-28")
    assert wrong.status_code == 200 and vi("The first day of the last period cannot be in the future.") in wrong.text
    assert 'data-error-for="height_cm"' not in wrong.text and vi("Calculated by the system") not in wrong.text
    assert "data-error-for" not in post("").text
    assert count(db, "PREGNANCY_PROFILE", "user_id = ?", (uid,)) == 0
