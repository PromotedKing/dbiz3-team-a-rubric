"""FR-030, D-188 (proposed): the app tour after pregnancy setup, and again from Profile; the same for every mother."""
import re

import pytest

from mb360 import persona
from mb360.acc import entry, tour
from mb360.ui import TABS
from tests.acc_helpers import NOW, new_identity
from tests.integration.helpers import vi

PATH = {key: path for key, _, path in TABS}


def _set_up(client, db):
    uid = entry.agree(db, new_identity(), True, NOW)
    r = client.post(f"/m/{uid}/setup", data={"date_type": "EDD", "date": "2026-12-20", "height_cm": "", "weight_kg": ""})
    assert r.status_code == 303 and r.headers["location"] == f"/m/{uid}/home"
    return uid


def test_the_first_home_after_setup_shows_the_tour_once(client, db):
    uid = _set_up(client, db)
    page = client.get(f"/m/{uid}/home").text
    assert 'data-start="1"' in page and "/static/tour.js" in page
    for _, _, when, title, text, urgent in tour.STEPS:
        assert all(vi(x) in page for x in (when, title, text, urgent) if x), title
    for when, what, _ in tour.REMEMBER:
        assert vi(when) in page and vi(what) in page
    assert vi("Step {n} of {total}", n=1, total=8) in page
    assert tour.COOKIE not in client.cookies
    assert "data-tour-dim" not in client.get(f"/m/{uid}/home").text          # back to Home later, or a refresh: no tour


@pytest.mark.parametrize("who", ["new", *persona.DEMO_MOTHERS[1:]])   # a mother with no data at all, and the demo mothers of the seed
def test_every_step_opens_its_tab_and_finds_what_it_lights(client, db, user_id, who):
    uid = _set_up(client, db) if who == "new" else user_id(who)
    for n, (tab, target, *_) in enumerate(tour.STEPS, 1):
        page = client.get(f"/m/{uid}/{PATH[tab]}?tour={n}").text
        assert f'data-start="{n}"' in page and f'data-tab="{tab}"' in page, n
        screen = page.partition('<div class="tour"')[0]
        names = [part.strip().split()[0].strip(".[]") for part in target.split(",")]
        assert any(re.search(rf'class="[^"]*\b{name}\b|\s{name}[\s>="]', screen) for name in names), (n, target)


def test_the_tour_opens_only_on_the_tab_of_its_step(client, user_id):
    lan = user_id("tci-000123")
    for path in ("home?tour=5", "timeline?tour=1", "home?tour=0", "home?tour=10", "home?tour=x", "chat", "home"):
        assert "data-tour-dim" not in client.get(f"/m/{lan}/{path}").text, path
    assert 'data-start="9"' in client.get(f"/m/{lan}/home?tour=9").text          # the last card


def test_profile_shows_the_tour_again(client, user_id):
    lan = user_id("tci-000123")
    profile = client.get(f"/m/{lan}/profile").text
    assert f'href="/m/{lan}/tour"' in profile and vi("Show the app tour again") in profile
    r = client.get(f"/m/{lan}/tour")
    assert r.status_code == 303 and r.headers["location"] == f"/m/{lan}/guide"      # D-180: the guide, then the tour
    assert client.get(f"/m/{lan}/guide/done").headers["location"] == f"/m/{lan}/home"
    assert 'data-start="1"' in client.get(f"/m/{lan}/home").text
