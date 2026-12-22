"""FR-030, D-158 (proposed): the Home tour after pregnancy setup, and again from Profile."""
from mb360.acc import entry
from mb360.acc.routes import TOUR_COOKIE, TOUR_STEPS
from tests.acc_helpers import NOW, new_identity
from tests.integration.helpers import vi


def _set_up(client, db):
    uid = entry.agree(db, new_identity(), True, NOW)
    r = client.post(f"/m/{uid}/setup", data={"date_type": "EDD", "date": "2026-12-20", "height_cm": "", "weight_kg": ""})
    assert r.status_code == 303 and r.headers["location"] == f"/m/{uid}/home"
    return uid


def test_the_first_home_after_setup_shows_the_tour_once(client, db):
    uid = _set_up(client, db)
    page = client.get(f"/m/{uid}/home").text
    assert "data-tour" in page and "/static/tour.js" in page
    for _, title, text, how in TOUR_STEPS:
        assert vi(title) in page and vi(text) in page and all(vi(line) in page for line in how), title
    assert vi("Step {n} of {total}", n=1, total=len(TOUR_STEPS)) in page
    assert TOUR_COOKIE not in client.cookies
    again = client.get(f"/m/{uid}/home").text          # back to Home later, or a refresh: no tour
    assert "data-tour" not in again


def test_every_step_points_at_something_on_home(client, db):
    uid = _set_up(client, db)
    page = client.get(f"/m/{uid}/home").text
    head, _, rest = page.partition('<div class="tour"')
    page = head + rest.partition("</script>")[2]          # Home without the tour itself
    for target, *_ in TOUR_STEPS:
        attr = target.strip("[]").split("=")[0]
        value = target.split('"')[1] if '"' in target else None
        assert (f'{attr}="{value}"' if value else attr) in page, target


def test_profile_shows_the_tour_again(client, user_id):
    lan = user_id("tci-000123")
    profile = client.get(f"/m/{lan}/profile").text
    assert f'href="/m/{lan}/tour"' in profile and vi("Show the app tour again") in profile
    r = client.get(f"/m/{lan}/tour")
    assert r.status_code == 303 and r.headers["location"] == f"/m/{lan}/guide"      # D-180: the guide, then the tour
    assert client.get(f"/m/{lan}/guide/done").headers["location"] == f"/m/{lan}/home"
    assert "data-tour" in client.get(f"/m/{lan}/home").text


def test_home_without_the_cookie_has_no_tour(client, user_id):
    assert "data-tour" not in client.get(f"/m/{user_id('tci-000123')}/home").text
