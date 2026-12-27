"""D-218 (proposed): on Home the baby plays a simulated heartbeat at the rate of the last visit, and says so."""
from tests.integration.helpers import vi


def test_the_baby_on_home_plays_the_rate_of_the_last_visit(client, db, user_id):
    lan = user_id("tci-000123")
    rate = db.execute("""SELECT value FROM HEALTH_METRIC_RECORD WHERE user_id = ? AND metric = 'Fetal heart rate'
                         ORDER BY measured_at DESC LIMIT 1""", (lan,)).fetchone()[0]
    page = client.get(f"/m/{lan}/home").text
    assert f'data-heart-bpm="{rate}"' in page and "metric=Fetal%20heart%20rate" in page
    assert vi("Listen to the simulated heartbeat") in page and 'id="heart-note" hidden>Âm thanh mô phỏng' in page

    db.execute("DELETE FROM HEALTH_METRIC_RECORD WHERE user_id = ? AND metric = 'Fetal heart rate'", (lan,))
    page = client.get(f"/m/{lan}/home").text
    assert "data-baby-values" in page and "data-heart-bpm" not in page        # no measured rate, no sound
