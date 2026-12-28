"""27/12/2026 (Hải Anh, D-208 proposed): the demo starts at a sign-in screen, then the TCI home, then the first opening of
Mother & Baby 360. The first opening belongs to the browser, so people using the demo at the same time do not disturb each other."""
import html
import re

import pytest
from fastapi.testclient import TestClient

from mb360 import persona, tci_feed
from tests.acc_helpers import count, tci_home
from tests.integration.helpers import vi
from tests.integration.test_server_restart import start  # noqa: F401 (fixture)

KEPT = ("CONSENT_RECORD", "PREGNANCY_PROFILE", "DIARY_ENTRY", "METRIC_REPORT", "HEALTH_METRIC_RECORD", "VISIT")


def tile(page: str) -> dict:
    """What a tap on the "Mẹ & Bé 360" tile posts."""
    form = re.search(r'<form method="post" action="/tci/open".*?</form>', page, re.S).group(0)
    return {k: html.unescape(v) for k, v in re.findall(r'name="([^"]+)" value="([^"]*)"', form)}


def first_opening(client, page: str, edd: str) -> str:
    """From the TCI home to Home, as the screens lead her; her user id."""
    ident = tile(page)
    assert "/tci/consent" in client.post("/tci/open", data=ident).text
    guide = client.post("/tci/consent", data=ident | {"action": "agree", "agree": "on"}).headers["location"]
    uid = guide.split("/")[2]
    assert guide == f"/m/{uid}/guide" and vi("Enter your due date") in client.get(guide, params={"page": 4}).text
    assert client.post("/tci/open", data=ident).headers["location"] == f"/m/{uid}/setup"          # left half-way: agreed only once
    assert client.get(f"/m/{uid}/guide/done").headers["location"] == f"/m/{uid}/setup"
    assert client.get(f"/m/{uid}/setup").status_code == 200
    done = client.post(f"/m/{uid}/setup", data={"date_type": "EDD", "date": edd})
    assert done.status_code == 303 and done.headers["location"] == f"/m/{uid}/home"
    assert "data-tour" in client.get(f"/m/{uid}/home").text
    client.post(f"/m/{uid}/close")
    assert client.post("/tci/open", data=tile(client.get("/tci").text)).headers["location"] == f"/m/{uid}/home"   # opened again
    return uid


def test_the_app_starts_at_the_sign_in_screen(client):
    assert client.get("/").headers["location"] == "/tci"
    assert client.get("/tci").headers["location"] == "/tci/accounts"


@pytest.mark.parametrize("ref", persona.DEMO_MOTHERS)
def test_each_mother_goes_from_sign_in_to_home_and_keeps_her_data(start, ref):
    server, client = start()
    conn = server.conn
    account = conn.execute("SELECT * FROM USER_ACCOUNT WHERE tci_account_ref = ?", (ref,)).fetchone()
    uid, edd = account["user_id"], tci_feed.hospital_edd(conn, account["user_id"])
    before = {t: count(conn, t, "user_id = ?", (uid,)) for t in KEPT}
    other = TestClient(server.app, follow_redirects=False)                     # somebody else, already using the same mother
    first_opening(other, tci_home(other, ref), edd)
    page = tci_home(client, ref)
    assert account["full_name"] in page
    assert other.get(f"/m/{uid}/home").status_code == 200                      # not sent back by our sign-in
    assert first_opening(client, page, edd) == uid
    assert other.get(f"/m/{uid}/home").status_code == 200
    assert {t: count(conn, t, "user_id = ?", (uid,)) for t in KEPT} == before
    assert "/tci/consent" in client.post("/tci/open", data=tile(tci_home(client, ref))).text      # a new sign-in shows it again


def test_a_new_test_account(client, db):
    new = {"full_name": "Lê Thị Thử", "date_of_birth": "1996-01-01", "phone": "0900000000"}
    accounts = count(db, "USER_ACCOUNT")
    for wrong in ({"full_name": " "}, {"date_of_birth": "2999-01-01"}, {"date_of_birth": "x"}, {"phone": "0" * 21}):
        r = client.post("/tci/login", data=new | wrong)
        assert r.status_code == 422 and vi("Check the full name, date of birth and phone number.") in r.text
    assert count(db, "USER_ACCOUNT") == accounts
    assert client.post("/tci/login", data=new).headers["location"] == "/tci"
    page = client.get("/tci").text
    assert "Lê Thị Thử" in page and count(db, "CONSENT_RECORD c JOIN USER_ACCOUNT u USING (user_id)", "u.full_name = 'Lê Thị Thử'") == 0
    uid = first_opening(client, page, "2027-03-01")
    assert count(db, "CONSENT_RECORD", "user_id = ?", (uid,)) == count(db, "PREGNANCY_PROFILE", "user_id = ?", (uid,)) == 1


def test_only_the_listed_accounts_can_be_chosen(client):
    assert client.post("/tci/login", data={"account": "tci-000126"}).status_code == 404


@pytest.mark.parametrize("ref, linked", [("tci-000200", True), ("tci-000123", True), ("tci-000133", False)])
def test_a_linked_mother_keeps_the_due_date_of_the_hospital(start, ref, linked):
    """28/12/2026 (Hải Anh, D-223 proposed; BR-003): her visits belong to that date, and other people use the same mother."""
    server, client = start()
    conn, other = server.conn, "2027-07-01"
    uid = conn.execute("SELECT user_id FROM USER_ACCOUNT WHERE tci_account_ref = ?", (ref,)).fetchone()[0]
    ident = tile(tci_home(client, ref))
    client.post("/tci/consent", data=ident | {"action": "agree", "agree": "on"})
    page = client.get(f"/m/{uid}/setup").text
    assert ('role="tablist"' in page) is not linked and ("/tci/accounts?new=1" in page) is linked
    for asked in ({"preview": "LMP"}, {"preview": "week", "date_type": "EDD", "date": other}):
        assert ('role="tablist"' in client.post(f"/m/{uid}/setup", data=asked).text) is not linked
    client.post(f"/m/{uid}/setup", data={"date_type": "EDD", "date": other, "height_cm": "158"})
    row = conn.execute("SELECT edd, edd_source, height_cm FROM PREGNANCY_PROFILE WHERE user_id = ?", (uid,)).fetchone()
    assert tuple(row) == ((tci_feed.hospital_edd(conn, uid), "Hospital record", 158.0) if linked else (other, "Self-entered", 158.0))
