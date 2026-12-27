"""D-211 (proposed): the photo count on S-105 opens the ring of her diary photos (TML FR-013)."""
import re

from tests.integration.helpers import vi


def _ring(page):
    return re.findall(r'class="pv-it" data-src="/media/([^"]+)" data-date="([^"]+)".*?data-href="([^"]+)"', page)


def test_the_photo_count_opens_every_photo_of_the_stage(client, db, user_id):
    lan = user_id("tci-000123")
    db.execute("UPDATE DIARY_IMAGE SET file = 'demo/bump-1.svg'")  # a file that is in the repository
    page = client.get(f"/m/{lan}/journey", params={"stage": "Full journey"}).text
    count = int(re.search(r"data-ring-open>.*?<strong>(\d+)</strong>", page, re.S).group(1))
    ring = _ring(page)
    assert count == len(ring) > 0 and vi("Photo memories") in page
    days = [href.rsplit("/", 1)[1] for _, _, href in ring]
    assert days == sorted(days)
    assert client.get(ring[0][2]).status_code == 200


def test_no_photo_no_ring(client, db, user_id):
    lan = user_id("tci-000123")
    db.execute("DELETE FROM DIARY_IMAGE WHERE diary_id IN (SELECT diary_id FROM DIARY_ENTRY WHERE user_id = ?)", (lan,))
    page = client.get(f"/m/{lan}/journey", params={"stage": "Full journey"}).text
    assert "data-ring" not in page


def test_a_missing_file_is_left_out(client, db, user_id):
    lan = user_id("tci-000123")
    db.execute("UPDATE DIARY_IMAGE SET file = 'gone.jpg' WHERE diary_id IN (SELECT diary_id FROM DIARY_ENTRY WHERE user_id = ?)", (lan,))
    assert "data-ring" not in client.get(f"/m/{lan}/journey", params={"stage": "Full journey"}).text


def test_the_pregnancy_tab_has_a_card_that_opens_the_same_photos(client, db, user_id):
    """D-215 (proposed): the ring was three taps away; without a photo there is no card."""
    lan = user_id("tci-000123")
    db.execute("UPDATE DIARY_IMAGE SET file = 'demo/bump-1.svg'")
    tab, full = client.get(f"/m/{lan}/timeline").text, client.get(f"/m/{lan}/journey", params={"stage": "Full journey"}).text
    assert _ring(tab) == _ring(full) != [] and tab.count("data-ring-open") == 1
    assert vi("{n} photos in your diary", n=len(_ring(tab))) in tab
    db.execute("DELETE FROM DIARY_IMAGE")
    assert "data-ring" not in client.get(f"/m/{lan}/timeline").text
