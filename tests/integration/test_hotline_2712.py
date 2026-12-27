"""D-216 (proposed): every hotline button dials the hospital's obstetrics line; no placeholder is left."""
from mb360 import ui
from tests.acc_helpers import tci_home
from tests.integration.test_mother_feedback_1209 import bp_form

TEL = 'href="tel:' + ui.HOTLINE.replace(" ", "") + '"'


def test_the_hotline_buttons_dial_the_hospital(client, user_id):
    lan = user_id("tci-000123")
    sent = client.post(f"/m/{lan}/report", data=bp_form(165, 112, ["No symptoms"]))
    alert = client.get(sent.headers["location"]).text
    assert TEL in alert and ui.HOTLINE in alert and "1900 xxxx" not in alert
    assert TEL in tci_home(client, "tci-000123")
